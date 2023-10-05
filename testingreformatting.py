import csv
from itertools import islice
from boxsdk import Client, OAuth2
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO
import os

CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated once an hour

readFilePath = "csvfiles/05_25_HuBMAP_tunit.csv"
saveFilePath = "reformattedcsvfiles/reformatted_" + readFilePath
previousFileID = 1326010890249
newDicts = []
remapKeys = {'x':'x','y':'y','region':'region_imaged','Cell Type':'cell_type'}

with open(readFilePath,mode = 'r') as file:
    csvDict = csv.DictReader(file)

    for lines in csvDict:
        if all(key in lines for key in list(remapKeys)):
            newDicts.append({'x':lines['x'],'y' :lines['y'],'region_imaged':lines['region'],'cell_type':lines['Cell Type']})
        else:
            print("Could not process a line!")

with open(saveFilePath,mode = 'w')as file:
    writer = csv.DictWriter(file,list(newDicts[0]))
    writer.writeheader()
    writer.writerows(newDicts)

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

updated_file = client.file(previousFileID).update_contents(saveFilePath)
