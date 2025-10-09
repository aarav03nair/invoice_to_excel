from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import os

# ✅ Add both Drive and Sheets scopes so we can reuse the same credentials
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',
    'https://www.googleapis.com/auth/spreadsheets'
]

def get_service(api_name, api_version):
    """Authenticate and return a Google API service."""
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    service = build(api_name, api_version, credentials=creds)
    return service


def append_to_sheet(spreadsheet_id, sheet_name, row_values):
    """Appends a single row to the specified Google Sheet."""
    service = get_service('sheets', 'v4')
    range_name = f"{sheet_name}!A1"  # appends after last row
    value_input_option = "USER_ENTERED"

    body = {
        "values": [row_values]
    }

    result = service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=range_name,
        valueInputOption=value_input_option,
        body=body
    ).execute()

    print(f"✅ Row appended to {sheet_name}: {result.get('updates').get('updatedRange')}")


if __name__ == "__main__":
    # 🔹 Replace with your actual Google Sheet ID and sheet tab name
    spreadsheet_id = "1FDFSld_DTwY7yDwjBj9KjQekVrGy2L6DKR2z8N3-lmM"
    sheet_name = "Sheet1"

    # 🔹 Example: you can loop through invoices and call this for each
    row = ["INV-123", "Vendor ABC", "₹2500", "2025-10-08", "Paid"]
    append_to_sheet(spreadsheet_id, sheet_name, row)
