from uuid import UUID

from app.database import session_local
from app.services.email_processing import process_email_msg

EMAIL_ID = UUID("90928366-8251-45b6-8624-95e10fc4ec1c")

db = session_local()

try:
    email = process_email_msg(
        db=db,
        email_msg_id=EMAIL_ID,
        force=True
    )

    if email is None:
        print("Email not found.")
    else:
        print(f"Subject: {email.subject}")
        print(f"Processing state: {email.process_state}")
        print("Email reprocessed successfully.")

finally:
    db.close()