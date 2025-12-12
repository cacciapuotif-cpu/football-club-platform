FROM postgres:16-alpine

# Install aws-cli for S3 uploads (optional)
RUN apk add --no-cache \
    bash \
    aws-cli \
    curl

# Copy backup scripts
COPY backend/scripts/backup_database.sh /usr/local/bin/backup_database.sh
COPY backend/scripts/restore_database.sh /usr/local/bin/restore_database.sh

# Make scripts executable
RUN chmod +x /usr/local/bin/backup_database.sh /usr/local/bin/restore_database.sh

# Create backup directory
RUN mkdir -p /backups

# Setup cron for daily backups at 3 AM
RUN echo "0 3 * * * /usr/local/bin/backup_database.sh >> /var/log/backup.log 2>&1" > /etc/crontabs/root

# Health check
HEALTHCHECK --interval=1h --timeout=30s --start-period=5s --retries=3 \
    CMD test -f /backups/latest.sql.gz || exit 1

CMD ["crond", "-f", "-l", "2"]
