
from fastapi import FastAPI

from app.api.routes import (
    applications,
    health,
    email_messages,
    proposed_updates,
    gmail_auth,
    gmail
)

app = FastAPI(
    title="Task Runner API",
    description="API for scheduling and executing distributed tasks.",
    version="0.1.0",
)

app.include_router(health.router)
app.include_router(applications.router)
app.include_router(email_messages.router)
app.include_router(proposed_updates.router)
app.include_router(gmail_auth.router)
app.include_router(gmail.router)