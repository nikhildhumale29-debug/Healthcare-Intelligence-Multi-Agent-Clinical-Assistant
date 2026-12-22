# PostgreSQL Database Setup

## 1. Overview

The Healthcare Intelligence project uses PostgreSQL 18 as its relational database.

PostgreSQL runs inside Docker Desktop through Docker Compose. The Python application connects to PostgreSQL using SQLAlchemy and Psycopg 3.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Python | 3.13.9 |
| Database | PostgreSQL 18 |
| Containerization | Docker |
| Orchestration | Docker Compose |
| ORM | SQLAlchemy |
| PostgreSQL Driver | Psycopg 3 |
| Configuration | Pydantic Settings |
| Migrations | Alembic |

## 3. Database Configuration

Database name: `healthcare_intelligence`

Database administrator: `postgres`

Application user: `healthcare_app`

Host address: `127.0.0.1`

Host port: `5433`

PostgreSQL container port: `5432`

The application uses a restricted PostgreSQL account rather than the database administrator account.

## 4. Database Schemas

The database is organized into three schemas:

### clinical
Stores clinical and healthcare-related application data.

### analytics
Stores analytical datasets, reporting tables, and aggregated information.

### audit
Reserved for audit records and controlled audit operations.

The `audit` schema is owned by the PostgreSQL administrator. The application account has usage permission but cannot create objects in this schema.

## 5. Environment Configuration

Create a local `.env` file in the project root.

Use `.env.example` as a template.

Required PostgreSQL variables:

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST_PORT`

Required Python application variables:

- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`

Never commit `.env` or real database credentials to Git.

## 6. Start PostgreSQL

From the project root, run:

```powershell
docker compose up -d postgres
```

## 7. Verify PostgreSQL

```powershell
docker compose ps
```

The expected container status is:

`Up (healthy)`

Check database readiness:

```powershell
docker compose exec postgres pg_isready -U postgres -d healthcare_intelligence
```

## 8. Python Database Connection

The database integration is implemented in:

- `src/database/config.py`
- `src/database/connection.py`
- `src/database/health_check.py`

The application uses SQLAlchemy with the Psycopg 3 PostgreSQL driver.

Connection pooling is configured with:

- Pool size: 5
- Maximum overflow: 10
- Pool timeout: 30 seconds
- Connection recycling: 1800 seconds
- Pre-ping enabled

Database sessions are closed after use.

## 9. Run Database Tests

Run:

```powershell
python -m pytest tests/database/test_connection.py -v
```

The integration tests verify:

1. PostgreSQL connectivity.
2. Correct application database identity.

## 10. Run the Full Test Suite

```powershell
python -m pytest -v
```

## 11. Dependency Validation

```powershell
python -m pip check
```

## 12. Stop PostgreSQL

```powershell
docker compose stop postgres
```

Restart it with:

```powershell
docker compose start postgres
```

The named Docker volume preserves database data across normal container restarts.

**Warning:** Do not run `docker compose down -v` unless you intentionally want to delete the database volume.

## 13. Security Practices

- Use a dedicated, restricted application database account.
- Do not use the PostgreSQL superuser from the application.
- Keep credentials in local environment variables.
- Bind PostgreSQL to localhost for local development.
- Use SCRAM-SHA-256 password authentication for host connections.
- Keep `.env` excluded from Git.
- Restrict audit schema permissions.

## 14. Current Verification Status

The following checks have passed:

- PostgreSQL 18 container is running and healthy.
- Docker Compose configuration validation.
- Python-to-PostgreSQL connectivity test.
- Database identity test.
- Full project test suite: 15 passed.
- Python dependency validation: no broken requirements.

## 15. Next Development Milestone

The next milestone is to implement and validate the database schema models and migration workflow using SQLAlchemy and Alembic.
