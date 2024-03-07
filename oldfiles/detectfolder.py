import os
from boxsdk import Client, OAuth2

# found in env file
CLIENT_ID = os.getenv('CLIENT_ID')
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
ACCESS_TOKEN = os.getenv('ACCESS_TOKEN') # needs to be regenerated hourly

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

studyName = "test1"
items = client.folder("246244705410").get_items()
prevId = None

for item in items:
    print(f'{item.type.capitalize()} {item.id} is named "{item.name}"')

if prevId:
    print("Found the folder lol")
else:
    print('lol')