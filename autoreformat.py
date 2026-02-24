import csv, os, json
from itertools import islice
from boxsdk import Client, OAuth2, CCGAuth
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO
import pandas as pd
from caseinsensitivedict import *

# use pandas to convert csv
# abnormal file hierarchy then put a column to indicate that

# found in env file
CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated hourly

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

Dict = CaseInsensitiveDict

with open("remapkeys.json",mode = 'r') as file:
    keys = json.load(file)

with open("metaremapkeys.json",mode = 'r') as file:
    metakeys = json.load(file)

with open("studycelltypes.json",mode = 'r') as file:
    studycellremap = json.load(file)

def process_study(study, option):
    print("Checking for study in box folder...")
    preselectedfiles = []
    if option == 'rename':
        items = client.folder("231736074179").get_items()
    else:
        items = client.folder("231737495097").get_items()
        if option == "cell":
            preselectedfiles = keys[study].get("files",[])
    folderId = None
    for item in items:
        if (item.type == "folder" and item.name == study):
            folderId = item.id
    if folderId:
        selectedfiles = []
        file_cache = {}
        while True:
            folderinfo = client.folder(folderId).get()
            print(f"Folder '{folderinfo.name}' has {folderinfo.item_collection['total_count']} items in it")
            
            if folderId in file_cache:
                studyitems = file_cache[folderId]
            else:
                studyitems = client.folder(folderId).get_items()

            # wip feature
            if len(preselectedfiles) > 0:
                print(f'Study has pre-selected files: {preselectedfiles}')

                for i in studyitems:
                    if i.name in preselectedfiles:
                        selectedfiles.append(i.id)
                
                if len(selectedfiles) > 0:
                    print(f"Successfully pre-selected {len(selectedfiles)} files from the study")
                    break
                else:
                    print(f"Could not match pre-selected files to box folder. Please manually select the files to process.")
            else:

                studylist = []
                count = 0
                for i in studyitems:
                    print(f"{count}: {i.type.capitalize()} | {i.id} | {i.name}")
                    count += 1
                    studylist.append(i)
                file_cache[folderId] = studylist
                print("All files in study folder listed above.")
                fileindex = input("Select file to process [index|u|p|d|q|a]: ")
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
                    elif fileindex.lower() == "a":
                        count = 0
                        for x in studylist:
                            if x.type != "folder" and x not in selectedfiles:
                                selectedfiles.append(x.id)
                                count += 1
                        print(f"Added {count} studies to pre processed.")
                    else:
                        return

        if len(selectedfiles) < 1:
            print("Since no files were selected, skipping this study.")
            return

        if option == "cell":
            process_cell_files(study,selectedfiles)
        elif option == "metadata":
            process_metadata(study,selectedfiles)
        elif option == "rename":
            rename_meta_region_column(study,selectedfiles)
    else:
        print("Could not find a folder with that study name. Try using the manual script for this study.")

def rename_meta_region_column(study,selectedfiles):
    print(f"Beginning to process with {len(selectedfiles)} files.")
    newDicts = []
    remapKeys = keys[study]

    replace = input(f"If existing metadata files are found in the `csvfiles` directory, should they be used? [y|n]: ")

    for fileid in selectedfiles:
        filedata = client.file(fileid).get()
        filename = filedata.name

        if replace.lower() == "y" and f"{study}_metadata.csv" in os.listdir("csvfiles"):
            print(f"Existing file `{study}_metadata.csv` found")
        else:
            print(f"Downloading file with id {fileid} from box")
            with open(f"csvfiles/{study}_metadata.csv","wb") as file:
                client.file(fileid).download_to(file)
        
        with open(f"csvfiles/{study}_metadata.csv",mode = 'r',encoding='UTF-8') as file:
            csvDict = csv.DictReader(file)
            for lines in csvDict:
                if remapKeys['region_imaged'] in lines:
                    renamed = lines.copy()
                    renamed['region_imaged'] = renamed[remapKeys['region_imaged']]
                    renamed['region_imaged'] = study + "_" + renamed['region_imaged']
                    newDicts.append(renamed)
                else:
                    print(f"Error Processing Line: {lines}")
                    print(f"Using the following remap keys: {list(remapKeys.values())}")
                    confirm = input("Try to process the next line? [y|n]: ")
                    if confirm.lower() == "y":
                        continue
                    else:
                        return
        
        with open(f"csvfiles/{study}_metadata.csv","w",encoding='UTF-8') as file:
            writer = csv.DictWriter(file,list(newDicts[0]))
            writer.writeheader()
            writer.writerows(newDicts)
        
        print("Now replacing.")
        new_file = client.file(fileid).update_contents(f"csvfiles/{study}_metadata.csv")
        print(f'File "{new_file.name}" uploaded to Box with file ID {new_file.id}')
        print("Finished!")
                   
