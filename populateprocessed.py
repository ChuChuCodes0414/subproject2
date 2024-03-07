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

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

items = client.folder("231736074179").get_items()
items = [x.name for x in items]

with open("remapkeys.json",mode = 'r') as file:
    data = json.load(file)

for study in data:
    if study in items:
        data[study]['processed'] = True
    else:
        data[study]['processed'] = False

with open("remapkeys.json",mode = 'w') as file:
    json.dump(data,file)