import globus_sdk
from globus_sdk.scopes import TransferScopes
import os

CLIENT_ID = os.getenv('GLOBUS_CLIENT_ID')
auth_client = globus_sdk.NativeAppAuthClient(CLIENT_ID)

def login_and_get_transfer_client(*, scopes=TransferScopes.all):
    auth_client.oauth2_start_flow(requested_scopes=scopes)
    authorize_url = auth_client.oauth2_get_authorize_url()
    print(f"Please go to this URL and login:\n\n{authorize_url}\n")

    auth_code = input("Please enter the code here: ").strip()
    tokens = auth_client.oauth2_exchange_code_for_tokens(auth_code)
    transfer_tokens = tokens.by_resource_server["transfer.api.globus.org"]

    return globus_sdk.TransferClient(
        authorizer=globus_sdk.AccessTokenAuthorizer(transfer_tokens["access_token"])
    )

transfer_rt = os.getenv('REFRESH_TOKEN')
if transfer_rt and len(transfer_rt) != 0:
    auth_client.oauth2_start_flow(refresh_tokens=True)
    authorizer = globus_sdk.RefreshTokenAuthorizer(
        transfer_rt, auth_client)
    transfer_client = globus_sdk.TransferClient(authorizer=authorizer)
else:
    transfer_client = login_and_get_transfer_client()

task_data = globus_sdk.TransferData(
    source_endpoint=os.getenv('LOCAL_ENDPOINT'), destination_endpoint=os.getenv('LOCAL_ENDPOINT')
)
task_data.add_item(
    "/C/Users/mathe/Documents/Duke/PanOrgan/csvfiles/kazoo.jpg",  
    "/Home Folder mc866/Private/kazoo.jpg",  
)

def do_submit(client):
    task_doc = client.submit_transfer(task_data)
    task_id = task_doc["task_id"]
    print(f"submitted transfer, task_id={task_id}")

try:
    do_submit(transfer_client)
except globus_sdk.TransferAPIError as err:
    if not err.info.consent_required:
        raise

    print(
        "Encountered a ConsentRequired error.\n"
        "You must login a second time to grant consents.\n\n"
    )
    transfer_client = login_and_get_transfer_client(
        scopes=err.info.consent_required.required_scopes
    )

    do_submit(transfer_client)