def process_cell_files(study,selectedfiles):
    print(f"Beginning to process with {len(selectedfiles)} files.")
    newDicts = []
    remapKeys = keys[study]

    if remapKeys.get("region_imaged","") == "FileName":
        choice = "file"
        print("Separating unique region by file.")
    else:
        choice = "col"
        print("Separating unique region by designated column.")

    # choice = input(f"Does each file have a column for unique region {remapKeys['region_imaged']} or should each file be considered a region? [col|file|q]: ")

    if choice.lower() == "q":
        return

    replace = input(f"If existing study files are found in the `csvfiles` directory, should they be used? [y|n]: ")

    for fileid in selectedfiles:
        filedata = client.file(fileid).get()
        filename = filedata.name
        if filename.endswith(".xlsx"):
            if replace.lower() == "y" and f"{study}.csv" in os.listdir("csvfiles"):
                print(f"Existing file `{study}.csv` found")
            else:
                print(f"Downloading file with id {fileid} from box as XLXS")
                with open(f"csvfiles/{study}.xlsx","wb") as file:
                    client.file(fileid).download_to(file)
            
                sheets = pd.ExcelFile(f"csvfiles/{study}.xlsx").sheet_names
                found = False
                if remapKeys.get("excel", None):
                    name = remapKeys["excel"]
                    if name in sheets:
                        read_file = pd.read_excel(f"csvfiles/{study}.xlsx",sheet_name = name)
                        read_file.to_csv(f"csvfiles/{study}.csv", index = None, header = True)
                        found = True
                    else:
                        print(f"Could not find a sheet with the name '{name}', please select manually.")
                
                if not Found:
                    count = 0
                    for i in sheets:
                        print(f"{count}: {i}")
                        count += 1
                    
                    print("All sheets in exel file listed above.")
                    sheetindex = input("Sheet to process [index]: ")

                    if sheetindex.isnumeric() and int(sheetindex) < len(sheets):
                        read_file = pd.read_excel(f"csvfiles/{study}.xlsx",sheet_name = sheets[int(sheetindex)])
                        read_file.to_csv(f"csvfiles/{study}.csv", index = None, header = True)
                    else:
                        return
        else:
            if replace.lower() == "y" and f"{study}.csv" in os.listdir("csvfiles"):
                print(f"Existing file `{study}.csv` found")
            else:
                print(f"Downloading file with id {fileid} from box")
                with open(f"csvfiles/{study}.csv","wb") as file:
                    client.file(fileid).download_to(file)

        print("Reformatting file")
        with open(f"csvfiles/{study}.csv",mode = 'r',encoding='UTF-8') as file:
            record = pd.read_csv(f"csvfiles/{study}.csv")
            csvDict = csv.DictReader(file)
            cellremap = studycellremap.get(study,{})
            cellremap[""] = ""
            for lines in csvDict:
                if choice.lower() == "file":
                    if isinstance(lines[remapKeys['cell_type']], float):
                        lines[remapKeys['cell_type']] = "Undefined"
                    elif not isinstance(lines[remapKeys['cell_type']], str):
                        lines[remapKeys['cell_type']] = str(lines[remapKeys['cell_type']])
                    elif lines[remapKeys['cell_type']] == "NA":
                        lines[remapKeys['cell_type']] = "Undefined"
                    if all(key == "processed" or key == "files" or key == "region_imaged" or key == "excel" or remapKeys[key] in lines for key in ["x","y","region_imaged","cell_type"]) and (lines[remapKeys['cell_type']].strip() in cellremap or lines[remapKeys['cell_type']].strip() in cellremap.values()):
                        newDicts.append({'x':lines[remapKeys['x']],'y' :lines[remapKeys['y']],'region_imaged':study + "_" + filedata.name[:filename.rfind('.')],'cell_type':cellremap[lines[remapKeys['cell_type']].strip()] if lines[remapKeys['cell_type']].strip() in cellremap else lines[remapKeys['cell_type']].strip()})
                    else:
                        if not all(key == "processed" or key == "region_imaged" or remapKeys[key] in lines for key in ["x","y","region_imaged","cell_type"]):
                            print(f"Error Processing Line: {lines}")
                            print(f"Using the following remap keys: {list(remapKeys.values())}")
                            confirm = input("Try to process the next line? [y|n]: ")
                            if confirm.lower() == "y":
                                continue
                            else:
                                return
                        else:
                            print(f"Error Processing Line: {lines}")
                            print(f"Cell type '{lines[remapKeys['cell_type']].strip()}' was not found in remapping dictionary.")
                            confirm = input("Try to process the next line? [y|n]: ")
                            if confirm.lower() == "y":
                                continue
                            else:
                                print([x for x in list(record[remapKeys['cell_type']].unique()) if not isinstance(x,float) and x.strip() not in cellremap and x.strip() not in cellremap.values()])
                                print("The following cell types above are missing, please edit the dictionary to include these!")
                            return
                else:
                    if all(key == "processed" or key == "files" or key == "excel" or remapKeys[key] in lines for key in list(remapKeys.keys())) and (lines[remapKeys['cell_type']].strip() in cellremap or lines[remapKeys['cell_type']].strip() in cellremap.values()):
                        newDicts.append({'x':lines[remapKeys['x']],'y' :lines[remapKeys['y']],'region_imaged':study + "_" + lines[remapKeys['region_imaged']],'cell_type':cellremap[lines[remapKeys['cell_type']].strip()] if lines[remapKeys['cell_type']].strip() in cellremap else lines[remapKeys['cell_type']].strip()})
                    else:
                        if not all(key == "processed" or key == "files" or key == "excel" or remapKeys[key] in lines for key in list(remapKeys.keys())):
                            print(f"Error Processing Line: {lines}")
                            print(f"Using the following remap keys: {list(remapKeys.values())}")
                            confirm = input("Try to process the next line? [y|n]: ")
                            if confirm.lower() == "y":
                                continue
                            else:
                                return
                        else:
                            print(f"Error Processing Line: {lines}")
                            print(f"Cell type '{lines[remapKeys['cell_type']]}' was not found in remapping dictionary.")
                            confirm = input("Try to process the next line? [y|n]: ")
                            if confirm.lower() == "y":
                                continue
                            else:
                                print([x for x in list(record[remapKeys['cell_type']].unique()) if not isinstance(x,float) and x.strip() not in cellremap and x.strip() not in cellremap.values()])
                                print("The following cell types above are missing, please edit the dictionary to include these!")
                                return

    with open(f"csvfiles/{study}_reformat.csv","w",encoding='UTF-8') as file:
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
            elif (item.type == "file" and item.name == f'{study}_auto_metadata.csv'):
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
        metadata.to_csv(f'csvfiles/{study}_auto_metadata.csv', index=False)
        if prevMFileId:
            print("Replacing old generated metadata file")
            new_file = client.file(prevMFileId).update_contents(f"csvfiles/{study}_auto_metadata.csv")
        else:
            print("Uploading generated metadata file")
            new_file = client.folder(subfolder).upload(f"csvfiles/{study}_auto_metadata.csv")
        print(f'File "{new_file.name}" uploaded to Box with file ID {new_file.id}')


    remapKeys['processed'] = True
    keys[study] = remapKeys

    with open("remapkeys.json",mode = 'w') as file:
        json.dump(keys,file)

    print("Finished!")

