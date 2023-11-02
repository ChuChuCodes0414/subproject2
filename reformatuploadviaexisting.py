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
rewriteFilePath = "reformattedcsvfiles/reformatted_data.csv"
studyName = "Hickey_Nature"
previousFileID = 1343187301571
newDicts = []
#remapKeys = {'x':'x','y':'y','unique_region':'region_imaged','Cell Type':'cell_type'}
remapKeys = {'x':'x','y':'y','region_imaged':'unique_region','cell_type':'Cell Type'}

#insert code to download file here

with open(readFilePath,mode = 'r') as file:
    csvDict = csv.DictReader(file)

    for lines in csvDict:
        if all(key in lines for key in list(remapKeys.values())):
            newDicts.append({'x':lines[remapKeys['x']],'y' :lines[remapKeys['y']],'region_imaged':studyName + "_" + lines[remapKeys['region_imaged']],'cell_type':lines[remapKeys['cell_type']]})
        else:
            print("Could not process a line!")

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

with open(rewriteFilePath,"wb") as file:
    client.file(previousFileID).download_to(file)

with open(rewriteFilePath,"a") as file:
    writer = csv.DictWriter(file,list(newDicts[0]))
    writer.writerows(newDicts)

# update to https://developer.box.com/guides/uploads/chunked/with-sdks/
updated_file = client.file(1343187301571).update_contents(rewriteFilePath)
