import email
import imaplib
import os
import re
from email import policy
from html.parser import HTMLParser
from pathlib import Path
from dotenv import load_dotenv

# Φόρτωση μεταβλητών από το .env
load_dotenv()


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Λείπει η υποχρεωτική μεταβλητή '{name}' από το αρχείο .env")
    return value


IMAP_SERVER = os.getenv("IMAP_SERVER", "mail.sch.gr")
IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))
USERNAME = get_required_env("EMAIL_USER")
PASSWORD = get_required_env("EMAIL_PASS")
FOLDER = os.getenv("EMAIL_FOLDER", "INBOX")
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "exported_emails"))
SEARCH_CRITERIA = os.getenv("SEARCH_CRITERIA", '(SINCE "01-Sep-2026")')


class HTMLToText(HTMLParser):
    """Απλός μετατροπέας HTML σε καθαρό κείμενο."""
    def __init__(self):
        super().__init__()
        self.parts = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip = True
        elif tag in ("p", "br", "div", "tr", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = False

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)

    def get_text(self) -> str:
        text = "".join(self.parts)
        return re.sub(r"\n{3,}", "\n\n", text).strip()


def sanitize_filename(text: str, max_len: int = 50) -> str:
    """Καθαρίζει το θέμα ώστε να είναι έγκυρο όνομα αρχείου στα Windows."""
    if not text:
        return "χωρις_θεμα"
    clean = re.sub(r'[<>:"/\\|?*\r\n\t]+', " ", text)
    clean = re.sub(r"\s+", "_", clean.strip())
    return clean[:max_len].strip("_") or "email"


def extract_body(msg: email.message.EmailMessage) -> str:
    """Εξάγει το σώμα του email (προτιμά plain text, αλλιώς καθαρίζει HTML)."""
    body_part = msg.get_body(preferencelist=("plain", "html"))
    if body_part is None:
        return ""

    try:
        content = body_part.get_content()
    except Exception:
        payload = body_part.get_payload(decode=True) or b""
        content = payload.decode("utf-8", errors="replace")

    if body_part.get_content_type() == "text/html":
        parser = HTMLToText()
        parser.feed(content)
        return parser.get_text()

    return content.strip()


def export_emails():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT) as mail:
        mail.login(USERNAME, PASSWORD)
        status, _ = mail.select(FOLDER, readonly=True)
        if status != "OK":
            raise RuntimeError(f"Αδυναμία ανοίγματος φακέλου: {FOLDER}")

        status, data = mail.search(None, SEARCH_CRITERIA)
        if status != "OK":
            raise RuntimeError("Αποτυχία αναζήτησης μηνυμάτων.")

        msg_ids = data[0].split()
        print(f"Βρέθηκαν {len(msg_ids)} μηνύματα. Ξεκινάει η εξαγωγή...")

        for idx, msg_id in enumerate(msg_ids, start=1):
            status, msg_data = mail.fetch(msg_id, "(RFC822)")
            if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                continue

            raw_bytes = msg_data[0][1]
            msg = email.message_from_bytes(raw_bytes, policy=policy.default)

            sender = str(msg.get("From", "")).strip()
            recipient = str(msg.get("To", "")).strip()
            subject = str(msg.get("Subject", "")).strip()
            body = extract_body(msg)

            txt_content = (
                f"Από: {sender}\n"
                f"Προς: {recipient}\n"
                f"Θέμα: {subject}\n\n"
                f"{body}\n"
            )

            safe_subject = sanitize_filename(subject)
            filename = f"{idx:03d}_{safe_subject}.txt"
            filepath = OUTPUT_DIR / filename

            filepath.write_text(txt_content, encoding="utf-8")

        print(f"Ολοκληρώθηκε! Τα αρχεία αποθηκεύτηκαν στο: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    export_emails()