def process_metadata(study, selectedfiles):
    print(f"Beginning to process with {len(selectedfiles)} files.")
    newDicts = []
    remapKeys = metakeys[study]

    replace = input(f"If existing metadata files are found in the `csvfiles` directory, should they be used? [y|n]: ")

    for fileid in selectedfiles:
        filedata = client.file(fileid).get()
        filename = filedata.name
        if filename.endswith(".xlsx"):
            if replace.lower() == "y" and f"{study}_unprocessed_metadata.csv" in os.listdir("csvfiles"):
                print(f"Existing file `{study}_unprocessed_metadata.csv` found")
            else:
                print(f"Downloading file with id {fileid} from box as XLXS")
                with open(f"csvfiles/{study}_unprocessed_metadata.xlsx","wb") as file:
                    client.file(fileid).download_to(file)
            
                sheets = pd.ExcelFile(f"csvfiles/{study}_unprocessed_metadata.xlsx").sheet_names
                count = 0
                for i in sheets:
                    print(f"{count}: {i}")
                    count += 1
                
                print("All sheets in exel file listed above.")
                sheetindex = input("Sheet to process [index]: ")

                if sheetindex.isnumeric() and int(sheetindex) < len(sheets):
                    read_file = pd.read_excel(f"csvfiles/{study}_unprocessed_metadata.xlsx",sheet_name = sheets[int(sheetindex)])
                    read_file.to_csv(f"csvfiles/{study}_unprocessed_metadata.csv", index = None, header = True)
                else:
                    return
        else:
            if replace.lower() == "y" and f"{study}_unprocessed_metadata.csv" in os.listdir("csvfiles"):
                print(f"Existing file `{study}_unprocessed_metadata.csv` found")
            else:
                print(f"Downloading file with id {fileid} from box")
                with open(f"csvfiles/{study}_unprocessed_metadata.csv","wb") as file:
                    client.file(fileid).download_to(file)

        print("Reformatting file")
        with open(f"csvfiles/{study}_unprocessed_metadata.csv",mode = 'r',encoding='UTF-8-SIG') as file:
            csvDict = csv.DictReader(file)
            for lines in csvDict:
                if all(remapKeys[key] in lines for key in ["region_imaged"]):
                    newLines = {}
                    for key,value in lines.items():
                        if key == remapKeys["region_imaged"]:
                            if value.startswith(study):
                                newLines["region_imaged"] = value
                            else:
                                newLines["region_imaged"] = value
                                newLines["region_imaged"] = study + "_" + newLines["region_imaged"]
                        elif key == remapKeys["donor"]:
                            if value.startswith(study):
                                newLines["donor"] = value
                            else:
                                newLines["donor"] = value.lower()
                                newLines["donor"] = study.lower() + "_" + newLines["donor"]
                        else:
                            newLines[key.lower()] = value.lower()
                    newDicts.append(newLines)
                else:
                    print(f"Error Processing Line: {lines}")
                    print(f"Using the following remap keys: {list(remapKeys.values())}")
                    confirm = input("Try to process the next line? [y|n]: ")
                    if confirm.lower() == "y":
                        continue
                    else:
                        return

    with open(f"csvfiles/{study}_metadata.csv","w",encoding='UTF-8') as file:
        writer = csv.DictWriter(file,list(newDicts[0]))
        writer.writeheader()
        writer.writerows(newDicts)

    print("Searching for existing files")
    items = client.folder("231736074179").get_items()
    subfolder = None
    for item in items:
        if (item.type == "folder" and item.name == study):
            subfolder = item.id
    if subfolder:
        print("Folder with study name already exists, searching for metadata file.")
        prevFileId = None
        items = client.folder(subfolder).get_items()
        for item in items:
            if (item.type == "file" and item.name == f"{study}_metadata.csv"):
                prevFileId = item.id
        if prevFileId:
            print("Existing metadata file found, now replacing.")
            new_file = client.file(prevFileId).update_contents(f"csvfiles/{study}_metadata.csv")
        else:
            print("Reformatted file not found in existing folder, uploading new file")
            new_file = client.folder(subfolder).upload(f"csvfiles/{study}_metadata.csv")
    else:
        print("Creating new folder for metadata file")
        subfolder = client.folder('231736074179').create_subfolder(study).id
        new_file = client.folder(subfolder).upload(f"csvfiles/{study}_metadata.csv")
    print(f'File "{new_file.name}" uploaded to Box with file ID {new_file.id}')

    remapKeys['processed'] = True
    metakeys[study] = remapKeys

    with open("metaremapkeys.json",mode = 'w') as file:
        json.dump(metakeys,file)

    print("Finished!")

