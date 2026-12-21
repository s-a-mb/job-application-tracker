from app.database import session_local
from app.models.email_account import EmailAccount
from app.services.gmail import sync_gmail_messages


db = session_local()

try:
    account = (
        db.query(EmailAccount)
        .filter(EmailAccount.provider == "gmail")
        .first()
    )

    if account is None:
        raise RuntimeError("No Gmail account connected")

    synced_count = sync_gmail_messages(
        db=db,
        account=account,
        max_results=5
    )

    print(f"New messages processed: {synced_count}")

finally:
    db.close()