# Grafana Notifications Setup Guide

## 📋 Overview

This guide explains how to configure notifications for Grafana alerts.

## 🔔 Available Notification Channels

### 1. Slack

**Setup**:
1. Create a Slack app: https://api.slack.com/apps
2. Enable Incoming Webhooks
3. Add webhook to workspace
4. Copy webhook URL
5. Add to `.env`:
   ```bash
   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
   ```

**Test**:
```bash
curl -X POST -H 'Content-type: application/json' \
  --data '{"text":"Test alert from Football Club Platform"}' \
  $SLACK_WEBHOOK_URL
```

### 2. Email (SMTP)

**Setup**:
1. Configure SMTP settings in Grafana
2. Go to **Configuration** → **Alerting** → **Contact points**
3. Add email addresses to `.env`:
   ```bash
   ALERT_EMAIL_ADDRESSES=alerts@yourcompany.com,devops@yourcompany.com
   ```

**Grafana SMTP Configuration**:

Add to `docker-compose.prod.yml`:
```yaml
grafana:
  environment:
    # Email settings
    GF_SMTP_ENABLED: "true"
    GF_SMTP_HOST: smtp.gmail.com:587
    GF_SMTP_USER: ${SMTP_USER}
    GF_SMTP_PASSWORD: ${SMTP_PASSWORD}
    GF_SMTP_FROM_ADDRESS: alerts@football-platform.com
    GF_SMTP_FROM_NAME: Football Club Platform
```

Add to `.env`:
```bash
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

**Gmail App Password**:
1. Go to Google Account → Security
2. Enable 2-Step Verification
3. Generate App Password
4. Use app password in `.env`

### 3. Discord

**Setup**:
1. Go to Server Settings → Integrations → Webhooks
2. Create webhook
3. Copy webhook URL
4. Add to `.env`:
   ```bash
   DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/WEBHOOK/URL
   ```

### 4. PagerDuty

**Setup**:
1. Create PagerDuty account: https://www.pagerduty.com/
2. Add a service
3. Get integration key
4. Add to `.env`:
   ```bash
   PAGERDUTY_INTEGRATION_KEY=your-integration-key
   ```

## 🚀 Quick Setup

### Step 1: Configure Environment Variables

Create/update `.env` file:

```bash
# Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/XXX/YYY/ZZZ

# Email
ALERT_EMAIL_ADDRESSES=alerts@company.com,devops@company.com
SMTP_USER=noreply@company.com
SMTP_PASSWORD=app-password-here

# Discord (optional)
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/XXX/YYY

# PagerDuty (optional)
PAGERDUTY_INTEGRATION_KEY=your-key

# Custom webhook (optional)
CUSTOM_WEBHOOK_URL=https://your-webhook.com/alerts
```

### Step 2: Update Grafana Configuration

Edit `docker-compose.prod.yml`:

```yaml
grafana:
  environment:
    # ... existing config ...

    # Enable alerting
    GF_ALERTING_ENABLED: "true"
    GF_UNIFIED_ALERTING_ENABLED: "true"

    # SMTP configuration
    GF_SMTP_ENABLED: "true"
    GF_SMTP_HOST: ${SMTP_HOST:-smtp.gmail.com:587}
    GF_SMTP_USER: ${SMTP_USER}
    GF_SMTP_PASSWORD: ${SMTP_PASSWORD}
    GF_SMTP_FROM_ADDRESS: ${SMTP_FROM:-alerts@football-platform.com}
    GF_SMTP_FROM_NAME: "Football Club Platform Alerts"

  volumes:
    # ... existing volumes ...
    - ./infra/grafana-alerts:/etc/grafana/provisioning/alerting
```

### Step 3: Restart Grafana

```bash
docker-compose restart grafana
```

### Step 4: Verify Contact Points

1. Open Grafana: http://localhost:3003
2. Go to **Alerting** → **Contact points**
3. You should see:
   - Slack - Platform Alerts
   - Email - Critical Alerts
   - Discord - Platform Alerts (if configured)
   - PagerDuty - Production Incidents (if configured)

### Step 5: Test Notifications

#### Test via Grafana UI:
1. Go to **Alerting** → **Contact points**
2. Click **Edit** on a contact point
3. Click **Test** button
4. Check that you receive the test notification

#### Test Manually:

**Slack**:
```bash
curl -X POST -H 'Content-type: application/json' \
  --data '{"text":"🧪 Test alert"}' \
  $SLACK_WEBHOOK_URL
