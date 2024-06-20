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
push = True

with open("celltostudy.json",mode = 'r') as file:
    celltostudy = json.load(file)

normalized_dict = defaultdict(list)
for key, value in celltostudy.items():
    normalized_dict[key.lower()].extend(value)

def case_insensitive_search(query):
    query_lower = str(query).lower().strip()
    if query_lower in normalized_dict:
        return normalized_dict[query_lower]
    else:
        return []
    
print(case_insensitive_search("tumor cells, intraepithelial"))

spreadsheet = gc.open_by_url('https://docs.google.com/spreadsheets/d/1q4vSOXDPbc32_VICww6eiOfYn8i086XsRniQjHobS1o/edit#gid=0')
worksheet = spreadsheet.get_worksheet(0)
celltypemap = worksheet.get_all_records(expected_headers=["Cell Types","Renamed Cell Types","Studies"])

count = 2
payload = []
for row in celltypemap:
    cell = row["Cell Types"]
    result = case_insensitive_search(cell)
    payload.append([",".join(result)])
    count += 1

if push:
    worksheet.update(f"C2:C{count}",payload)

