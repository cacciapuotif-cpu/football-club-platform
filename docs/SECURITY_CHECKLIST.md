# 🔐 Production Security Checklist

**Football Club Platform - Security Hardening**

## 📋 Pre-Production Security Audit

### 1. Authentication & Authorization

- [ ] **Disable SKIP_AUTH in production**
  ```bash
  # .env
  SKIP_AUTH=false
  ```

- [ ] **Strong JWT secret** (min 64 characters, random)
  ```bash
  # Generate strong secret
  openssl rand -base64 64
  # Add to .env
  JWT_SECRET=<generated-secret>
  ```

- [ ] **Password policy enforced**
  - Minimum 12 characters
  - Uppercase + lowercase + numbers + symbols
  - Password hashing with bcrypt (already implemented)

- [ ] **Session timeout configured**
  ```python
  # backend/app/config.py
  JWT_EXPIRATION_MINUTES = 30  # Adjust as needed
  ```

- [ ] **Role-based access control (RBAC)**
  - Admin vs Coach vs Player roles
  - Endpoints protected by required roles

### 2. Database Security

- [ ] **Change default passwords**
  ```bash
  # .env
  POSTGRES_PASSWORD=<strong-random-password>
  POSTGRES_REPLICATION_PASSWORD=<strong-random-password>
  ```

- [ ] **Database connections encrypted** (SSL/TLS)
  ```python
  DATABASE_URL=postgresql+asyncpg://...?ssl=require
  ```

- [ ] **Limited database user privileges**
  ```sql
  -- Don't use superuser for application
  GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES TO app;
  ```

- [ ] **SQL injection prevention** (already using SQLAlchemy ORM)

- [ ] **Prepared statements** (already implemented)

- [ ] **Row-level security (RLS)** enabled for multi-tenancy
  ```sql
  ALTER TABLE players ENABLE ROW LEVEL SECURITY;
  CREATE POLICY player_isolation ON players
    USING (organization_id = current_setting('app.current_org_id')::uuid);
  ```

### 3. Network Security

- [ ] **Firewall configured**
  ```bash
  # Only expose necessary ports
  - 80 (HTTP)
  - 443 (HTTPS)
  # Block direct access to:
  - 5432 (PostgreSQL)
  - 6379 (Redis)
  - 3003 (Grafana - use VPN)
  ```

- [ ] **HTTPS enabled** with valid SSL certificate
  ```bash
  # Use Let's Encrypt
  certbot certonly --webroot -w /var/www/html -d yourdomain.com
  ```

- [ ] **CORS properly configured**
  ```python
  # backend/app/main.py
  allow_origins=["https://yourdomain.com"]  # Not "*"
  allow_credentials=True
  ```

- [ ] **Rate limiting enabled**
  ```python
  # Already configured with slowapi
  RATE_LIMIT=100/minute
  ```

- [ ] **DDoS protection** (Cloudflare, AWS Shield, etc.)

### 4. Secrets Management

- [ ] **No secrets in code** (use environment variables)
  ```bash
  # Check for leaked secrets
  pre-commit run detect-secrets --all-files
  ```

- [ ] **Environment variables**
  - Never commit `.env` file
  - Use `.env.example` as template

- [ ] **Secrets rotation policy**
  - JWT secret: Every 90 days
  - Database passwords: Every 90 days
  - API keys: Every 90 days

- [ ] **Encryption at rest**
  ```bash
  # PostgreSQL data encryption
  # Docker volume encryption (LUKS)
  ```

### 5. API Security

- [ ] **Input validation** (Pydantic models - already implemented)

- [ ] **Output sanitization** (prevent XSS)

- [ ] **Request size limits**
  ```python
  # nginx.conf
  client_max_body_size 10M;
  ```

- [ ] **Timeout configuration**
  ```python
  # backend/app/main.py
  timeout_keep_alive=5
  ```

- [ ] **Error messages don't leak information**
  ```python
  # Don't show stack traces in production
  DEBUG=false
  ```

- [ ] **API versioning** (already implemented: `/api/v1/`)

### 6. Docker & Container Security

- [ ] **Non-root user in containers**
  ```dockerfile
  USER appuser
  ```

- [ ] **Minimal base images** (alpine)
  ✅ Already using `postgres:16-alpine`

- [ ] **No secrets in Dockerfile** (use build args or secrets)

