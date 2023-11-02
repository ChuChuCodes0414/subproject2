import csv
from itertools import islice
from boxsdk import Client, OAuth2
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO
import os

CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated once an hour

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

with open("testing.csv","wb") as file:
    client.file(1340431216110).download_to(file)