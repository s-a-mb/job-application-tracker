from uuid import UUID

from sqlalchemy import update, select
from sqlalchemy.orm import Session

from app.models.email_message import EmailMessage
from app.models.email_processing import EmailProcessing
from app.models.enums import EmailCategory

from app.utils.db import _commit
from app.utils.email import prep_content

from app.services.email_classification import classify_email
from app.services.email_extraction import extract_email_info
from app.services.application_matching import match_application
from app.services.proposed_update import create_proposal

# Handles:
    # Email retrieval and validation
    # Email content preparation
    # Email classification -> new file
    # Info extraction -> new file
    # Application matching -> new file
    # Proposed application updates -> new file
    # User review and confirmation
    # Finalization and error handling

def create_email_processing(
        db: Session,
        email_message_id: UUID,
        category: EmailCategory,
        classification_method: str,
        confidence: float | None = None,
        classifier_version: str | None = None,
        extraction_result: dict | None = None
) -> EmailProcessing:
    processing = EmailProcessing(
        email_message_id=email_message_id,
        category=category,
        classification_method=classification_method,
        confidence=confidence,
        classifier_version=classifier_version,
        extraction_result=extraction_result
    )

    db.add(processing)

    return processing

def process_email_msg(
        db: Session,
        email_msg_id: UUID,
        force: bool = False
) -> EmailMessage | None:
    try:
        allowed_states = ["pending", "failed"]

        if force:
            allowed_states.append("processed")

        statement = (
            update(EmailMessage)
            .where(
                EmailMessage.id == email_msg_id,
                EmailMessage.process_state.in_(allowed_states)
            )
            .values(process_state="processing")
            .returning(EmailMessage.id)
        )

        statement_email = db.execute(statement).scalar_one_or_none()
        _commit(db)

        if statement_email is None:
            return db.get(EmailMessage, email_msg_id)

        email = db.get(EmailMessage, statement_email)

        if email is None:
            return None

        norm_subject, norm_body = prep_content(
            subject=email.subject,
            body=email.message_body,
            is_html=False
        )

        classification = classify_email(
            subject=norm_subject,
            body=norm_body
        )

        extraction = extract_email_info(
            sender=email.sender,
            subject=norm_subject,
            body=norm_body
        )

        processing = db.scalar(
            select(EmailProcessing).where(
                EmailProcessing.email_message_id == email.id
            )
        )

        if processing is None:
            create_email_processing(
                db=db,
                email_message_id=email.id,
                category=classification,
                classification_method="rule_based",
                classifier_version="1.0",
                extraction_result=extraction.model_dump(mode="json")
            )
        else:
            processing.category = classification
            processing.classification_method = "rule_based"
            processing.classifier_version = "1.0"
            processing.extraction_result = extraction.model_dump(mode="json")

        application = match_application(
            db=db,
            extraction_result=extraction.model_dump(mode="json")
        )

        if application is not None and application not in email.applications:
            email.applications.append(application)

        if application is not None:
            create_proposal(
                db=db,
                email=email,
                application=application,
                category=classification,
                extraction_result=extraction.model_dump(mode="json")
            )

        email.process_state = "processed"
        _commit(db)

    except Exception:
        db.rollback()

        try:
            email = db.get(EmailMessage, email_msg_id)

            if email is not None:
                email.process_state = "failed"
                _commit(db)

        except Exception:
            db.rollback()

        raise
    
    db.refresh(email)
    return email