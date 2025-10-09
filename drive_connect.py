from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

import os
import io
import PyPDF2
import docx
from datetime import datetime, timezone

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


def download_file(service, file_id, file_name, folder_path):
    """Download a file from Google Drive and return local file path."""
    request = service.files().get_media(fileId=file_id)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
    fh.seek(0)

    os.makedirs(folder_path, exist_ok=True)
    local_path = os.path.join(folder_path, file_name)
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


def list_and_extract_recursive(service, folder_id, parent_path="downloads", before_date=None):
    """Recursively list all files (and subfolders) and extract text from files created before `before_date`."""
    os.makedirs(parent_path, exist_ok=True)

    # Build query: get all files/folders in current folder
    query = f"'{folder_id}' in parents and trashed=false"
    results = service.files().list(
        q=query,
        fields="files(id, name, mimeType, createdTime)"
    ).execute()

    items = results.get('files', [])

    for item in items:
        if item['mimeType'] == 'application/vnd.google-apps.folder':
            # Recursively process subfolder
            subfolder_path = os.path.join(parent_path, item['name'])
            print(f"\nEntering folder: {item['name']}")
            list_and_extract_recursive(service, item['id'], subfolder_path, before_date)
        else:
            created_time = item.get('createdTime')
            if created_time:
                created_datetime = datetime.fromisoformat(created_time.replace('Z', '+00:00'))

                # Ensure both datetimes are timezone-aware in UTC
                if before_date and created_datetime >= before_date:
                    print(f"Skipping {item['name']} (uploaded on {created_datetime.date()})")
                    continue

            print(f"Processing file: {item['name']} ({item['id']}) — uploaded on {created_datetime.date()}")
            local_path = download_file(service, item['id'], item['name'], parent_path)
            text = extract_text(local_path)
            print(f"Extracted text from {item['name']}:\n{text[:500]}...\n")


def list_and_extract(folder_id, before_date_str=None):
    """Entry point for recursive extraction."""
    service = get_drive_service()

    before_date = None
    if before_date_str:
        # Make before_date timezone-aware (UTC)
        before_date = datetime.strptime(before_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)

    list_and_extract_recursive(service, folder_id, before_date=before_date)


if __name__ == '__main__':
    folder_id = '1oVzmFysf2ZoV0d6Cysamg9lxm9HlAadg'
    before_date_str = '2025-10-09'  # <-- Change this as needed
    list_and_extract(folder_id, before_date_str)
