import csv, os, json
from itertools import islice
from boxsdk import Client, OAuth2, CCGAuth
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO
import pandas as pd

# use pandas to convert csv
# abnormal file hierarchy then put a column to indicate that

# found in env file
CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated hourly

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

with open("remapkeys.json",mode = 'r') as file:
    keys = json.load(file)

for study in keys:
    if keys[study]['processed'] == False:
        print(f"{study} to be processed:\n{keys[study]}")
        next = input(f"Proceed? [y|n|q]: ")

        if next.lower() == 'y':
            skip = False
            print("Checking for study in box folder...")
            items = client.folder("231737495097").get_items()
            folderId = None
            for item in items:
                if (item.type == "folder" and item.name == study):
                    folderId = item.id
            if folderId:
                folderinfo = client.folder(folder_id=folderId).get()
                print(f"Folder '{folderinfo.name}' has {folderinfo.item_collection['total_count']} items in it")
                studyitems = client.folder(folderId).get_items()
                studylist = []
                count = 0
                for i in studyitems:
                    print(f"{count}: {i.type.capitalize()} | {i.id} | {i.name}")
                    count += 1
                    studylist.append([i.id,i.name])
                print("All files in study folder listed above.")
                fileindex = input("File to process [index]: ")
                if fileindex.isnumeric():
                    fileindex = int(fileindex)
                    filedata = studylist[fileindex]
                    fileId = filedata[0]
                    filename = filedata[1]

                    if filename.endswith(".xlsx"):
                        print(f"Downloading file with id {fileId} from box as XLXS")
                        with open(f"csvfiles/{study}.xlsx","wb") as file:
                            client.file(fileId).download_to(file)
                        
                        sheets = pd.ExelFile(f"csvfiles/{study}.xlsx").sheet_names
                        count = 0
                        for i in sheets:
                            print(f"{count}: {i}")
                            count += 1
                        
                        print("All sheets in exel file listed above.")
                        sheetindex = input("Sheet to process [index]: ")

                        if sheetindex.isnumeric() and sheetindex < len(sheets):
                            read_file = pd.read_excel(f"csvfiles/{study}.xlsx",sheet_name = sheetindex)
                            read_file.to_csv(f"csvfiles/{study}.csv", index = None, header = True)
                        else:
                            skip = True
                    else:
                        print(f"Downloading file with id {fileId} from box")
                        with open(f"csvfiles/{study}.csv","wb") as file:
                            client.file(fileId).download_to(file)
                    
                    if skip:
                        continue

                    remapKeys = keys[study]
                    print("Reformatting file")
                    newDicts = []
                    with open(f"csvfiles/{study}.csv",mode = 'r') as file:
                        csvDict = csv.DictReader(file)

                        for lines in csvDict:
                            if all(key == False or key in lines for key in list(remapKeys.values())):
                                newDicts.append({'x':lines[remapKeys['x']],'y' :lines[remapKeys['y']],'region_imaged':study + "_" + lines[remapKeys['region_imaged']],'cell_type':lines[remapKeys['cell_type']]})
                            else:
                                print(f"Error Processing Line: {lines}")
                                print(f"Using the following remap keys: {list(remapKeys.values())}")
                                confirm = input("Try to process the next line? [y|n]: ")
                                if confirm.lower() == "y":
                                    continue
                                else:
                                    skip = True
                                    break

                    if skip: 
                        continue

                    with open(f"csvfiles/{study}_reformat.csv","w") as file:
                        writer = csv.DictWriter(file,list(newDicts[0]))
                        writer.writeheader()
                        writer.writerows(newDicts)

                    print("Searching for existing files")
                    items = client.folder("231736074179").get_items()
                    subfolder = None
                    prevMFileId = None
                    for item in items:
                        if (item.type == "folder" and item.name == study):
                            subfolder = item.id
                    if subfolder:
                        print("Folder with study name already exists, searching for reformatted file and metadata file.")
                        prevFileId = None
                        items = client.folder(subfolder).get_items()
                        for item in items:
                            if (item.type == "file" and item.name == f"{study}_reformat.csv"):
                                prevFileId = item.id
                            elif (item.type == "file" and item.name == f'{study}_metadata.csv'):
                                prevMFileId = item.id
                        if prevFileId:
                            print("Existing reformatted file found, now replacing.")
                            new_file = client.file(prevFileId).update_contents(f"csvfiles/{study}_reformat.csv")
                        else:
                            print("Reformatted file not found in existing folder, uploading new file")
                            new_file = client.folder(subfolder).upload(f"csvfiles/{study}_reformat.csv")
                    else:
                        print("Creating new folder for study files and uploading reformatted file")
                        subfolder = client.folder('231736074179').create_subfolder(study).id
                        new_file = client.folder(subfolder).upload(f"csvfiles/{study}_reformat.csv")
                    print(f'File "{new_file.name}" uploaded to Box with file ID {new_file.id}')

                    print("Finished!")

                    #extracting metadata
                    print("Extracting metadata")
                    def find_related_columns(data, unique_column=remapKeys['region_imaged']):
                        related_columns = set(data.columns)
                        related_columns.remove(unique_column)  
                        grouped = data.groupby(unique_column)
                        for name, group in grouped:
                            for column in related_columns.copy():  
                                if len(group[column].unique()) > 1:
                                    related_columns.remove(column)

                        return list(related_columns)

                    data = pd.read_csv(f'csvfiles/{study}.csv', low_memory=False)
                    related_columns = find_related_columns(data,)
                    metadata_columns = [remapKeys['region_imaged']] + related_columns
                    metadata = data[metadata_columns].drop_duplicates()
                    metadata.to_csv(f'csvfiles/{study}_metadata.csv', index=False)
                    if prevMFileId:
                        print("Replacing old metadata file")
                        new_file = client.file(prevMFileId).update_contents(f"csvfiles/{study}_metadata.csv")
                    else:
                        print("Uploading metadata file")
                        new_file = client.folder(subfolder).upload(f"csvfiles/{study}_metadata.csv")
                    print(f'File "{new_file.name}" uploaded to Box with file ID {new_file.id}')


                    remapKeys['processed'] = True
                    keys[study] = remapKeys

                    with open("remapkeys.json",mode = 'w') as file:
                        json.dump(keys,file)

                    print("Finished!")
                else:
                    continue
            else:
                print("Could not find a folder with that study name. Try using the manual script for this study.")
        elif next.lower() == 'n':
            continue
        else:
            break

print("No more unprocessed files to process.")