while True:
    print("-------------------------------------")
    print("1. Process unprocessed studies\n2. Process specific study by name\n3. Process unprocessed metadata\n4. Process specific study metadata by name\n5. Quit")
    choice = input("What do you want to do? ")

    if choice == "1":
        for study in keys:
            if keys[study]['processed'] == False:
                print("--------------------------------------------")
                print(f"{study} to be processed:\n{keys[study]}")
                next = input(f"Proceed? [y|n|q]: ")

                if next.lower() == 'y':
                    process_study(study,"cell")
                elif next.lower() == 'n':
                    continue
                else:
                    break
    elif choice == "2":
        study = input("What study to process? ")
        if study not in keys:
            print("Could not find a study with that name in the remapping.")
        else:
            print(f"{study} to be processed:\n{keys[study]}")
            process_study(study,"cell")
    elif choice == "3":
        for study in metakeys:
            if metakeys[study]['processed'] == False:
                print("--------------------------------------------")
                print(f"{study} to be processed:\n{metakeys[study]}")
                next = input(f"Proceed? [y|n|q]: ")

                if next.lower() == 'y':
                    process_study(study,"metadata")
                elif next.lower() == 'n':
                    continue
                else:
                    break
    elif choice == "4":
        study = input("What study to process? ")
        if study not in keys:
            print("Could not find a study with that name in the remapping.")
        else:
            print(f"{study} to be processed:\n{keys[study]}")
            process_study(study,"metadata")
    elif choice == "5":
        break
    # elif choice == "6":
    #     study = input("What study to process? ")
    #     if study not in keys:
    #         print("Could not find a study with that name in the remapping.")
    #     else:
    #         print(f"{study} to be processed:\n{keys[study]}")
    #         process_study(study,"rename")
    else:
        print("Could not process your input!")

print("Exiting!")