```

**Discord**:
```bash
curl -X POST -H 'Content-type: application/json' \
  --data '{"content":"🧪 Test alert"}' \
  $DISCORD_WEBHOOK_URL
```

## 📊 Notification Routing

Alerts are routed based on severity and component:

| Severity/Component | Slack | Email | PagerDuty | Repeat Interval |
|--------------------|-------|-------|-----------|-----------------|
| Critical | ✅ | ✅ | ✅ | 30 minutes |
| Warning | ✅ | ❌ | ❌ | 12 hours |
| Database alerts | ✅ | ❌ | ❌ | 1 hour |
| Backup alerts | ❌ | ✅ | ❌ | 24 hours |

## 🎨 Customizing Alert Messages

Edit `infra/grafana-alerts/contact-points.yaml`:

```yaml
contactPoints:
  - name: Slack - Platform Alerts
    receivers:
      - type: slack
        settings:
          url: ${SLACK_WEBHOOK_URL}
          title: "🚨 {{ .GroupLabels.alertname }}"
          text: |
            **Status**: {{ .Status }}
            **When**: {{ .StartsAt }}

            {{ range .Alerts }}
            **Details**: {{ .Annotations.description }}
            **Component**: {{ .Labels.component }}
            {{ end }}
```

## 🧪 Testing Alerts

### Trigger Test Alert:

```bash
# Cause high error rate (example)
for i in {1..100}; do
  curl http://localhost:8000/api/v1/nonexistent
done
```

### Check Alert Status:

```bash
# View active alerts
curl http://localhost:3003/api/alertmanager/grafana/api/v2/alerts | jq
```

## 📝 Alert Configuration Files

| File | Purpose |
|------|---------|
| `alert-rules.yaml` | Alert definitions |
| `contact-points.yaml` | Notification channels |
| `notification-policies.yaml` | Routing rules |

## 🔧 Troubleshooting

### Notifications Not Received

1. **Check Grafana logs**:
   ```bash
   docker-compose logs grafana | grep -i "alert\|notification"
   ```

2. **Verify environment variables**:
   ```bash
   docker-compose config | grep -i "slack\|smtp"
   ```

3. **Test webhook manually**:
   ```bash
   curl -X POST $SLACK_WEBHOOK_URL \
     -H 'Content-Type: application/json' \
     -d '{"text":"Test"}'
   ```

4. **Check contact point status**:
   - Go to Grafana → Alerting → Contact points
   - Click "Test" button

### SMTP Not Working

1. **Check SMTP credentials**:
   - Verify username/password in `.env`
   - For Gmail, use App Password (not regular password)

2. **Check SMTP logs**:
   ```bash
   docker-compose logs grafana | grep -i smtp
   ```

3. **Test SMTP manually**:
   ```bash
   # Using swaks (SMTP testing tool)
   swaks --to test@example.com \
         --from alerts@platform.com \
         --server smtp.gmail.com:587 \
         --auth LOGIN \
         --auth-user $SMTP_USER \
         --auth-password $SMTP_PASSWORD
   ```

### Duplicate Notifications

Check `notification-policies.yaml`:
- Remove `continue: true` to stop routing after first match
- Adjust `repeat_interval` to reduce frequency

## 📚 Additional Resources

- [Grafana Alerting Documentation](https://grafana.com/docs/grafana/latest/alerting/)
- [Slack Incoming Webhooks](https://api.slack.com/messaging/webhooks)
- [Discord Webhooks](https://support.discord.com/hc/en-us/articles/228383668-Intro-to-Webhooks)
- [PagerDuty Integration Guide](https://www.pagerduty.com/docs/guides/grafana-integration-guide/)

---

**Last Updated**: 2025-11-20