- [ ] **Image scanning**
  ```bash
  # Run Trivy scan
  trivy image football-club-platform-backend:latest
  ```

- [ ] **Signed images** (Docker Content Trust)

- [ ] **Read-only filesystem where possible**
  ```yaml
  services:
    backend:
      read_only: true
      tmpfs:
        - /tmp
  ```

### 7. Dependency Security

- [ ] **No known vulnerabilities** in dependencies
  ```bash
  # Scan Python dependencies
  pip install safety
  safety check

  # Scan npm dependencies
  cd frontend && npm audit
  ```

- [ ] **Dependency pinning** (exact versions)
  ✅ Already implemented in `requirements.txt`

- [ ] **Regular updates** (automated with Dependabot)
  ```yaml
  # .github/dependabot.yml
  version: 2
  updates:
    - package-ecosystem: "pip"
      directory: "/backend"
      schedule:
        interval: "weekly"
  ```

### 8. Logging & Monitoring

- [ ] **Audit logging** enabled
  ```python
  # Log all authentication attempts
  # Log all data modifications
  # Log all failed requests
  ```

- [ ] **Log sanitization** (no passwords/tokens in logs)

- [ ] **Centralized logging** (ELK stack, Grafana Loki)

- [ ] **Alerting configured** (Grafana alerts)
  ✅ Already configured

- [ ] **Security monitoring**
  - Failed login attempts
  - Unusual API patterns
  - Database access anomalies

### 9. Backup & Recovery

- [ ] **Automated backups** enabled
  ✅ Already configured (daily at 3 AM)

- [ ] **Backup encryption**
  ```bash
  # Encrypt backups before S3 upload
  gpg --symmetric --cipher-algo AES256 backup.sql.gz
  ```

- [ ] **Backup tested regularly**
  - Monthly restore tests
  - Documented recovery procedures

- [ ] **Off-site backup storage** (S3, Azure Blob)

- [ ] **Retention policy** configured (30 days)
  ✅ Already configured

### 10. Compliance & Privacy

- [ ] **GDPR compliance**
  - Data retention policies
  - Right to deletion implemented
  - Data export functionality
  - Privacy policy updated

- [ ] **Data minimization**
  - Only collect necessary data
  - Anonymize where possible

- [ ] **Consent management**
  ✅ Already implemented in Player model

- [ ] **Terms of Service** and **Privacy Policy**

### 11. Frontend Security

- [ ] **Content Security Policy (CSP)**
  ```html
  <meta http-equiv="Content-Security-Policy"
        content="default-src 'self'; script-src 'self'">
  ```

- [ ] **XSS protection**
  - React escapes by default ✅
  - Sanitize user input

- [ ] **CSRF protection**
  ```python
  # Use SameSite cookies
  COOKIE_SAMESITE=strict
  ```

- [ ] **Subresource Integrity (SRI)** for CDN resources

### 12. Incident Response

- [ ] **Incident response plan** documented
  - Who to contact
  - Escalation procedures
  - Communication templates

- [ ] **Security contact** published
  ```
  # SECURITY.md
  Email: security@football-platform.com
  PGP Key: [public key]
  ```

- [ ] **Vulnerability disclosure policy**

- [ ] **Regular security drills**
  - Quarterly tabletop exercises
  - Annual penetration testing

## 🔍 Security Testing

### Automated Scans

```bash
# Run all security checks
./scripts/security_audit.sh
```

### Manual Testing

- [ ] **Penetration testing** (annual)
- [ ] **Code review** (for security issues)
- [ ] **SQL injection testing**
- [ ] **XSS testing**
- [ ] **Authentication bypass attempts**

## 📊 Security Metrics

Track these metrics monthly:

- Failed login attempts
- API errors (401, 403, 500)
- Dependency vulnerabilities
- Time to patch critical vulns
- Backup success rate

## 🆘 Security Incident Procedures

### If breach detected:

1. **Isolate affected systems**
2. **Notify security team**
3. **Preserve evidence**
4. **Identify scope**
5. **Contain breach**
6. **Remediate**
7. **Post-mortem**
8. **Notify affected users** (if required by law)

## 📚 Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [CIS Docker Benchmark](https://www.cisecurity.org/benchmark/docker)
- [PostgreSQL Security Checklist](https://www.postgresql.org/docs/current/security-checklist.html)

---

**Last Updated**: 2025-11-20
**Review Frequency**: Monthly
**Next Review**: 2025-12-20
