#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
project_dir=$(CDPATH= cd -- "$script_dir/.." && pwd)
questionnaire_dir="$project_dir/nextgoal-questionnaires"
platform_env="$project_dir/.env"
questionnaire_env="$questionnaire_dir/.env"
docker_config_dir=${NEXTGOAL_DOCKER_CONFIG_DIR:-/tmp/nextgoal-docker-config}
compose=${NEXTGOAL_COMPOSE_BIN:-/usr/lib/docker/cli-plugins/docker-compose}

command -v od >/dev/null
command -v tr >/dev/null
command -v awk >/dev/null
test -x "$compose"
test -f "$platform_env"
mkdir -p "$docker_config_dir"

if [ ! -f "$questionnaire_env" ]; then
    cp "$questionnaire_dir/.env.example" "$questionnaire_env"
fi
chmod 600 "$platform_env" "$questionnaire_env"

set_key() {
    file=$1
    key=$2
    value=$3
    temporary=$(mktemp "${file}.tmp.XXXXXX")
    awk -v key="$key" -v value="$value" '
        BEGIN { replaced = 0 }
        index($0, key "=") == 1 {
            print key "=" value
            replaced = 1
            next
        }
        { print }
        END { if (!replaced) print key "=" value }
    ' "$file" >"$temporary"
    chmod 600 "$temporary"
    mv "$temporary" "$file"
}

random_hex() {
    bytes=$1
    od -An -N "$bytes" -tx1 /dev/urandom | tr -d ' \n'
}

postgres_password=$(random_hex 32)
migration_password=$(random_hex 32)
app_password=$(random_hex 32)
identity_password=$(random_hex 32)
staff_api_key=$(random_hex 48)
bff_read_api_key=$(random_hex 48)
provisioning_api_key=$(random_hex 48)

# Rotate the existing PostgreSQL roles first over the local container socket.
# Values travel on stdin and are never printed or placed in process arguments.
sql=$(printf "%s\n" \
    "ALTER ROLE migration_owner PASSWORD '$migration_password';" \
    "ALTER ROLE app_role PASSWORD '$app_password';" \
    "ALTER ROLE identity_service_role PASSWORD '$identity_password';" \
    "ALTER ROLE postgres PASSWORD '$postgres_password';")
printf '%s\n' "$sql" | DOCKER_CONFIG="$docker_config_dir" "$compose" \
    -f "$questionnaire_dir/docker-compose.yml" \
    exec -T postgres psql -v ON_ERROR_STOP=1 -U postgres \
    -d nextgoal_questionnaires >/dev/null

set_key "$questionnaire_env" POSTGRES_PASSWORD "$postgres_password"
set_key "$questionnaire_env" MIGRATION_DB_PASSWORD "$migration_password"
set_key "$questionnaire_env" APP_DB_PASSWORD "$app_password"
set_key "$questionnaire_env" IDENTITY_DB_PASSWORD "$identity_password"
set_key "$questionnaire_env" MIGRATION_DATABASE_URL \
    "postgresql+psycopg://migration_owner:${migration_password}@postgres:5432/nextgoal_questionnaires"
set_key "$questionnaire_env" DATABASE_URL \
    "postgresql+asyncpg://app_role:${app_password}@postgres:5432/nextgoal_questionnaires"
set_key "$questionnaire_env" RESTRICTED_DATABASE_URL \
    "postgresql+asyncpg://identity_service_role:${identity_password}@postgres:5432/nextgoal_questionnaires"
set_key "$questionnaire_env" STAFF_API_KEY "$staff_api_key"
set_key "$questionnaire_env" BFF_READ_API_KEY "$bff_read_api_key"
set_key "$questionnaire_env" PROVISIONING_API_KEY "$provisioning_api_key"

set_key "$platform_env" QUESTIONNAIRE_SERVICE_URL \
    "http://host.docker.internal:8080"
set_key "$platform_env" QUESTIONNAIRE_BFF_READ_API_KEY "$bff_read_api_key"
set_key "$platform_env" QUESTIONNAIRE_PROVISIONING_API_KEY \
    "$provisioning_api_key"
set_key "$platform_env" QUESTIONNAIRE_SERVICE_TIMEOUT_SEC "5"

unset sql postgres_password migration_password app_password identity_password
unset staff_api_key bff_read_api_key provisioning_api_key
echo "NextGoal service and database secrets rotated; values were not displayed."
