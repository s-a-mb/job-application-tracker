from uuid import UUID
from datetime import datetime

from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from collections.abc import Sequence

from app.models.email_message import EmailMessage
from app.schemas.email_message import EmailMessageCreate, EmailMessageUpdate

from app.utils.db import _commit

def create_email_msg(
    db: Session,
    email_msg: EmailMessageCreate
) -> EmailMessage:
    db_email_msg = EmailMessage(
        **email_msg.model_dump(),
        process_state="pending"
    )

    db.add(db_email_msg)
    _commit(db)
    db.refresh(db_email_msg)

    return db_email_msg

def get_email_msgs(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        process_state: str | None = None,
        search: str | None = None,
        after: datetime | None = None,
        before: datetime | None = None
) -> tuple[Sequence[EmailMessage], int]:
    statement = select(EmailMessage)

    if process_state is not None:
        statement = statement.where(
            EmailMessage.process_state == process_state
        )

    if search is not None:
        pattern = f"%{search}%"
        statement = statement.where(
            or_(
                EmailMessage.sender.ilike(pattern),
                EmailMessage.subject.ilike(pattern)
            )
        )

    if before is not None:
        statement = statement.where(    
            EmailMessage.received <= before 
        ) 

    if after is not None:
        statement = statement.where(    
            EmailMessage.received >= after 
        )

    total = int(
        db.scalar(
            select(func.count()).select_from(statement.subquery())
        ) or 0
    )
    
    statement = (
        statement
        .order_by(EmailMessage.received.desc())
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all(), total

def get_email_msg(
        db: Session,
        email_msg_id: UUID
) -> EmailMessage | None:
    return db.get(EmailMessage, email_msg_id)

def update_email_msg(
        db: Session,
        email_msg_id: UUID,
        email_message: EmailMessageUpdate
) -> EmailMessage | None:
    db_email_msg = db.get(EmailMessage, email_msg_id)

    if db_email_msg is None:
        return None

    update_data = email_message.model_dump()

    for field, value in update_data.items():
        setattr(db_email_msg, field, value)

    _commit(db)
    db.refresh(db_email_msg)

    return db_email_msg

def delete_email_msg(
    db: Session,
    email_msg_id: UUID
) -> bool:
    db_email_msg = db.get(EmailMessage, email_msg_id)
    
    if db_email_msg is None:
        return False

    db.delete(db_email_msg)
    _commit(db)

    return True