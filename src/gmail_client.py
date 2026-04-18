import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


class GmailClient:
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = self._authenticate()

    def _authenticate(self):
        creds = None
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)

            with open(self.token_file, 'w') as f:
                f.write(creds.to_json())

        return build('gmail', 'v1', credentials=creds)

    def get_emails(self, max_results=50, query=''):
        results = self.service.users().messages().list(
            userId='me',
            maxResults=max_results,
            q=query,
        ).execute()

        messages = results.get('messages', [])
        emails = []
        for msg in messages:
            data = self._get_email_details(msg['id'])
            if data:
                emails.append(data)
        return emails

    def _get_email_details(self, message_id):
        msg = self.service.users().messages().get(
            userId='me',
            id=message_id,
            format='full',
        ).execute()

        headers = {h['name']: h['value'] for h in msg['payload']['headers']}
        return {
            'id': message_id,
            'subject': headers.get('Subject', '(no subject)'),
            'sender': headers.get('From', ''),
            'date': headers.get('Date', ''),
            'body': self._extract_body(msg['payload'])[:3000],
        }

    def _extract_body(self, payload):
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data', '')
                    if data:
                        return base64.urlsafe_b64decode(data).decode('utf-8', errors='replace')
        elif payload.get('mimeType') == 'text/plain':
            data = payload['body'].get('data', '')
            if data:
                return base64.urlsafe_b64decode(data).decode('utf-8', errors='replace')
        return ''
