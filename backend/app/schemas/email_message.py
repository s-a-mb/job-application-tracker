from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from typing import Literal

EmailProcessState = Literal[
    "pending",
    "processing",
    "processed",
    "failed"
]

class EmailMessageCreate(BaseModel):
    forwarding_address_id: UUID | None = None
    provider_message_id: str | None = None
    message_id: str | None = None
    sender: str = Field(max_length=255)
    recipient: str = Field(max_length=255)
    subject: str | None = None
    message_body: str | None = None
    received: datetime

class EmailMessageRead(EmailMessageCreate):
    id: UUID
    process_state: str # change to enum later
    create_time: datetime

    model_config = ConfigDict(from_attributes=True)

class EmailMessageUpdate(BaseModel):
    process_state: EmailProcessState

class EmailMessageList(BaseModel):
    items: list[EmailMessageRead]
    total: int
    has_more: bool # used to determine whether email service can pull more emails via pagination