'''
    Somewhat finalized file, requires some amount of manual input.
'''

import csv, os, json
from itertools import islice
from boxsdk import Client, OAuth2, CCGAuth
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO
import pandas as pd

# found in env file
CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated hourly

'''
POV: No enterprise access
auth = CCGAuth(
  client_id=CLIENT_ID,
  client_secret=CLIENT_SECRET,
  enterprise_id="145458"
)
client = Client(auth)
'''
oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

fileId = 1352060678268 # specify the file id from box you want to process
studyName = "2021_Burlingame_PubMed" # sepcify the study name, which will be prefixed to the region_imaged, NEEDS to match a key in remapkeys.json

with open("remapkeys.json",mode = 'r') as file:
    keys = json.load(file)
    remapKeys = keys.get(studyName)

if not remapKeys:
    print(f"Could not find study \"{studyName}\"  in remapkeys.json!")
    exit()

if remapKeys['processed'] == True:
    print(f"This study has been processed already.")
    exit()

print(f"Downloading file with id {fileId} from box")
with open(f"csvfiles/{studyName}.csv","wb") as file:
    client.file(fileId).download_to(file)

print("Reformatting file")
newDicts = []
with open(f"csvfiles/{studyName}.csv",mode = 'r') as file:
    csvDict = csv.DictReader(file)

    for lines in csvDict:
        if all(key == False or key in lines for key in list(remapKeys.values())):
            newDicts.append({'x':lines[remapKeys['x']],'y' :lines[remapKeys['y']],'region_imaged':studyName + "_" + lines[remapKeys['region_imaged']],'cell_type':lines[remapKeys['cell_type']]})
        else:
            print("Could not process a line!")

with open(f"csvfiles/{studyName}_reformat.csv","w") as file:
    writer = csv.DictWriter(file,list(newDicts[0]))
    writer.writeheader()
    writer.writerows(newDicts)

print("Searching for existing files")
items = client.folder("231736074179").get_items()
subfolder = None
prevMFileId = None
for item in items:
    if (item.type == "folder" and item.name == studyName):
        subfolder = item.id
if subfolder:
    print("Folder with study name already exists, searching for reformatted file and metadata file.")
    prevFileId = None
    items = client.folder(subfolder).get_items()
    for item in items:
        if (item.type == "file" and item.name == f"{studyName}_reformat.csv"):
            prevFileId = item.id
        elif (item.type == "file" and item.name == f'{studyName}_metadata.csv'):
            prevMFileId = item.id
    if prevFileId:
        print("Existing reformatted file found, now replacing.")
        new_file = client.file(prevFileId).update_contents(f"csvfiles/{studyName}_reformat.csv")
    else:
        print("Reformatted file not found in existing folder, uploading new file")
        new_file = client.folder(subfolder).upload(f"csvfiles/{studyName}_reformat.csv")
else:
    print("Creating new folder for study files and uploading reformatted file")
    subfolder = client.folder('231736074179').create_subfolder(studyName).id
    new_file = client.folder(subfolder).upload(f"csvfiles/{studyName}_reformat.csv")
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

data = pd.read_csv(f'csvfiles/{studyName}.csv', low_memory=False)
related_columns = find_related_columns(data,)
metadata_columns = [remapKeys['region_imaged']] + related_columns
metadata = data[metadata_columns].drop_duplicates()
metadata.to_csv(f'csvfiles/{studyName}_metadata.csv', index=False)
if prevMFileId:
    print("Replacing old metadata file")
    new_file = client.file(prevMFileId).update_contents(f"csvfiles/{studyName}_metadata.csv")
else:
    print("Uploading metadata file")
    new_file = client.folder(subfolder).upload(f"csvfiles/{studyName}_metadata.csv")
print(f'File "{new_file.name}" uploaded to Box with file ID {new_file.id}')


remapKeys['processed'] = True
keys[studyName] = remapKeys

with open("remapkeys.json",mode = 'w') as file:
    json.dump(keys,file)

print("Finished!")