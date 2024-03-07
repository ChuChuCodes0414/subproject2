import matplotlib.pyplot as plt
import numpy as np
import os
from boxsdk import Client, OAuth2
import csv

fileToCheck = 1377466580535

CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated once an hour

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

with open("check.csv","wb") as file:
    client.file(fileToCheck).download_to(file)

with open(f"check.csv",mode = 'r') as file:
    csvDict = csv.DictReader(file)

    region_dict = {}

    for lines in csvDict:
        if lines["region_imaged"] not in region_dict:
            region_dict[lines["region_imaged"]] = [[lines["x"]],[lines["y"]]]
        else:
            region_dict[lines["region_imaged"]][0].append(lines["x"])
            region_dict[lines["region_imaged"]][1].append(lines["y"])

for region in region_dict:
    print(f"Plotting for region {region}")
    xpoints = np.array(region_dict[region][0])
    ypoints = np.array(region_dict[region][1])

    plt.plot(xpoints, ypoints)
    plt.show()