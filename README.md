# Healthcare AI Assistant

A learning project: patients and healthcare professionals view **synthetic**
FHIR R4 records (Synthea) and ask questions about them.

> Not for real patients or medical decisions. Questions answered by AI are sent
> to Google Gemini. On the free tier Google may use and review that content.

## Parts

| Part | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | FastAPI |
| Database | PostgreSQL with pgvector |
| Sessions | Redis |
| AI | LangGraph agents, Gemini, RAG |

Security: Argon2id passwords, HTTP-only session cookies, roles (patient,
professional, admin), patient consent and an audit log.

## Architecture

```mermaid
flowchart TD
    U[Browser] --> W[React app served by nginx]
    W -->|/api| A[FastAPI backend]
    A --> S[(Redis: sessions)]
    A --> C{Login, role and consent checks}
    C --> D[(PostgreSQL + pgvector)]
    C -->|chat question| G[LangGraph router]
    G --> SA[Safety agent]
    G --> CA[Conditions agent]
    G --> IA[Items agent]
    G --> LA[Latest results agent]
    G --> RA[Records agent: RAG]
    CA --> D
    IA --> D
    LA --> D
    RA --> D
    CA --> L[Gemini]
    RA --> L
```

The router uses fixed word rules, not an AI model, so routing is predictable
and easy to test.

## Example questions

| Question | Agent | Calls Gemini? |
|---|---|---|
| List all conditions | Conditions | Yes, to write the answer |
| What medications are recorded? | Items | No |
| Any allergies? | Items | No |
| What was the last body weight? | Latest results | No |
| Has the patient had a flu shot? | Records (RAG) | Yes |
| What medicine should I take? | Safety (declines) | No |

## Who can see what

| Role | Access |
|---|---|
| Patient | Only their own record; can stop or restart sharing |
| Professional | Records of patients who have not stopped sharing |
| Admin | Appointments, professional availability, names and emails; no medical records |

Sharing is on by default in this demo.

An admin can pick the sender address for emails. In an emergency, an admin who
also has `BREAK_GLASS_KEY` can open all records for 15 minutes, including those
of patients who stopped sharing. Each use and reason is written to the audit log.

## Password reset

Use "Forgot password?" on the login page. In this demo the email arrives in the
Mailpit test inbox at http://127.0.0.1:8025.

## Install as an app (PWA)

Open the app in Chrome or Edge and choose "Install". This works on this
computer; installing on a phone needs the app to be served over HTTPS.

## Live readings (Kafka)

Simulated readings go through Kafka to a consumer that saves them. Open a
patient's "Live" tab, then run:

```powershell
docker compose exec consumer python -m src.streaming.producer --patient 1
```

## MCP server

`src/mcp/server.py` offers four tools to MCP clients: list patients, read a
record, ask a question, and email a patient an appointment update. It signs in with
`MCP_EMAIL` and `MCP_PASSWORD`, so roles, consent and audit logging apply.
Example client settings (use your own paths and account):

```json
{
  "mcpServers": {
    "healthcare": {
      "command": "C:\\path\\to\\project\\venv\\Scripts\\python.exe",
      "args": ["-m", "src.mcp.server"],
      "env": {
        "PYTHONPATH": "C:\\path\\to\\project",
        "MCP_EMAIL": "professional@example.com",
        "MCP_PASSWORD": "your-password"
      }
    }
  }
}
```

That file holds a password, so never commit it.

## Start the app

Needs Docker Desktop and a `.env` file (copy `.env.example` and fill it in).

```powershell
docker compose up -d --build --wait
```

Open http://127.0.0.1:3000. Stop it with `docker compose stop`.

If Windows refuses the port, add another one to `.env`, such as `WEB_PORT=5500`.

`docker compose down -v` **deletes the database**. Do not use `-v` unless you
want to load everything again.

## First-time setup (new computer or empty database)

Put `synthea_sample_data_fhir_r4_sep2019.zip` in `data/raw`, then:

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
```

The setup scripts in `docker/postgres/init` run only on an empty database.

## Accounts

```powershell
python scripts\create_user.py
python scripts\list_users.py
python scripts\reset_password.py
```

## Tests

```powershell
docker compose up -d --wait postgres redis
python -m pytest -q
cd frontend
npm test
npm run build
```

Backend tests use the local database and need the data loaded.

## Known limits

- "Search" questions work only for patients indexed with `index_records.py`.
- Safety checks match fixed phrases and can miss an emergency.
- No end-to-end browser tests or monitoring.
- Kafka and the test inbox have no login or encryption.
- Local use only: no HTTPS, and Redis has no password.
- MedicationAdministration, claims, care plans and imaging are not loaded.
