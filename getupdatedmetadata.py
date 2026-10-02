from google.oauth2 import service_account
import pandas as pd
import gspread
import csv, os, json
from itertools import islice
from boxsdk import Client, OAuth2, CCGAuth
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO

service_account_info = os.getenv("GSHEETS_FILE")

gc = gspread.service_account(filename=service_account_info)

spreadsheet = gc.open_by_url('https://docs.google.com/spreadsheets/d/1wM5CTyLcinqcGejrH928JkVBVUzbhbEyrxYFndh6MnM/edit#gid=0')

worksheet = spreadsheet.get_worksheet(0)
records_data = worksheet.get_all_records(expected_headers=["name of \"unique region\" col","Metadata file added?","name of \"tissue\" column in metadata file?","name of \"disease\" column in metadata file?","name of \"donor\" column in metadata","name of \"age\" column","name of \"sex\" column"])

with open("metaremapkeys.json","r") as keys:
    current_keys = json.load(keys)

added = 0
for study in records_data:
    if len(study["Folder Name"]) > 0 and study["Folder Name"] not in current_keys:
        if all(len(study.get(x,"")) > 0 for x in ["name of \"unique region\" col","Metadata file added?","name of \"tissue\" column in metadata file?","name of \"disease\" column in metadata file?","name of \"donor\" column in metadata","name of \"age\" column","name of \"sex\" column"]):
            current_keys[study["Folder Name"]] = {"region_imaged":study["name of \"unique region\" col"],"added":True if study["Metadata file added?"].lower() == "yes" else False,"tissue":study["name of \"tissue\" column in metadata file?"],"disease":study["name of \"disease\" column in metadata file?"],"donor":study["name of \"donor\" column in metadata"],"age":study["name of \"age\" column"],"sex":study["name of \"sex\" column"],"processed":False}
            added += 1
        else:
            print(f"Tried to add {study['Folder Name']} but the required columns are not all filled out")

with open("metaremapkeys.json","w") as outfile:
    json.dump(current_keys,outfile)

print(f"Added {added} new study remappings.")
print(f"Current Total: {len(current_keys)}")