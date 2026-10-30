"""Operator reset using hidden stdin; never prints or persists a plaintext password."""
import asyncio
import getpass
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database import get_session_context
from app.security import get_password_hash
from app.services.admin_bootstrap import seed_admin, validate_password


async def reset(password: str, secret_path: Path):
    validate_password(password)
    hashed = get_password_hash(password)
    # Path must be writable in the operator context (host secret store).
    secret_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(dir=secret_path.parent)
    try:
        with os.fdopen(fd, "w") as output:
            json.dump({"hashed_password": hashed}, output)
            output.flush()
            os.fsync(output.fileno())
        async with get_session_context() as session:
            action = await seed_admin(session, hashed, reset=True)
            # Secret first: if DB commit fails, rerun reset. Existing DB user is
            # never overwritten by startup, so the old login remains usable.
            os.replace(temporary, secret_path)
        print(f"Crema admin {action}; password change required; no credentials logged")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


async def reset_and_verify(password: str, secret_path: Path):
    import httpx

    await reset(password, secret_path)
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "http://127.0.0.1:8000/api/v1/auth/login",
            json={"email": "admin@crema1908.it", "password": password},
        )
        if response.status_code != 200:
            raise RuntimeError(f"Reset applied but login check failed: HTTP {response.status_code}")
        payload = response.json()
        if not payload.get("access_token") or not payload.get("must_change_password"):
            raise RuntimeError("Reset applied but token/rotation check failed")
    print("Login HTTP 200; token received (not displayed); first-login password change required")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--secret-file", required=True, type=Path)
    args = parser.parse_args()
    if not sys.stdin.isatty():
        raise SystemExit("Use an interactive terminal: docker exec -it ... (no piped password)")
    password = getpass.getpass("Temporary password (16+ characters): ")
    if password != getpass.getpass("Repeat temporary password: "):
        raise SystemExit("Passwords do not match")
    asyncio.run(reset_and_verify(password, args.secret_file))
