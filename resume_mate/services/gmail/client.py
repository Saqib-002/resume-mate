"""Google account OAuth and Gmail draft/send operations."""
import base64
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import getaddresses
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from ...database import DATA_DIR
from ...settings import read_settings

SCOPES = ["https://www.googleapis.com/auth/gmail.compose", "https://www.googleapis.com/auth/gmail.send"]
TOKEN_PATH = DATA_DIR / "gmail_token.json"

class GmailClient:
    @classmethod
    def disconnect(cls):
        if not TOKEN_PATH.exists():
            return
        try:
            credentials = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
            credentials.revoke(Request())
        finally:
            TOKEN_PATH.unlink(missing_ok=True)

    @staticmethod
    def credentials_path():
        value = read_settings().get("gmail_oauth_client_file", "")
        return Path(value) if value else None

    @classmethod
    def connect(cls):
        client_file = cls.credentials_path()
        if not client_file or not client_file.is_file():
            raise FileNotFoundError("Choose your Google OAuth Desktop client JSON file in Settings first.")
        credentials = None
        if TOKEN_PATH.exists():
            credentials = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        if not credentials or not credentials.valid:
            flow = InstalledAppFlow.from_client_secrets_file(str(client_file), SCOPES)
            credentials = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(credentials.to_json(), encoding="utf-8")
        return build("gmail", "v1", credentials=credentials)

    @classmethod
    def service(cls):
        if not TOKEN_PATH.exists():
            raise RuntimeError("Connect your Google account in Settings before creating or sending Gmail drafts.")
        credentials = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            TOKEN_PATH.write_text(credentials.to_json(), encoding="utf-8")
        if not credentials.valid:
            raise RuntimeError("Google authorization expired. Reconnect your account in Settings.")
        return build("gmail", "v1", credentials=credentials)

    @classmethod
    def create_draft(cls, recipient, subject, body_html, resume_path):
        parsed_recipients = getaddresses([recipient or ""])
        if len(parsed_recipients) != 1 or not parsed_recipients[0][1]:
            raise ValueError("Enter one valid recipient email address in the job's Email field.")
        address = parsed_recipients[0][1].strip()
        if any(character.isspace() for character in address) or address.count("@") != 1:
            raise ValueError("The job's Email field is not a valid email address. Enter one address such as name@example.com.")
        try:
            to_header = Address(addr_spec=address)
        except ValueError as exc:
            raise ValueError("The job's Email field is not a valid email address. Enter one address such as name@example.com.") from exc
        message = EmailMessage()
        message["To"] = to_header
        message["Subject"] = subject
        message.set_content("This message contains an HTML cover letter. Open it in an HTML capable email client.")
        message.add_alternative(body_html, subtype="html")
        file_path = Path(resume_path)
        if file_path.is_file():
            subtype = "pdf" if file_path.suffix.lower() == ".pdf" else "vnd.openxmlformats-officedocument.wordprocessingml.document"
            message.add_attachment(file_path.read_bytes(), maintype="application", subtype=subtype, filename=file_path.name)
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
        return cls.service().users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()["id"]

    @classmethod
    def send_draft(cls, gmail_draft_id):
        return cls.service().users().drafts().send(userId="me", body={"id": gmail_draft_id}).execute()

    @classmethod
    def delete_draft(cls, gmail_draft_id):
        cls.service().users().drafts().delete(userId="me", id=gmail_draft_id).execute()
