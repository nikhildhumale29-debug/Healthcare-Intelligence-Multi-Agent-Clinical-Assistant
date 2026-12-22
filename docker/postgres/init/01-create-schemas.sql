
-- Healthcare Intelligence
-- PostgreSQL schema initialization

-- Create application role if it does not already exist.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'healthcare_app'
    ) THEN
        CREATE ROLE healthcare_app
            WITH LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION;
    END IF;
END
$$;

-- Create application schemas.
CREATE SCHEMA IF NOT EXISTS clinical
    AUTHORIZATION healthcare_app;

CREATE SCHEMA IF NOT EXISTS analytics
    AUTHORIZATION healthcare_app;

-- Create administrator-owned audit schema.
CREATE SCHEMA IF NOT EXISTS audit
    AUTHORIZATION postgres;

-- Grant application access to schemas.
GRANT USAGE ON SCHEMA clinical TO healthcare_app;
GRANT CREATE ON SCHEMA clinical TO healthcare_app;

GRANT USAGE ON SCHEMA analytics TO healthcare_app;
GRANT CREATE ON SCHEMA analytics TO healthcare_app;

GRANT USAGE ON SCHEMA audit TO healthcare_app;

-- Allow the application to insert audit records into
-- tables created by the postgres administrator.
ALTER DEFAULT PRIVILEGES
    FOR ROLE postgres
    IN SCHEMA audit
    GRANT INSERT ON TABLES TO healthcare_app;
