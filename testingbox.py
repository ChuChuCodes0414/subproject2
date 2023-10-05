from boxsdk import Client, OAuth2
from boxsdk.network.default_network import DefaultNetwork
from io import StringIO

CLIENT_ID = "xcznmb3vsg4r27xmxk30r7b5epzxz1mw"
CLIENT_SECRET = "rDvLDNbbuBqIJbpJV4gqBupOVMKhWI60"
ACCESS_TOKEN = "p3LOFsaEw38bSJ0M680xKXWto06ZPnbS"

oauth2 = OAuth2(CLIENT_ID, CLIENT_SECRET, access_token=ACCESS_TOKEN)
client = Client(oauth2)

stream = StringIO()
stream.write('Box Python SDK test!')
stream.seek(0)
box_file = client.folder('0').upload_stream(stream, 'kazoo.jpg')
print (box_file.name)

