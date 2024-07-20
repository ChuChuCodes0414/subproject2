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

with open("celltypes.json",mode = 'r') as file:
    cellremap = json.load(file)
    cellremap = Dict(cellremap)

with open("celltostudy.json",mode = 'r') as file:
    celltostudy = json.load(file)

def process_study(study):
    print("Checking for study in box folder...")
    items = client.folder("231737495097").get_items()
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

        print(f"Beginning to process with {len(selectedfiles)} files.")
        remapKeys = keys[study]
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

            print("Pulling cells from file")
            with open(f"csvfiles/{study}.csv",mode = 'r') as file:
                record = pd.read_csv(f"csvfiles/{study}.csv")
                cells = list(record[remapKeys['cell_type']].unique())
                print(f"Adding {len(cells)} to dictionary")
                for cell in cells:
                    if cell in celltostudy and study not in celltostudy[cell]: 
                        celltostudy[cell].append(study)
                    elif cell not in celltostudy:
                        celltostudy[cell] = [study]

        with open("celltostudy.json",mode = 'w') as file:
            json.dump(celltostudy,file)

        print("Finished!")
    else:
        print("Could not find a folder with that study name. Try using the manual script for this study.")


while True:
    print("-------------------------------------")
    print("1. Process studies\n2. Process specific study by name\n3. Quit")
    choice = input("What do you want to do? ")

    if choice == "1":
        for study in keys:
            print("--------------------------------------------")
            print(f"{study} to be processed:\n{keys[study]}")
            next = input(f"Proceed? [y|n|q]: ")

            if next.lower() == 'y':
                process_study(study)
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
            process_study(study)
    elif choice == "3":
        break
    else:
        print("Could not process your input!")

print("Exiting!")