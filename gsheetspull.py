from google.oauth2 import service_account
import pandas as pd
import gspread
import json
import os

service_account_info = os.getenv("GSHEETS_FILE")

gc = gspread.service_account(filename=service_account_info)

spreadsheet = gc.open_by_url('https://docs.google.com/spreadsheets/d/1uhuLM2FU3zFA_j4Qz80gOmhArqAiwvYEUJhYIdR94YA/edit#gid=0')

worksheet = spreadsheet.get_worksheet(0)
records_data = worksheet.get_all_records(expected_headers=["name of x col.","name of y col.","name of \"cell type\" col.","name of \"unique region\" col"])

#with open("remapkeys.json","r") as keys:
#    current_keys = json.load(keys)
current_keys = {}
added = 0
for study in records_data:
    if len(study["Folder Name"]) > 0 and study["Folder Name"] not in current_keys:
        if all(len(study.get(x,"")) > 0 for x in ["name of x col.","name of y col.","name of \"cell type\" col.","name of \"unique region\" col"]):
            current_keys[study["Folder Name"]] = {"x":study["name of x col."],"y":study["name of y col."],"region_imaged":study["name of \"unique region\" col"],"cell_type":study["name of \"cell type\" col."]}
            added += 1
        else:
            print(f"Tried to add {study['Folder Name']} but the required columns are not all filled out")

with open("remapkeys.json","w") as outfile:
    json.dump(current_keys,outfile)

print(f"Added {added} new study remappings.")