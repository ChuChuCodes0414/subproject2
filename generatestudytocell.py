from google.oauth2 import service_account
import pandas as pd
import gspread
import csv, os, json
from itertools import islice
from io import StringIO
from collections import defaultdict
from caseinsensitivedict import *

Dict = CaseInsensitiveDict
service_account_info = os.getenv("GSHEETS_FILE")

gc = gspread.service_account(filename=service_account_info)
push = False

with open("celltostudy.json",mode = 'r') as file:
    celltostudy = json.load(file)

with open("celltypes.json",mode = 'r') as file:
    celltypes = json.load(file)
    celltypes = Dict(celltypes)

reverse_map = defaultdict(dict)

for key, value in celltostudy.items():
    renamed = celltypes[str(key).strip()] if str(key).strip() in celltypes else str(key).strip() if str(key).strip() in celltypes.values() else ""
    for study in value: reverse_map[study][key.strip()] = renamed.strip()

payload = []

with open("studycelltypes.json","w") as file:
    json.dump(reverse_map,file)

spreadsheet = gc.open_by_url('https://docs.google.com/spreadsheets/d/1Y3vTuyPuLWUxQnM5frKNr_ynIIBWHZbgSQx2Wa2vUGM/edit?gid=0#gid=0')
worksheet = spreadsheet.get_worksheet(0)

celltypemap = worksheet.get_all_records(expected_headers=["Study","Original Cell Type","Renamed Cell Type"])
mappings = defaultdict(dict)
for pair in celltypemap:
    if len(str(pair['Study'])) > 0 and len(str(pair['Renamed Cell Type'])) > 0 and len(str(pair['Original Cell Type'])) > 0:
        mappings[pair['Study']][str(pair['Original Cell Type']).strip()] = str(pair['Renamed Cell Type']).strip()

missing = defaultdict(dict)

for study,cellinfo in reverse_map.items():
    for cell, renamed in cellinfo.items():
        if cell not in mappings[study]:
            payload.append([study,cell,renamed])

worksheet.update(f"A885:C{885 + len(payload)+1}",payload)
