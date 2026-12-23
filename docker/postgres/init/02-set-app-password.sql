-- Give the application role the password from DB_PASSWORD in .env.
-- Runs after 01-create-schemas.sql, only on an empty database volume.
\getenv app_password DB_PASSWORD
ALTER ROLE healthcare_app WITH PASSWORD :'app_password';
