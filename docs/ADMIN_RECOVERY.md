# Crema admin recovery

Account: `admin@crema1908.it`, tenant slug `crema-1908`, role `ADMIN`.

## Reset without plaintext storage

Run on the Docker host in an interactive terminal:

```sh
docker exec -it football_club_platform_backend python scripts/reset_crema_admin.py --secret-file /run/nextgoal-admin/crema-admin.json
```

Enter a temporary password twice with hidden input: at least 16 characters,
uppercase, lowercase, number and symbol, maximum 72 UTF-8 bytes (bcrypt).
No password arguments, environment variables, shell history, logs or plaintext
files are used. The script uses the application's `get_password_hash` (bcrypt).
After reset it checks the real login endpoint and confirms HTTP 200/token
presence without displaying the token or password.
The existing dev seed is retired; old `NEXTGOAL_DEV_ADMIN_PASSWORD` settings no
longer control this account.

Login at `/login` with the temporary password. The UI requires a different
strong password before opening the application. The API returns 200 and tokens
from `POST /api/v1/auth/login`, with `must_change_password: true`; protected
operations return 403 `PASSWORD_CHANGE_REQUIRED` until
`POST /api/v1/auth/change-password` succeeds. That request uses a Bearer access
token and JSON `current_password` / `new_password`. Password resets and changes
increment `auth_version`, invalidating old access and refresh tokens, including
mobile refresh. Tokens and plaintext credentials must never be pasted into
status notes or diagnostics.

## Persistence and restore

The host file `/DATA/progetti/secrets/nextgoal-admin/crema-admin.json` stores **only a
bcrypt hash**, mode 0600, under a mode-0700 directory. It is outside the Git
repository, Docker image and PostgreSQL volume. Compose mounts its directory at
`/run/nextgoal-admin`. Back up this directory securely and separately from the
database, and provision it before deploying onto a new host. Losing both the DB
and secret store requires an operator reset; this is not a replacement for a
database backup.

Both base and production Compose run `alembic upgrade head` before the API.
Migration `2026_10_07_admin_recovery` adds rotation and session-version fields.
The API startup runs the bootstrap when `NEXTGOAL_ADMIN_BOOTSTRAP_FILE` is set.
Under a PostgreSQL transaction advisory lock it:

- requires the existing canonical Crema tenant;
- preserves existing accounts, passwords, IDs and rotation flags;
- recreates a missing admin using the external hash and requires rotation;
- rejects a different tenant, disabled/non-admin account or missing secret;
- logs an explicit warning when an account had to be recreated.

It does not fabricate a new tenant or sports data when restoring an empty DB:
missing Crema data stops startup and requires investigation/restore. Restore
the tenant and business data, then start the backend. A restore performed while
the API is running requires a backend restart to rerun migration/bootstrap.
Repeated deploys do not restore the temporary password over the password chosen
by the user. A restored *existing* account is preserved; use the explicit reset
command if that restored password is unknown. The recovery hash is intentionally
separate from the user's final password.

## Audit, 2026-10-07

The account was **present**, active and ADMIN, created 2026-07-11. No recreation
was needed. Observed: 4 users, 4 organizations, 15 teams, 236 players (204 Crema,
32 Aurora), 236 athletes, zero player/team orphans, 961 sessions, 21,242
wellness_data and 162,000 wellness_readings. Player/athlete totals match the
documented baseline. These checks do not prove every historical record intact,
but contradict an empty users table or wholly empty platform database. The
cause of the reported access failure cannot be identified from existence alone.
The old seed was manual and reset credentials on every run; it was not called
by startup. This was a recovery/persistence gap, not evidence of a restore.
