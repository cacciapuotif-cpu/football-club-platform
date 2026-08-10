#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
project_dir=$(CDPATH= cd -- "$script_dir/.." && pwd)
platform_env="$project_dir/.env"
questionnaire_env="$project_dir/nextgoal-questionnaires/.env"

git -C "$project_dir" check-ignore -q .env
git -C "$project_dir" check-ignore -q nextgoal-questionnaires/.env
test -f "$platform_env"
test -f "$questionnaire_env"
test "$(stat -c '%a' "$platform_env")" = "600"
test "$(stat -c '%a' "$questionnaire_env")" = "600"

for required in \
    QUESTIONNAIRE_BFF_READ_API_KEY \
    QUESTIONNAIRE_PROVISIONING_API_KEY
do
    awk -F= -v key="$required" '
        $1 == key && length($2) >= 64 { found = 1 }
        END { exit(found ? 0 : 1) }
    ' "$platform_env"
done

for required in \
    POSTGRES_PASSWORD MIGRATION_DB_PASSWORD APP_DB_PASSWORD \
    IDENTITY_DB_PASSWORD STAFF_API_KEY BFF_READ_API_KEY PROVISIONING_API_KEY
do
    awk -F= -v key="$required" '
        $1 == key && length($2) >= 32 { found = 1 }
        END { exit(found ? 0 : 1) }
    ' "$questionnaire_env"
done

if grep -R -qE \
    --exclude='.env' \
    --exclude-dir='.git' \
    --exclude-dir='.pytest_cache' \
    --exclude-dir='.ruff_cache' \
    --exclude-dir='htmlcov' \
    --exclude-dir='__pycache__' \
    --exclude-dir='node_modules' \
    '(BFF_READ_API_KEY|PROVISIONING_API_KEY|QUESTIONNAIRE_BFF_READ_API_KEY|QUESTIONNAIRE_PROVISIONING_API_KEY)=[0-9a-fA-F]{64,}' \
    "$project_dir"
then
    echo "A generated inter-service secret appears in a tracked file." >&2
    exit 1
fi

if grep -R -q \
    --exclude='.env' \
    --exclude='check_nextgoal_secret_store.sh' \
    --exclude-dir='.git' \
    --exclude-dir='.pytest_cache' \
    --exclude-dir='.ruff_cache' \
    --exclude-dir='htmlcov' \
    --exclude-dir='__pycache__' \
    --exclude-dir='node_modules' \
    'QUESTIONNAIRE_STAFF_API_KEY' \
    "$project_dir"
then
    echo "The retired shared staff token is still referenced by tracked code." >&2
    exit 1
fi

echo "NextGoal secret-store checks passed."
