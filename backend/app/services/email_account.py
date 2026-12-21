from datetime import datetime, timezone
import requests

from sqlalchemy.orm import Session
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials

from app.config import settings
from app.models.email_account import EmailAccount
from app.utils.db import _commit
from app.utils.token_encryption import encrypt_token, decrypt_token


def save_gmail_account(
        db: Session,
        email_address: str,
        credentials
) -> EmailAccount:
    account = (
        db.query(EmailAccount)
        .filter(
            EmailAccount.provider == "gmail", # might later support other types, could become a var
            EmailAccount.email_address == email_address
        )
        .first()
    )

    if account is None:
        account = EmailAccount(
            provider="gmail",
            email_address=email_address,
        )
        db.add(account)

    account.access_token_ENCR = encrypt_token(credentials.token)

    if credentials.refresh_token:
        account.refresh_token_ENCR = encrypt_token(
            credentials.refresh_token
        )

    account.token_expiry = credentials.expiry
    account.scopes = credentials.scopes or [
        "https://www.googleapis.com/auth/gmail.readonly"
    ]
    account.status = "connected"

    _commit(db)

    return account


def refresh_gmail_credentials(account: EmailAccount) -> Credentials:
    if not account.refresh_token_ENCR:
        raise ValueError("Gmail account has not refresh token")

    re_tkn = decrypt_token(account.refresh_token_ENCR)

    creds = Credentials(
        token=None,
        refresh_token=re_tkn,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.gmail_client_id,
        client_secret=settings.gmail_client_secret,
        scopes=account.scopes
    )

    creds.refresh(GoogleAuthRequest())

    if not creds.token:
        raise RuntimeError("Google did not return an access token")

    account.access_token_ENCR = encrypt_token(creds.token)
    account.token_expiry = creds.expiry

    return creds


def get_gmail_creds(
        db: Session, 
        account: EmailAccount
) -> Credentials:
    if account.provider != "gmail":
        raise ValueError("Account is not Gmail account")

    if (
        account.token_expiry is None
        or account.token_expiry <= datetime.now(timezone.utc)
    ):
        creds = refresh_gmail_credentials(account)
        _commit(db)
        return creds

    creds = Credentials(
        token=decrypt_token(account.access_token_ENCR),
        refresh_token=decrypt_token(account.refresh_token_ENCR)
        if account.refresh_token_ENCR else None,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.gmail_client_id,
        client_secret=settings.gmail_client_secret,
        scopes=account.scopes
    )

    return creds


def disconnect_email_account(
    db: Session,
    account: EmailAccount
) -> EmailAccount:
    token = (
        decrypt_token(account.refresh_token_ENCR)
        if account.refresh_token_ENCR
        else decrypt_token(account.access_token_ENCR)
    )

    response = requests.post(
        "https://oauth2.googleapis.com/revoke",
        data={"token": token},
        timeout=10
    )
    response.raise_for_status()

    account.status = "disconnected"

    _commit(db)
    db.refresh(account)

    return account