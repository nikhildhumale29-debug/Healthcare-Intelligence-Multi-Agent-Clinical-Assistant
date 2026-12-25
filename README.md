# Healthcare AI Assistant

A learning project with patient, doctor and admin screens over **synthetic**
FHIR R4 records (Synthea), an AI assistant for questions about a record, and
appointment management.

> Not for real patients or medical decisions. AI questions and record text are
> sent to Google Gemini. On the free tier Google may use and review that content.

## Features

| Who | What they can do |
|---|---|
| Patient | See their own record, ask questions, stop or restart sharing |
| Doctor (professional) | See shared records, ask questions, view "My calendar", change their email and password |
| Admin | Book, reschedule and cancel appointments, set doctor hours, add, remove and restore doctors, add patients, manage patient phone numbers, choose the email sender |
| Pathology | Add test reports with a PDF (up to 5 MB); no access to medical records |

Also: password reset by email, appointment SMS (test mode by default),
installable web app (PWA), simulated live readings through Kafka, and an MCP
server for AI apps.

## Technology

| Part | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, TanStack Query |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL with pgvector |
| Sessions and limits | Redis |
| AI | LangGraph, Gemini for chat and embeddings, RAG with Self-RAG checks |
| Streaming | Apache Kafka |
| Email (local test) | Mailpit |
| SMS (optional) | Twilio |
| Running | Docker Compose |

## Architecture

```mermaid
flowchart TD
    U[Browser] --> W[React app served by nginx]
    M[MCP client] --> S[MCP server]
    W -->|/api| A[FastAPI backend]
    S -->|/api| A
    A --> R[(Redis)]
    A --> C{Login, role and consent checks}
    C --> D[(PostgreSQL + pgvector)]
    C -->|chat question| G[LangGraph router]
    G --> AG[Safety, conditions, items and latest agents]
    G --> SR
    subgraph SR[Records agent: Self-RAG]
        direction TB
        RT[Retrieve top 6 chunks] --> GR[Grade relevance]
        GR -->|no relevant chunks| NA[Return not enough information]
        GR -->|relevant chunks| GE[Generate answer from kept chunks]
        GE --> CK{Supported and useful?}
        CK -->|yes| OK[Return answer with citations]
        CK -->|no, retry up to 2 rounds| RW[Rewrite search query]
        RW --> RT
        CK -->|no, rounds used up| NA
    end
    AG --> D
    RT --> D
    GR --> L[Gemini]
    GE --> L
    CK --> L
    A --> E[Mailpit or SMTP server]
    A --> T[SMS: test log or Twilio]
    P[Reading simulator] --> K[Kafka] --> N[Consumer] --> D
```

## Start the app

Needs Docker Desktop and a `.env` file (copy `.env.example` and fill it in).

```powershell
docker compose up -d --build --wait
```

| Address | What it is |
|---|---|
| http://127.0.0.1:3000 | The app |
| http://127.0.0.1:8025 | Test inbox for all emails |

Stop with `docker compose stop`. If Windows refuses port 3000, set
`WEB_PORT=5500` in `.env`. `docker compose down -v` **deletes the database**.

## First-time setup (empty database)

Put `synthea_sample_data_fhir_r4_sep2019.zip` in `data/raw`, fill in `.env`,
then run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d --wait postgres redis
python -m alembic upgrade head
python scripts\load_fhir_to_postgres.py
python scripts\load_items.py
python scripts\index_records.py --limit 5
python scripts\create_user.py
docker compose up -d --build --wait
```

The scripts in `docker/postgres/init` run only when the database is first made.

Optional demo data: `python scripts\name_patients.py` gives made-up names, and
`python scripts\create_demo_patients.py` makes patient logins. The latter writes
plain passwords to `demo_accounts.csv`, which Git ignores.

## Accounts

```powershell
python scripts\create_user.py      # patient, professional, admin or pathology
python scripts\list_users.py       # emails and roles, never passwords
python scripts\reset_password.py
```

An admin can also add a doctor on the dashboard. The doctor receives a one-time
link, valid for 24 hours, to set a password.

### When a doctor leaves

**Remove** on the dashboard closes the account: the doctor is logged out and
cannot log in, and their upcoming appointments are cancelled, logged and
emailed to patients. The record is kept, so old appointments still show the
name. **Restore** reopens the account and emails a new password link; cancelled
appointments stay cancelled.

### Patient phone numbers

On the admin **Patients** page, use **Add**, **Edit** or **Remove** in the
Phone column. New numbers need a country code, such as `+919876543210`.
`python scripts\set_phone.py` does the same from PowerShell.

## Appointments

- Bookings for one doctor must be at least 30 minutes apart.
- Once a doctor has upcoming hours entered, bookings must fall inside them.
- Booking, rescheduling and cancelling send emails (times shown in UTC) and are
  written to the appointment log.
- Calendar times in the app use the browser's time zone. Doctor hours use
  `Asia/Kolkata` unless `APP_TIMEZONE` is set for the backend.

## Asking questions

| Question | Agent | Calls Gemini? |
|---|---|---|
| List all conditions | Conditions | Yes |
| What medications are recorded? | Items | No |
| What was the last body weight? | Latest results | No |
| Has the patient had a flu shot? | Records (RAG) | Yes |
| What medicine should I take? | Safety (declines) | No |

The router uses fixed word rules. "Records" questions work only for patients
indexed with `scripts\index_records.py`, which also calls Gemini.

### How record answers are checked (Self-RAG)

Records questions use Self-RAG (`src/retrieval/self_rag.py`). Each answer goes
through these steps:

1. **Retrieve** the 6 closest chunks from the patient's indexed record.
2. **Grade**: Gemini keeps only the chunks that help answer the question.
3. **Generate**: Gemini answers using only the kept chunks, with citations.
4. **Check**: Gemini checks that every claim is supported by a chunk and that
   the answer addresses the question.
5. **Retry**: if a check fails, the search query is rewritten and the steps run
   again, up to 2 rounds.
6. **Give up**: if the answer still fails, the reply is "I can't find enough
   information in the records to answer that. Please ask a doctor." The system
   does not guess.

A records question makes several Gemini calls, so it is slower and uses more
free-tier quota than before. To reduce this, set `MAX_ROUNDS = 1` in
`src/retrieval/self_rag.py`.

## Sending real emails

By default, emails go only to the Mailpit test inbox at http://127.0.0.1:8025.
To send them to a real Gmail inbox, set the SMTP settings in `.env`:

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your.address@gmail.com
SMTP_PASSWORD=your-16-character-app-password
SMTP_FROM=your.address@gmail.com
```

