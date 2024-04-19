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

spreadsheet = gc.open_by_url('https://docs.google.com/spreadsheets/d/1q4vSOXDPbc32_VICww6eiOfYn8i086XsRniQjHobS1o/edit#gid=0')

worksheet = spreadsheet.get_worksheet(0)
celltypemap = worksheet.get_all_records(expected_headers=["Cell Types","Renamed Cell Types"])

mappings = {}
for pair in celltypemap:
    if len(str(pair['Renamed Cell Types'])) > 0 and len(str(pair['Cell Types'])) > 0:
        mappings[str(pair['Cell Types']).strip()] = str(pair['Renamed Cell Types']).strip()

with open("celltypes.json","w") as outfile:
    json.dump(mappings,outfile)

print(f"Populated {len(celltypemap)} cell mappings")