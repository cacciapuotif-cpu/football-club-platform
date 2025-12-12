#!/bin/bash
#
# PostgreSQL Restore Script
# Restores database from backup file
#

set -e

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups}"
DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-football_club_platform}"
DB_USER="${DB_USER:-postgres}"

echo "=================================================="
echo "🔄 PostgreSQL Restore Script"
echo "=================================================="

# Check if backup file is provided
if [ -z "$1" ]; then
    echo "Usage: $0 <backup_file.sql.gz>"
    echo ""
    echo "Available backups:"
    ls -lh "$BACKUP_DIR"/backup_*.sql.gz 2>/dev/null || echo "No backups found in $BACKUP_DIR"
    echo ""
    echo "Or use 'latest' to restore from latest backup:"
    echo "  $0 latest"
    exit 1
fi

# Determine backup file
if [ "$1" == "latest" ]; then
    BACKUP_FILE="$BACKUP_DIR/latest.sql.gz"
    if [ ! -f "$BACKUP_FILE" ]; then
        echo "❌ No latest backup found!"
        exit 1
    fi
else
    BACKUP_FILE="$1"
fi

# Verify backup file exists
if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ Backup file not found: $BACKUP_FILE"
    exit 1
fi

BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
echo "Backup file: $BACKUP_FILE ($BACKUP_SIZE)"
echo "Database: $DB_NAME"
echo "Host: $DB_HOST:$DB_PORT"
echo "=================================================="

# Confirmation prompt
read -p "⚠️  This will DROP and recreate the database. Are you sure? (yes/no): " CONFIRM
if [ "$CONFIRM" != "yes" ]; then
    echo "❌ Restore cancelled"
    exit 1
fi

echo "🔄 Starting restore..."

# Drop existing connections
echo "📤 Terminating existing connections..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres <<EOF
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = '$DB_NAME' AND pid <> pg_backend_pid();
EOF

# Drop and recreate database
echo "🗑️  Dropping database..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -c "DROP DATABASE IF EXISTS $DB_NAME;"

echo "🆕 Creating database..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -c "CREATE DATABASE $DB_NAME;"

# Restore backup
echo "📥 Restoring backup..."
gunzip -c "$BACKUP_FILE" | psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME"

if [ $? -eq 0 ]; then
    echo "=================================================="
    echo "✅ Database restored successfully from:"
    echo "   $BACKUP_FILE"
    echo "=================================================="

    # Show database stats
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "\dt+"
else
    echo "❌ Restore failed!"
    exit 1
fi

exit 0
