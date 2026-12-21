from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.email_account import EmailAccount
from app.services.gmail import sync_gmail_messages
from app.services.email_account import disconnect_email_account
# raise_not_found helper not typechecking????

router = APIRouter(
    prefix="/gmail",
    tags=["Gmail"]
)



@router.post("/sync/{account_id}")
def sync_gmail(
    account_id: UUID,
    db: Session = Depends(get_db)
):
    account = (
        db.query(EmailAccount)
        .filter(EmailAccount.id == account_id)
        .first()
    )

    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email account not found"
        )

    if account.provider != "gmail":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is not a Gmail account"
        )

    if account.status != "connected":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gmail account is not connected"
        )

    synced = sync_gmail_messages(db, account)

    return {
        "message": "Gmail synchronization completed",
        "synced_count": synced
    }



@router.patch("/accounts/{account_id}/disconnect")
def disconnect_gmail(
    account_id: UUID,
    db: Session = Depends(get_db)
):
    account = db.query(EmailAccount).filter(
        EmailAccount.id == account_id
    ).first()

    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND
        )

    if account.provider != "gmail":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is not associated with Gmail"
        )

    disconnect_email_account(db, account)

    return {
        "message": "Gmail account disconnected",
        "email_address": account.email_address
    }

