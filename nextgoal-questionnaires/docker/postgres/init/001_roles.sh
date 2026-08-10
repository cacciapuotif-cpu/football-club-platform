#!/bin/sh
set -eu

psql \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  --set=migration_password="$MIGRATION_DB_PASSWORD" \
  --set=app_password="$APP_DB_PASSWORD" \
  --set=identity_password="$IDENTITY_DB_PASSWORD" <<'EOSQL'
\set ON_ERROR_STOP on

SELECT format('CREATE ROLE migration_owner LOGIN PASSWORD %L', :'migration_password')
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'migration_owner') \gexec
SELECT format('ALTER ROLE migration_owner PASSWORD %L', :'migration_password') \gexec

SELECT format('CREATE ROLE app_role LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'app_role') \gexec
SELECT format('ALTER ROLE app_role PASSWORD %L', :'app_password') \gexec

SELECT format('CREATE ROLE identity_service_role LOGIN PASSWORD %L', :'identity_password')
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'identity_service_role') \gexec
SELECT format('ALTER ROLE identity_service_role PASSWORD %L', :'identity_password') \gexec

GRANT CONNECT ON DATABASE nextgoal_questionnaires
  TO migration_owner, app_role, identity_service_role;
GRANT CREATE ON DATABASE nextgoal_questionnaires TO migration_owner;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO migration_owner;

ALTER ROLE app_role IN DATABASE nextgoal_questionnaires SET search_path TO core, public;
ALTER ROLE identity_service_role IN DATABASE nextgoal_questionnaires SET search_path TO restricted, public;
ALTER ROLE migration_owner IN DATABASE nextgoal_questionnaires SET search_path TO public;
EOSQL