1. Turn on 2-Step Verification for your Google account.
2. Create an App Password (Google Account → Security → App passwords) and use
   it as `SMTP_PASSWORD`. Do not use your normal Gmail password.
3. Set the patient's email address to the Gmail address you want to test with.
   Appointment emails go to the address stored on the patient's account.
4. Restart with `docker compose up -d --build --wait`, then book, reschedule or
   cancel an appointment to trigger an email.

Notes:

- Only send to an inbox you control, or one whose owner has agreed. This project
  uses synthetic data and is not for real patients.
- Never commit `.env` or the app password. `.env` is in `.gitignore`.
- Emails show times in UTC.

## Appointment SMS

A doctor (if the patient allows sharing) or an admin can text a patient about
an appointment, through the MCP tool `send_appointment_sms` or
`POST /api/v1/patients/{id}/appointment-sms`. The number is always the one
saved for the patient, and each patient can get at most 5 messages an hour.
Sending a message does not book or change an appointment.

By default this is **test mode**: nothing is sent and the message is only
logged.

```powershell
docker compose logs api
```

To send real messages through Twilio, set these in `.env` and restart:

```
SMS_MODE=twilio
SMS_ALLOWED_NUMBERS=+919876543210
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_FROM=your-twilio-number
```

Only numbers listed in `SMS_ALLOWED_NUMBERS` receive messages. Check Twilio's
current prices and rules for your country first: a free trial may not allow
your own message text. Real Twilio sending has not been tried in this project.

## Security

- Argon2id password hashes and HTTP-only session cookies.
- Sessions end after 30 minutes idle or 4 hours in total.
- Role checks in the backend, login rate limits and an audit log.
- Sharing is **on by default**; a patient can switch it off.
- Emergency access: an admin who has `BREAK_GLASS_KEY` can open all records for
  15 minutes, including unshared ones, after giving a reason. It is audited.

## Live readings (Kafka)

Open a patient's "Live (simulated)" tab, then run:

```powershell
docker compose exec consumer python -m src.streaming.producer --patient 1
```

## MCP server

`src/mcp/server.py` offers `list_patients`, `get_record`, `ask_about_patient`,
`send_appointment_update` (email) and `send_appointment_sms`. It signs in as
one user, so the same access rules apply. An admin login can only use the two
message tools, unless emergency access is active. Those tools send a message
and do not save an appointment.

```json
{
  "mcpServers": {
    "healthcare": {
      "command": "C:\\path\\to\\project\\venv\\Scripts\\python.exe",
      "args": ["-m", "src.mcp.server"],
      "env": {
        "PYTHONPATH": "C:\\path\\to\\project",
        "MCP_EMAIL": "user@example.com",
        "MCP_PASSWORD": "your-password"
      }
    }
  }
}
```

That settings file holds a password, so never commit it.

## Tests

```powershell
docker compose up -d --wait postgres redis
python -m pytest -q
npm --prefix frontend test
```

Backend tests use the local database and need the data loaded.
`scripts\run_update.ps1` runs all tests, then rebuilds and starts the app.

## Known limits

- Safety checks match fixed phrases and can miss an emergency.
- Self-RAG reduces wrong answers but does not remove them, because Gemini also
  grades its own answers. Clinical details should be confirmed by a doctor.
- No end-to-end browser tests or monitoring.
- Local use only: no HTTPS, and Redis, Kafka and the test inbox have no login.
- Installing the app on a phone needs HTTPS.
- MedicationAdministration, claims, care plans and imaging are not loaded.
