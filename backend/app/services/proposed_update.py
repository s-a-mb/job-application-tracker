from uuid import UUID

from sqlalchemy.orm import Session
from datetime import datetime, timezone
from sqlalchemy import select

from app.models.job_application import JobApplication
from app.models.proposed_update import ProposedUpdate
from app.models.email_message import EmailMessage
from app.models.enums import EmailCategory
from app.models.application_event import ApplicationEvent

from app.utils.db import _commit


PROPOSAL_MAPPING = {
    EmailCategory.APPLICATION_CONFIRMATION: {
        "event_type": "application_received",
        "title": "Application received",
        "proposed_status": None
    },
    EmailCategory.ASSESSMENT_INVITATION: {
        "event_type": "assessment_received",
        "title": "Assessment invitation received",
        "proposed_status": "assessment"
    },
    EmailCategory.INTERVIEW_INVITATION: {
        "event_type": "interview_scheduled",
        "title": "Interview scheduled",
        "proposed_status": "interviewing"
    },
    EmailCategory.REJECTION: {
        "event_type": "rejection_received",
        "title": "Application rejected",
        "proposed_status": "rejected"
    },
    EmailCategory.OFFER: {
        "event_type": "offer_received",
        "title": "Offer received",
        "proposed_status": "offer"
    }
}

ALLOWED_STATUS_TRANSITIONS = {
    "noted": {"assessment", "interviewing", "rejected", "offer"},
    "applied": {"assessment", "interviewing", "rejected", "offer"},
    "assessment": {"interviewing", "rejected", "offer"},
    "interviewing": {"offer", "rejected"},
    "offer": set(),
    "rejected": set(),
    "withdraw": set(),
    "archived": set()
}

def get_extracted_source(
          extraction_result: dict | None,
          field: str
) -> str | None:
    field_data = (extraction_result or {}).get(field)
    return field_data.get("source_text") if field_data else None
def create_proposal(
        db: Session,
        email: EmailMessage,
        application: JobApplication,
        category: EmailCategory,
        extraction_result: dict | None
) -> ProposedUpdate | None:
    mapping = PROPOSAL_MAPPING.get(category)

    if mapping is None:
        return None

    proposal = db.scalar(
        select(ProposedUpdate).where(
            ProposedUpdate.email_message_id == email.id,
            ProposedUpdate.event_type == mapping["event_type"]
        )
    )

    if proposal is not None and proposal.review_status != "pending":
            return proposal

    if proposal is None:
        proposal = ProposedUpdate(
            email_message_id=email.id,
            event_type=mapping["event_type"],
        )
        db.add(proposal)

    proposal.job_application_id = application.id
    proposal.title=mapping["title"]
    proposal.proposed_status=mapping["proposed_status"]

    proposal.description = (
         get_extracted_source(extraction_result, "interview_datetime")
         if category == EmailCategory.INTERVIEW_INVITATION
         else None
    )

    proposal.occurred_time = email.received

    return proposal



# for api endpoints

def can_update_status(
          current: str,
          proposed: str
) -> bool:
    return proposed in ALLOWED_STATUS_TRANSITIONS.get(
        current,
        set()
    )

def get_proposed_updates(
        db: Session,
        review_status: str | None = None,
        skip: int = 0,
        limit: int = 100
) -> list[ProposedUpdate]:
    statement = select(ProposedUpdate)

    if review_status is not None:
        statement = statement.where(
            ProposedUpdate.review_status == review_status
        )

    statement = (
        statement
        .order_by(ProposedUpdate.create_time.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())



def approve_proposal(
        db: Session,
        proposal_id: UUID
) -> ProposedUpdate | None:
    proposal = db.get(ProposedUpdate, proposal_id)

    if proposal is None:
        return None

    if proposal.review_status != "pending":
         return proposal

    event = ApplicationEvent(
        job_application_id = proposal.job_application_id,
        email_message_id=proposal.email_message_id,
        event_type=proposal.event_type,
        title=proposal.title,
        description=proposal.description,
        occurred_time=proposal.occurred_time or datetime.now(timezone.utc)
    )

    db.add(event)

    if proposal.proposed_status is not None:
        application = proposal.job_application

        if can_update_status(
             application.status,
             proposal.proposed_status
        ):
             
            application.status = proposal.proposed_status

    proposal.review_status = "approved"
    proposal.reviewed_time = datetime.now(timezone.utc)

    _commit(db)
    db.refresh(proposal)

    return proposal

def dismiss_proposal(
        db: Session,
        proposal_id: UUID
) -> ProposedUpdate | None:
    proposal = db.get(ProposedUpdate, proposal_id)

    if proposal is None:
        return None

    if proposal.review_status != "pending":
        return proposal

    proposal.review_status = "dismissed"
    proposal.reviewed_time = datetime.now(timezone.utc)

    _commit(db)
    db.refresh(proposal)

    return proposal