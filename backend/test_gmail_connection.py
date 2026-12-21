from app.database import session_local
from app.models.email_account import EmailAccount
from app.services.gmail import list_gmail_messages, get_gmail_message, extract_gmail_body, save_gmail_message


db = session_local()

try:
    account = (
        db.query(EmailAccount)
        .filter(EmailAccount.provider == "gmail")
        .first()
    )

    if account is None:
        raise RuntimeError("No Gmail account connected")

    response = list_gmail_messages(
        db=db,
        account=account,
        max_results=5
    )

    messages = response.get("messages", [])

    print(f"Retrieved {len(messages)} message IDs")

    saved_count = 0

    for message in messages:
        gmail_message = get_gmail_message(
            db=db,
            account=account,
            message_id=message["id"]
        )

        message_data = extract_gmail_body(gmail_message)

        email_message = save_gmail_message(
            db=db,
            account=account,
            message_data=message_data
        )

        if email_message:
            saved_count += 1
            print(f"Saved {message_data['subject']}")
        else:
            print(f"Already exists: {message_data['subject']}")

    print(f"\nNew messages saved: {saved_count}")

finally:
    db.close()