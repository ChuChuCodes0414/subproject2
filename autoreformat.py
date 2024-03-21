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

with open("celltypes.json",mode = 'r') as file:
    cellremap = json.load(file)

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
                selectedfiles = []

                # TODO cache items per folder in dictionary to decrease frequency of API calls
                while True:
                    folderinfo = client.folder(folderId).get()
                    print(f"Folder '{folderinfo.name}' has {folderinfo.item_collection['total_count']} items in it")
                    
                    studyitems = client.folder(folderId).get_items()

                    studylist = []
                    count = 0
                    for i in studyitems:
                        print(f"{count}: {i.type.capitalize()} | {i.id} | {i.name}")
                        count += 1
                        studylist.append(i)
                    print("All files in study folder listed above.")
                    fileindex = input("Select file to process [index|u|p|d|q]: ")
                    if fileindex.isnumeric():
                        if studylist[int(fileindex)].type == "folder":
                            folderId = studylist[int(fileindex)].id
                            continue
                        else:
                            if studylist[int(fileindex)].id in selectedfiles:
                                selectedfiles.remove(studylist[int(fileindex)].id)
                                print(f"Removed {studylist[int(fileindex)].name} with id {studylist[int(fileindex)].id} from processing list.")
                            else:
                                selectedfiles.append(studylist[int(fileindex)].id)
                                print(f"Added {studylist[int(fileindex)].name} with id {studylist[int(fileindex)].id} to processing list.")
                    else:
                        if fileindex.lower() == "u":
                            folderId = folderinfo.parent.id
                        elif fileindex.lower() == "d":
                            break
                        elif fileindex.lower() == "p":
                            print(selectedfiles)
                        else:
                            skip = True
                            break
                if skip:
                    continue

                if len(selectedfiles) < 1:
                    print("Since no files were selected, skipping this study.")
                    continue

                print(f"Beginning to process with {len(selectedfiles)} files.")
                newDicts = []
                remapKeys = keys[study]

                choice = input(f"Does each file have a column for unique region {remapKeys['region_imaged']} or should each file be considered a region? [col|file|q]: ")

                if choice.lower() == "q":
                    continue

                for fileid in selectedfiles:
                    filedata = client.file(fileid).get()
                    filename = filedata.name
                    if filename.endswith(".xlsx"):
                        print(f"Downloading file with id {fileid} from box as XLXS")
                        with open(f"csvfiles/{study}.xlsx","wb") as file:
                            client.file(fileid).download_to(file)
                        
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
                        print(f"Downloading file with id {fileid} from box")
                        with open(f"csvfiles/{study}.csv","wb") as file:
                            client.file(fileid).download_to(file)
                    
                    print("Reformatting file")
                    # TODO code to remap cell types goes here
                    with open(f"csvfiles/{study}.csv",mode = 'r') as file:
                        csvDict = csv.DictReader(file)

                        for lines in csvDict:
                            if all(key == "processed" or remapKeys[key] in lines for key in list(remapKeys.keys())) and lines[remapKeys['cell_type']] in cellremap:
                                if choice.lower() == "file":
                                    newDicts.append({'x':lines[remapKeys['x']],'y' :lines[remapKeys['y']],'region_imaged':study + "_" + filedata.name[:filename.rfind('.')],'cell_type':cellremap[lines[remapKeys['cell_type']]]})
                                else:
                                    newDicts.append({'x':lines[remapKeys['x']],'y' :lines[remapKeys['y']],'region_imaged':study + "_" + lines[remapKeys['region_imaged']],'cell_type':cellremap[lines[remapKeys['cell_type']]]})
                            else:
                                if not all(key == "processed" or remapKeys[key] in lines for key in list(remapKeys.keys())):
                                    print(f"Error Processing Line: {lines}")
                                    print(f"Using the following remap keys: {list(remapKeys.values())}")
                                    confirm = input("Try to process the next line? [y|n]: ")
                                    if confirm.lower() == "y":
                                        continue
                                    else:
                                        skip = True
                                        break
                                else:
                                    print(f"Error Processing Line: {lines}")
                                    print(f"Cell type '{lines[remapKeys['cell_type']]}' was not found in remapping dictionary.")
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
                if choice.lower() == "file":
                    print("Not processing metadata due to region files")
                else:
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
                print("Could not find a folder with that study name. Try using the manual script for this study.")
        elif next.lower() == 'n':
            continue
        else:
            break

print("No more unprocessed files to process.")