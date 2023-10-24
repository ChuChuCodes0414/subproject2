import csv
from itertools import islice
from boxsdk import Client, OAuth2
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO
import os

CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated once an hour

header = ['x','y','region_imaged','cell_type']
initial_file_name = 'reformatted_data.csv'

with open("reformattedcsvfiles/" + initial_file_name,mode = 'w')as file:
    writer = csv.DictWriter(file,header)
    writer.writeheader()


oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

new_file = client.folder(231736074179).upload("reformattedcsvfiles/" + initial_file_name)
print(f'File "{new_file.name}" uploaded to Box with file ID {new_file.id}')


