from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, status, Query, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.email_message import (
    EmailMessageCreate,
    EmailMessageRead,
    EmailMessageUpdate,
    EmailMessageList,
    EmailProcessState
)
from app.services import email_message
from app.services.email_processing import process_email_msg

from app.utils.http import raise_not_found

router = APIRouter(
    prefix="/email-messages",
    tags=["Email Messages"]
)


@router.post(
    "",
    response_model=EmailMessageRead,
    status_code=status.HTTP_201_CREATED
)
def create_email_msg(
    email: EmailMessageCreate,
    db: Session = Depends(get_db)
):
    return email_message.create_email_msg(db, email)


@router.get(
    "",
    response_model=EmailMessageList
)
def get_email_msgs(
    db: Session = Depends(get_db),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    process_state: EmailProcessState | None = Query(default=None),
    search: str | None = Query(default=None),
    after: datetime | None = Query(default=None),
    before: datetime | None = Query(default=None),

):
    
    if after and before and after > before:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format, after cannot be later than before"
        )
    
    emails, total = email_message.get_email_msgs(
        db,
        skip,
        limit,
        process_state,
        search,
        after,
        before
    )

    return {
        "items": emails,
        "total": total,
        "has_more": skip + len(emails) < total
    }



@router.get(
    "/{email_msg_id}",
    response_model=EmailMessageRead
)
def get_email_msg(
    email_msg_id: UUID,
    db: Session = Depends(get_db)
):
    email = email_message.get_email_msg(db, email_msg_id)

    if email is None:
        raise_not_found("Email message not found")

    return email



@router.post(
    "/{email_msg_id}/process",
    response_model=EmailMessageRead
)
def process_email(
    email_msg_id: UUID,
    db: Session = Depends(get_db),
    force: bool = Query(default=False)
):
    email = process_email_msg(
        db=db,
        email_msg_id=email_msg_id,
        force=force
    ) 

    if email is None:
        raise_not_found("Email message not found")

    return email



@router.patch(
    "/{email_msg_id}",
    response_model=EmailMessageRead
)
def update_email_msg(
    email_msg_id: UUID,
    email: EmailMessageUpdate,
    db: Session = Depends(get_db)
):
    update = email_message.update_email_msg(
        db,
        email_msg_id,
        email
    )

    if update is None:
        raise_not_found("Email message not found")

    return update


@router.delete(
    "/{email_msg_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_email_msg(
    email_msg_id: UUID,
    db: Session = Depends(get_db)
):
    deleted = email_message.delete_email_msg(db, email_msg_id)

    if not deleted:
            raise_not_found("Email message not found")
