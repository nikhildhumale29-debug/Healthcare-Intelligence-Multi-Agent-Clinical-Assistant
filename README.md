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
- No password reset by email, mobile app (PWA), or end-to-end browser tests.
- Local use only: no HTTPS, and Redis has no password.
- MedicationAdministration, claims, care plans and imaging are not loaded.
