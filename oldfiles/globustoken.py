import globus_sdk
from globus_sdk.scopes import TransferScopes

CLIENT_ID = os.get("GLOBUS_CLIENT_ID")
client = globus_sdk.NativeAppAuthClient(CLIENT_ID)

client.oauth2_start_flow(refresh_tokens=True)
authorize_url = client.oauth2_get_authorize_url()
print(f"Please go to this URL and login:\n\n{authorize_url}\n")

auth_code = input("Please enter the code here: ").strip()
token_response = client.oauth2_exchange_code_for_tokens(auth_code)

globus_transfer_data = token_response.by_resource_server["transfer.api.globus.org"]

transfer_rt = globus_transfer_data["refresh_token"]
transfer_at = globus_transfer_data["access_token"]
expires_at_s = globus_transfer_data["expires_at_seconds"]

print(f"Generated an access token: {transfer_at}")
print(f"Expires at: {expires_at_s}")
print(f"Generated a refresh token: {transfer_rt}")