import base64
from datetime import datetime, timezone

from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from app.models.email_account import EmailAccount
from app.models.email_message import EmailMessage
from app.services.email_account import get_gmail_creds
from app.services.email_processing import process_email_msg
from app.utils.db import _commit
from app.utils.email import extract_text



# Returns a gmail api client to make API requests
def get_email_service(
        db: Session,
        account: EmailAccount
):
    creds = get_gmail_creds(db, account)

    return build(
        "gmail",
        "v1",
        credentials=creds,
        cache_discovery=False
    )


# pulls a list of emails based on an EmailAccount. 
# page_token refers to emails on a specific page for faster lookup

def list_gmail_messages(
        db: Session,
        account: EmailAccount,
        page_token: str | None = None,
        max_results: int = 100
):
    service = get_email_service(db, account)

    response = (
        service.users()
        .messages()
        .list(
            userId="me",
            maxResults=max_results,
            pageToken=page_token
        )
        .execute()
    )

    return response


# Uses the a message id derived from a list to get the full message context

def get_gmail_message(
        db: Session,
        account: EmailAccount,
        message_id: str
):
    service = get_email_service(db, account)

    return(
        service.users()
        .messages()
        .get(
            userId="me",
            id=message_id,
            format="full"
        )
        .execute()
    )


def decode_gmail_body(data: str) -> str:
    # helper function to help decode each part of the body
    padding = "=" * (-len(data) % 4)
    decoded = base64.urlsafe_b64decode(data + padding)

    return decoded.decode("utf-8", errors="replace")

def rec_extract_body(part: dict) -> tuple[list[str], list[str]]:
    # recursively extracts the body by traveling through all parts depth-first
    plain_text = []
    html_text = []

    mime_type = part.get("mimeType")
    body_data = part.get("body", {}).get("data")

    if mime_type == "text/plain" and body_data:
        plain_text.append(decode_gmail_body(body_data))
    
    elif mime_type == "text/html" and body_data:
        html_text.append(decode_gmail_body(body_data))

    for child in part.get("parts", []):
        child_plain, child_html = rec_extract_body(child)
        plain_text.extend(child_plain)
        html_text.extend(child_html)

    return plain_text, html_text

def extract_gmail_body(message: dict):
    # extracts headers, payload, header_map, and starts the body recursion
    payload = message.get("payload", {})
    
    headers = {
        header["name"].lower(): header["value"]
        for header in payload.get("headers", [])
    }

    plain_text, html_text = rec_extract_body(payload)

    if plain_text:
        message_body = "\n".join(plain_text)
    elif html_text:
        message_body = extract_text("\n".join(html_text))
    else:
        message_body = None

    received= datetime.fromtimestamp(
        int(message["internalDate"]) / 1000,
        tz=timezone.utc
    )
    
    return {
        "provider_message_id": message["id"],
        "message_id": headers.get("message-id"),
        "sender": headers.get("from"),
        "recipient": headers.get("to"),
        "subject": headers.get("subject"),
        "received": received,
        "message_body": message_body,
    }


# saving gmail data to email messages
def save_gmail_message(
        db: Session, 
        account: EmailAccount,
        message_data: dict
) -> EmailMessage | None:
    # check for existing email account with duplicate message id
    exists = (
        db.query(EmailMessage)
        .filter(
            EmailMessage.email_account_id == account.id,
            EmailMessage.provider_message_id == message_data["provider_message_id"]
        )
        .first()
    )

    if exists:
        return None
    
    # create email message

    email_message = EmailMessage(
        email_account_id=account.id,
        provider_message_id=message_data["provider_message_id"],
        message_id=message_data["message_id"],
        sender=message_data["sender"],
        recipient=message_data["recipient"],
        subject=message_data["subject"],
        message_body=message_data["message_body"],
        received=message_data["received"]
    )

    # commit to db
    db.add(email_message)
    _commit(db)

    return email_message



def sync_gmail_messages(
        db: Session,
        account: EmailAccount,
        max_results: int = 100
) -> int:

    # get list of new email message ids
    # page token can be added at a later date
    response = list_gmail_messages(
        db=db,
        account=account,
        max_results=max_results
    )

    processed = 0

    # for each message id, get message, extract info, then process if not none
    for message in response.get("messages", []):
        gmail_message = get_gmail_message(
            db,
            account,
            message["id"]
        )

        message_data = extract_gmail_body(gmail_message)

        email_message = save_gmail_message(
            db,
            account,
            message_data
        )

        if email_message is None:
            continue

        process_email_msg(db, email_message.id)
        processed += 1


    return processed