from google.oauth2 import service_account
import pandas as pd
import gspread
import csv, os, json
from itertools import islice
from boxsdk import Client, OAuth2, CCGAuth
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO
from collections import defaultdict

service_account_info = os.getenv("GSHEETS_FILE")

gc = gspread.service_account(filename=service_account_info)

spreadsheet = gc.open_by_url('https://docs.google.com/spreadsheets/d/1Y3vTuyPuLWUxQnM5frKNr_ynIIBWHZbgSQx2Wa2vUGM/edit?gid=0#gid=0')

worksheet = spreadsheet.get_worksheet(0)
celltypemap = worksheet.get_all_records(expected_headers=["Study","Original Cell Type","Renamed Cell Type"])

mappings = defaultdict(dict)
for pair in celltypemap:
    if len(str(pair['Study'])) > 0 and len(str(pair['Renamed Cell Type'])) > 0 and len(str(pair['Original Cell Type'])) > 0:
        mappings[pair['Study']][str(pair['Original Cell Type']).strip()] = str(pair['Renamed Cell Type']).strip()

with open("studycelltypes.json","w") as outfile:
    json.dump(mappings,outfile)

print(f"Populated {len(mappings)} cell studies")