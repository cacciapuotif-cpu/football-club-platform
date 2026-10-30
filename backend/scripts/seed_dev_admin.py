"""Legacy dev seed retired: startup must never reset existing credentials."""
raise SystemExit(
    "Use insert-only startup bootstrap or scripts/reset_crema_admin.py with "
    "hidden terminal input. See docs/ADMIN_RECOVERY.md. "
    "NEXTGOAL_DEV_ADMIN_PASSWORD is no longer consumed."
)
