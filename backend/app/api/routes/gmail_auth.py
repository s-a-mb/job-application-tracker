# FOR TESTING
import os
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
# FOR TESTING

import secrets
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from app.config import settings
from app.dependencies import get_db
from app.services import email_account

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth/gmail",
    tags=["Gmail Authentication"]
)

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]

# abstracted method for creating a config at runtime rather than storing it
def create_gmail_flow(state: str | None = None) -> Flow:
    client_config = {
        "web": {
            "client_id": settings.gmail_client_id,
            "client_secret": settings.gmail_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.gmail_redirect_uri]
        }
    }

    return Flow.from_client_config(
        client_config,
        scopes=GMAIL_SCOPES,
        redirect_uri=settings.gmail_redirect_uri,
        state=state
    )



@router.get("/connect")
def connect_gmail():
    if not settings.gmail_client_id or not settings.gmail_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gmail OAuth credentials are not configured"
        )

    state = secrets.token_urlsafe(32)
    flow = create_gmail_flow(state)

    authorization_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    code_verifier = flow.code_verifier

    if not code_verifier:
        raise RuntimeError("OAuth code verifier was not generated")

    response = RedirectResponse(authorization_url)

    response.set_cookie(
        key="gmail_oauth_state",
        value=state,
        httponly=True,
        secure=False, # IMPORTANT!!!!! CHANGE TO TRUE ONCE RUNNING ON HTTPS!!!!!
        samesite="lax",
        max_age=600,
        path="/auth/gmail"
    )

    response.set_cookie(
        key="gmail_code_verifier",
        value=code_verifier,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=600,
        path="/auth/gmail"
    )

    return response



@router.get("/callback")
def gmail_callback(
    request: Request,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db)
):
    expected_state = request.cookies.get("gmail_oauth_state")
    code_verifier = request.cookies.get("gmail_code_verifier")

    if (
        not expected_state
        or not state
        or not secrets.compare_digest(expected_state, state)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state"
        )

    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Gmail authorization failed: {error}"
        )

    # implement clear state cookie at a later date???

    flow = create_gmail_flow(expected_state)
    flow.code_verifier = code_verifier

    try:
        flow.fetch_token(authorization_response=str(request.url))
        credentials = flow.credentials

        gmail = build(
            "gmail",
            "v1",
            credentials=credentials,
            cache_discovery=False
        )

        profile = gmail.users().getProfile(userId="me").execute()
        email_address = profile["emailAddress"]

    except Exception:
        logger.exception("Gmail OAuth callback failed")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to complete Gmail authorization"
        )

    # CREATE OR UPDATE EMAIL ACCOUNT
    email_account.save_gmail_account(
        db=db,
        email_address=email_address,
        credentials=credentials
    )

    response = JSONResponse({
        "message": "Gmail account connected successfully",
        "email_address": email_address
    })

    response.delete_cookie(
        key="gmail_oauth_state",
        path="/auth/gmail"
    )

    response.delete_cookie(
        key="gmail_code_verifier",
        path="/auth/gmail"
    )

    return response