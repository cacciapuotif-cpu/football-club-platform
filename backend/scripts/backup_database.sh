#!/bin/bash
#
# PostgreSQL Backup Script
# Creates daily backups with retention policy
#

set -e

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups}"
DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-football_club_platform}"
DB_USER="${DB_USER:-postgres}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"

# Create backup directory if it doesn't exist
mkdir -p "$BACKUP_DIR"

# Generate timestamp
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/backup_${DB_NAME}_${TIMESTAMP}.sql.gz"

echo "=================================================="
echo "🗄️  PostgreSQL Backup Script"
echo "=================================================="
echo "Database: $DB_NAME"
echo "Host: $DB_HOST:$DB_PORT"
echo "Backup file: $BACKUP_FILE"
echo "Retention: $RETENTION_DAYS days"
echo "=================================================="

# Create backup
echo "📦 Creating backup..."
pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" \
    --format=plain \
    --no-owner \
    --no-acl \
    --compress=0 \
    | gzip > "$BACKUP_FILE"

# Check if backup was successful
if [ $? -eq 0 ]; then
    BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo "✅ Backup created successfully: $BACKUP_FILE ($BACKUP_SIZE)"

    # Create latest symlink
    ln -sf "$BACKUP_FILE" "$BACKUP_DIR/latest.sql.gz"
    echo "🔗 Latest backup symlink updated"
else
    echo "❌ Backup failed!"
    exit 1
fi

# Clean old backups (retention policy)
echo "🧹 Cleaning old backups (older than $RETENTION_DAYS days)..."
find "$BACKUP_DIR" -name "backup_*.sql.gz" -type f -mtime +$RETENTION_DAYS -delete
REMAINING_BACKUPS=$(find "$BACKUP_DIR" -name "backup_*.sql.gz" -type f | wc -l)
echo "📊 Remaining backups: $REMAINING_BACKUPS"

# Generate backup metadata
cat > "$BACKUP_DIR/backup_${DB_NAME}_${TIMESTAMP}.json" <<EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "database": "$DB_NAME",
  "host": "$DB_HOST",
  "size_bytes": $(stat -f%z "$BACKUP_FILE" 2>/dev/null || stat -c%s "$BACKUP_FILE"),
  "retention_days": $RETENTION_DAYS,
  "backup_file": "$BACKUP_FILE"
}
EOF

echo "=================================================="
echo "✅ Backup completed successfully"
echo "=================================================="

# Optional: Upload to S3/MinIO
if [ ! -z "$S3_BUCKET" ]; then
    echo "☁️  Uploading to S3: $S3_BUCKET"
    aws s3 cp "$BACKUP_FILE" "s3://$S3_BUCKET/backups/" --endpoint-url "$S3_ENDPOINT"
    if [ $? -eq 0 ]; then
        echo "✅ Uploaded to S3 successfully"
    else
        echo "⚠️  S3 upload failed (continuing anyway)"
    fi
fi

exit 0
