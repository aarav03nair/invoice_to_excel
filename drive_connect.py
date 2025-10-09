from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
# from google.auth.transport.requests import Request

import os
import io

# For PDF and DOCX text extraction
import PyPDF2
import docx

# SCOPES
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

def get_drive_service():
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

    service = build('drive', 'v3', credentials=creds)
    return service

def download_file(service, file_id, file_name):
    """Download a file from Google Drive and return local file path."""
    request = service.files().get_media(fileId=file_id)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
    fh.seek(0)

    local_path = os.path.join("downloads", file_name)
    os.makedirs("downloads", exist_ok=True)
    with open(local_path, "wb") as f:
        f.write(fh.read())
    return local_path

def extract_text(file_path):
    """Extract text from PDF or DOCX file."""
    text = ""
    if file_path.lower().endswith(".pdf"):
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + "\n"
    elif file_path.lower().endswith(".docx"):
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    else:
        text = f"Unsupported file type: {file_path}"
    return text

def list_and_extract(folder_id):
    service = get_drive_service()
    results = service.files().list(
        q=f"'{folder_id}' in parents",
        pageSize=10,
        fields="files(id, name)"
    ).execute()
    items = results.get('files', [])

    if not items:
        print('No files found.')
        return

    for item in items:
        print(f"Processing {item['name']} ({item['id']})")
        local_path = download_file(service, item['id'], item['name'])
        text = extract_text(local_path)
        print(f"Extracted text from {item['name']}:\n{text[:500]}...")  # print first 500 chars

if __name__ == '__main__':
    folder_id = '1oVzmFysf2ZoV0d6Cysamg9lxm9HlAadg'
    list_and_extract(folder_id)
