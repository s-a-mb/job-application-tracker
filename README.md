# Job Application Tracker

A full-stack job application tracking system that centralizes job applications and automates application updates by processing incoming email correspondence.

The application integrates with Gmail to synchronize messages, identifies job-related correspondence and extracts relevant information, and generates proposed updates for users to review.

## Features

- **Application Management:** Create, view, update, and organize job applications, including company information, job titles, application status, and relevant dates.
- **Gmail Integration:** Securely connect Gmail accounts using OAuth 2.0 and synchronize incoming email messages.
- **Email Processing:** Classify incoming emails and extract relevant information, including company names, job titles, interview details, and deadlines.
- **Application Matching:** Match processed emails to existing job applications using extracted information.
- **Proposed Updates:** Automatically generate proposed application updates based on email content, allowing users to review, approve, or dismiss changes.
- **REST API:** Backend endpoints for managing applications, email messages, connected accounts, and proposed updates.

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Validation | Pydantic |
| Email Integration | Gmail API, OAuth 2.0 |
| Testing | Pytest |
| Development Environment | Docker |

## Architecture

The application uses a layered backend architecture that separates API routing, business logic, database operations, and data validation.

**Email Processing Workflow:**

1. Gmail messages are synchronized through the Gmail API.
2. Incoming messages are stored in the PostgreSQL database.
3. An email processing pipeline classifies messages and extracts relevant application information.
4. Extracted information is used to identify matching job applications.
5. Proposed application updates are generated based on the processed email.
6. Users can review, approve, or dismiss proposed updates.

## Getting Started

### Prerequisites

- Python 3.12+
- Docker and Docker Compose
- A Google Cloud project with the Gmail API enabled
- Gmail OAuth 2.0 credentials

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/s-a-mb/job-application-tracker.git
   cd job-application-tracker
   ```

2. Navigate to the backend directory:

   ```bash
   cd backend
   ```

3. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Configure environment variables by creating a `.env` file using the configuration options below.

6. Start the PostgreSQL development database using Docker Compose:

   ```bash
   docker compose up -d
   ```

7. Apply database migrations:

   ```bash
   alembic upgrade head
   ```

8. Start the development server:

   ```bash
   uvicorn app.main:app --reload
   ```

The API documentation is available at:

`http://localhost:8000/docs`

## Environment Variables

The backend uses environment variables for database configuration, Gmail authentication, and other application settings.

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL database connection string |
| `REDIS_URL` | Redis connection string |
| `GMAIL_CLIENT_ID` | Google OAuth client ID |
| `GMAIL_CLIENT_SECRET` | Google OAuth client secret |
| `GMAIL_REDIRECT_URI` | OAuth callback URL |
| `TOKEN_ENCRYPTION_KEY` | Encryption key used to protect stored OAuth tokens |

Never commit `.env` files, OAuth credentials, or encryption keys to version control.

## Running Tests

Run the automated test suite from the backend directory:

```bash
python -m pytest -v
```

## Project Status

This project is actively under development. Current development focuses on expanding application management functionality, improving email processing, and building the frontend experience.

## Future Improvements

- Frontend application interface and dashboard.
- Additional email provider integrations, including Outlook.
- Expanded application matching and email classification.
- Improved application analytics and reporting.
- AI-enhanced email processing.