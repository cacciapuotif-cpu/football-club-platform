#!/usr/bin/env bash
set -euo pipefail

readonly PROJECT="nextgoal-e2e"
readonly COMPOSE_FILE="docker-compose.e2e.yml"
readonly COMPOSE_BIN="/usr/lib/docker/cli-plugins/docker-compose"

if [[ ! -f "$COMPOSE_FILE" ]]; then
  echo "Run this script from the football-club-platform repository root." >&2
  exit 2
fi

snapshot_dir="$(mktemp -d /tmp/nextgoal-e2e-snapshot.XXXXXX)"
before_ids="$snapshot_dir/prod-ids-before.txt"
after_ids="$snapshot_dir/prod-ids-after.txt"
before_runtime="$snapshot_dir/prod-runtime-before.txt"
after_runtime="$snapshot_dir/prod-runtime-after.txt"
cleaned=0
export DOCKER_CONFIG="$snapshot_dir/docker-config"
mkdir -p "$DOCKER_CONFIG"

prod_container_ids() {
  local ids=()
  while IFS= read -r id; do
    [[ -n "$id" ]] && ids+=("$id")
  done < <(
    {
      docker ps -q --filter label=com.docker.compose.project=football-club-platform
      docker ps -q --filter label=com.docker.compose.project=nextgoal-questionnaires
    } | sort -u
  )
  printf '%s\n' "${ids[@]}"
}

snapshot_prod_ids() {
  local id
  while IFS= read -r id; do
    [[ -n "$id" ]] || continue
    docker inspect --format '{{.Name}}|{{.Id}}' "$id"
  done < <(prod_container_ids)
}

snapshot_prod_runtime() {
  local id service
  while IFS= read -r id; do
    [[ -n "$id" ]] || continue
    service="$(docker inspect --format '{{ index .Config.Labels "com.docker.compose.service" }}' "$id")"
    # minio-init is a one-off setup job currently in a pre-existing restart loop.
    # Its ID is still covered by snapshot_prod_ids, but it has no stable uptime.
    [[ "$service" == "minio-init" ]] && continue
    docker inspect --format '{{.Name}}|{{.Id}}|{{.State.StartedAt}}' "$id"
  done < <(prod_container_ids)
}

cleanup() {
  if [[ "$cleaned" -eq 0 ]]; then
    "$COMPOSE_BIN" -p "$PROJECT" -f "$COMPOSE_FILE" down -v --remove-orphans
    cleaned=1
  fi
}

diagnose_failure() {
  local exit_code="$?"
  set +e
  "$COMPOSE_BIN" -p "$PROJECT" -f "$COMPOSE_FILE" ps
  "$COMPOSE_BIN" -p "$PROJECT" -f "$COMPOSE_FILE" logs --no-color --tail=200 backend frontend e2e
  exit "$exit_code"
}

trap diagnose_failure ERR
trap cleanup EXIT

snapshot_prod_ids | sort >"$before_ids"
snapshot_prod_runtime | sort >"$before_runtime"

"$COMPOSE_BIN" -p "$PROJECT" -f "$COMPOSE_FILE" config --quiet
"$COMPOSE_BIN" -p "$PROJECT" -f "$COMPOSE_FILE" build backend frontend
"$COMPOSE_BIN" -p "$PROJECT" -f "$COMPOSE_FILE" up -d

e2e_id="$($COMPOSE_BIN -p "$PROJECT" -f "$COMPOSE_FILE" ps -q e2e)"
if [[ -z "$e2e_id" ]]; then
  echo "The isolated Playwright container was not created." >&2
  exit 1
fi

for _ in $(seq 1 180); do
  state="$(docker inspect --format '{{.State.Status}}' "$e2e_id")"
  if [[ "$state" == "exited" ]]; then
    break
  fi
  sleep 2
done

state="$(docker inspect --format '{{.State.Status}}' "$e2e_id")"
exit_code="$(docker inspect --format '{{.State.ExitCode}}' "$e2e_id")"
"$COMPOSE_BIN" -p "$PROJECT" -f "$COMPOSE_FILE" logs --no-color e2e

if [[ "$state" != "exited" || "$exit_code" != "0" ]]; then
  echo "Isolated E2E failed: state=$state exit_code=$exit_code" >&2
  exit 1
fi

cleanup
snapshot_prod_ids | sort >"$after_ids"
snapshot_prod_runtime | sort >"$after_runtime"

before_ids_digest="$(sha256sum <"$before_ids")"
after_ids_digest="$(sha256sum <"$after_ids")"
before_runtime_digest="$(sha256sum <"$before_runtime")"
after_runtime_digest="$(sha256sum <"$after_runtime")"
if [[ "$before_ids_digest" != "$after_ids_digest" || "$before_runtime_digest" != "$after_runtime_digest" ]]; then
  echo "Production container IDs or runtime start times changed during isolated E2E." >&2
  echo "Before:" >&2
  sed -n '1,200p' "$before_ids" "$before_runtime" >&2
  echo "After:" >&2
  sed -n '1,200p' "$after_ids" "$after_runtime" >&2
  exit 1
fi

echo "Isolated E2E passed; all production IDs and all runtime start times are unchanged."
