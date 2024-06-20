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

reverse_map = defaultdict(list)

for key, value in celltostudy.items():
    renamed = celltypes[str(key).strip()] if str(key).strip() in celltypes else str(key).strip() if str(key).strip() in celltypes.values() else ""
    for study in value: reverse_map[study].append([key.strip(),renamed.strip()])

payload = []
for study,cellinfo in reverse_map.items():
    for cell in cellinfo:
        payload.append([study,cell[0],cell[1]])

spreadsheet = gc.open_by_url('https://docs.google.com/spreadsheets/d/1bTEIlg23v-0CSZs9uZ2wCpuHT9bIFTFd1UM59oyeTHY/edit#gid=0')
worksheet = spreadsheet.get_worksheet(0)
worksheet.update(f"A2:C{len(payload)+1}",payload)
