# DD-14 Phase 5: Production Deployment & Monitoring

**Phase:** 5 of 5
**Document Version:** 1.0
**Created:** 2025-11-06
**Status:** 🟡 Planning
**Priority:** 🔴 Critical
**Estimated Effort:** 2 weeks
**Prerequisites:** Phases 1-4 (All features implemented and tested)

---

## Table of Contents

1. [Overview](#overview)
2. [Production Readiness Checklist](#production-readiness-checklist)
3. [Secret Management](#secret-management)
4. [Database Migration Strategy](#database-migration-strategy)
5. [Deployment Procedures](#deployment-procedures)
6. [Monitoring & Alerting](#monitoring--alerting)
7. [Performance Testing](#performance-testing)
8. [Security Hardening](#security-hardening)
9. [Incident Response](#incident-response)
10. [Rollback Procedures](#rollback-procedures)
11. [Documentation & Training](#documentation--training)
12. [Post-Deployment Validation](#post-deployment-validation)

---

## Overview

### Purpose

Ensure production-ready deployment of authentication security improvements and OAuth integration:
- Production environment configuration
- Zero-downtime database migrations
- Comprehensive monitoring and alerting
- Performance validation under load
- Security hardening and auditing
- Incident response procedures

### Success Criteria

- ✅ Zero-downtime deployment
- ✅ All monitoring dashboards operational
- ✅ Performance meets SLAs (latency, throughput)
- ✅ Security scan passes (no critical vulnerabilities)
- ✅ Runbooks tested and validated
- ✅ Team trained on new systems

---

## Production Readiness Checklist

### Infrastructure Readiness

- [ ] **Email Service**:
  - [ ] SendGrid/AWS SES production account configured
  - [ ] Email domain verified (SPF, DKIM, DMARC records)
  - [ ] Email sending limits increased for production
  - [ ] Email templates tested in production

- [ ] **Rate Limiting**:
  - [ ] Production Redis cluster configured
  - [ ] Redis persistence enabled (RDB + AOF)
  - [ ] Redis auth configured (REDIS_PASSWORD)
  - [ ] Rate limits tuned for production traffic

- [ ] **OAuth Providers**:
  - [ ] Google OAuth production app configured
  - [ ] Facebook OAuth production app configured
  - [ ] Twitter OAuth production app configured
  - [ ] Redirect URIs verified for production domain
  - [ ] OAuth credentials stored securely

### Database Readiness

- [ ] **Migrations**:
  - [ ] All migrations tested in staging
  - [ ] Migration rollback procedures documented
  - [ ] Database backup before migration
  - [ ] Migration execution window scheduled

- [ ] **Performance**:
  - [ ] Indexes created for OAuth lookups
  - [ ] Query performance validated
  - [ ] Connection pooling configured
  - [ ] Database monitoring enabled

### Security Readiness

- [ ] **Secrets Management**:
  - [ ] All secrets moved to environment variables
  - [ ] Secret rotation procedures documented
  - [ ] Access control to secrets configured
  - [ ] Secrets audit logging enabled

- [ ] **Security Scanning**:
  - [ ] OWASP ZAP scan passed
  - [ ] Dependency vulnerability scan passed
  - [ ] Container security scan passed
  - [ ] Penetration testing completed

### Monitoring Readiness

- [ ] **Metrics**:
  - [ ] Prometheus metrics exposed
  - [ ] Grafana dashboards created
  - [ ] Key metrics tracked (email, rate limits, OAuth)
  - [ ] SLO/SLA metrics defined

- [ ] **Alerting**:
  - [ ] Alert rules configured
  - [ ] Alert notification channels set up
  - [ ] On-call rotation defined
  - [ ] Runbooks linked to alerts

### Documentation Readiness

- [ ] **Technical Documentation**:
  - [ ] API documentation updated
  - [ ] Architecture diagrams updated
  - [ ] Database schema documented
  - [ ] Configuration guide complete

- [ ] **Operational Documentation**:
  - [ ] Deployment runbook complete
  - [ ] Incident response playbooks written
  - [ ] Troubleshooting guides created
  - [ ] Monitoring guide published

---

## Secret Management

### Production Secrets Strategy

**Recommended Approach:** AWS Secrets Manager / HashiCorp Vault / Azure Key Vault

### Required Secrets

| Secret Name | Description | Rotation Frequency |
|-------------|-------------|--------------------|
| `SECRET_KEY` | JWT signing key | 90 days |
| `DATABASE_URL` | PostgreSQL connection string | On compromise |
| `REDIS_PASSWORD` | Redis auth password | 90 days |
| `SENDGRID_API_KEY` | SendGrid API key | 180 days |
| `AWS_ACCESS_KEY_ID` | AWS SES credentials | 90 days |
| `AWS_SECRET_ACCESS_KEY` | AWS SES credentials | 90 days |
| `GOOGLE_CLIENT_SECRET` | Google OAuth secret | 180 days |
| `FACEBOOK_CLIENT_SECRET` | Facebook OAuth secret | 180 days |
| `TWITTER_CLIENT_SECRET` | Twitter OAuth secret | 180 days |

### Secret Rotation Procedure

```bash
# 1. Generate new secret
openssl rand -hex 32

# 2. Update in secrets manager
aws secretsmanager update-secret \
  --secret-id podforger/production/SECRET_KEY \
  --secret-string "new-secret-here"

# 3. Restart application (zero-downtime)
kubectl rollout restart deployment podforger-backend

# 4. Verify application health
kubectl rollout status deployment podforger-backend

# 5. Revoke old secret (after verification)
# Wait 24 hours for all sessions to expire
```

### Environment Variable Management

**Production `.env.production`** (DO NOT commit to git):

```env
# Application
SECRET_KEY=${SECRET_KEY}  # From secrets manager
ENVIRONMENT=production
DEBUG=false

# Database
DATABASE_URL=${DATABASE_URL}  # From secrets manager

# Redis
REDIS_URL=redis://redis-prod.podforger.svc.cluster.local:6379/0
REDIS_PASSWORD=${REDIS_PASSWORD}  # From secrets manager

# Email
EMAIL_PROVIDER=sendgrid
SENDGRID_API_KEY=${SENDGRID_API_KEY}  # From secrets manager
EMAIL_FROM_ADDRESS=noreply@podforger.com
FRONTEND_URL=https://podforger.com

# OAuth - Google
GOOGLE_CLIENT_ID=123456789-abc123.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=${GOOGLE_CLIENT_SECRET}  # From secrets manager
GOOGLE_REDIRECT_URI=https://podforger.com/auth/google/callback

# OAuth - Facebook
FACEBOOK_CLIENT_ID=123456789012345
FACEBOOK_CLIENT_SECRET=${FACEBOOK_CLIENT_SECRET}  # From secrets manager
FACEBOOK_REDIRECT_URI=https://podforger.com/auth/facebook/callback

# OAuth - Twitter
TWITTER_CLIENT_ID=your-twitter-client-id
TWITTER_CLIENT_SECRET=${TWITTER_CLIENT_SECRET}  # From secrets manager
TWITTER_REDIRECT_URI=https://podforger.com/auth/twitter/callback

# CORS
CORS_ORIGINS=https://podforger.com,https://www.podforger.com

# Rate Limiting
RATE_LIMITING_ENABLED=true

# Monitoring
PROMETHEUS_ENABLED=true
SENTRY_DSN=${SENTRY_DSN}  # From secrets manager
```

---

## Database Migration Strategy

### Zero-Downtime Migration Approach

**Goal:** Add OAuth fields without downtime or blocking writes.

**Strategy:** Multi-phase migration with nullable columns.

### Phase 1: Add Nullable Columns (Safe)

```sql
-- Migration 1: Add columns as nullable
ALTER TABLE users
  ADD COLUMN oauth_provider VARCHAR(50) NULL,
  ADD COLUMN oauth_id VARCHAR(255) NULL,
  ADD COLUMN oauth_metadata JSONB NULL;

-- Make hashed_password nullable
ALTER TABLE users
  ALTER COLUMN hashed_password DROP NOT NULL;

-- No locks, instant operation
```

### Phase 2: Create Indexes (Concurrent)

```sql
-- Migration 2: Create indexes concurrently (no locks)
CREATE INDEX CONCURRENTLY idx_users_oauth_provider
  ON users(oauth_provider);

CREATE UNIQUE INDEX CONCURRENTLY uq_users_oauth_provider_id
  ON users(oauth_provider, oauth_id)
  WHERE oauth_provider IS NOT NULL;
```

### Phase 3: Create user_oauth_accounts Table

```sql
-- Migration 3: Create new table
CREATE TABLE user_oauth_accounts (
    oauth_account_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    oauth_provider VARCHAR(50) NOT NULL,
    oauth_id VARCHAR(255) NOT NULL,
    oauth_metadata JSONB,
    linked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMP,
    UNIQUE(oauth_provider, oauth_id)
);

CREATE INDEX idx_user_oauth_accounts_user_id
  ON user_oauth_accounts(user_id);
```

### Migration Execution Timeline

```
Maintenance Window: 2 AM - 4 AM UTC (Saturday)

2:00 AM - Database backup
2:15 AM - Run migration 1 (add nullable columns)
2:20 AM - Deploy new backend (supports OAuth)
2:30 AM - Run migration 2 (create indexes concurrently)
2:45 AM - Run migration 3 (create user_oauth_accounts)
3:00 AM - Smoke tests
3:15 AM - Verification complete
```

### Rollback Procedure

```bash
# Rollback database (within 1 hour)
alembic downgrade -3

# Rollback application
kubectl rollout undo deployment podforger-backend

# Restore from backup (if >1 hour elapsed)
pg_restore -d podforger_db backup_2025-11-06_02-00.dump
```

---

## Deployment Procedures

### Blue-Green Deployment Strategy

**Approach:** Run new version alongside old, switch traffic atomically.

```
┌──────────────────┐
│  Load Balancer   │  ← Traffic routing
└────────┬─────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌───────┐ ┌───────┐
│ Blue  │ │ Green │
│ v1.0  │ │ v2.0  │  ← New version with OAuth
└───────┘ └───────┘

Step 1: Deploy Green (v2.0)
Step 2: Health checks pass
Step 3: Switch 10% traffic → Green
Step 4: Monitor metrics (5 minutes)
Step 5: Switch 100% traffic → Green
Step 6: Keep Blue running (30 minutes)
Step 7: Decommission Blue
```

### Deployment Checklist

#### Pre-Deployment (T-1 week)

- [ ] **Code Freeze**: Merge feature branch to `main`
- [ ] **Staging Validation**: Deploy to staging, full test suite
- [ ] **Performance Testing**: Load tests pass on staging
- [ ] **Security Scan**: Vulnerability scan passes
- [ ] **Documentation Review**: All docs updated
- [ ] **Runbook Review**: Deployment runbook reviewed by team

#### Pre-Deployment (T-1 day)

- [ ] **Backup Verification**: Test database backup restoration
- [ ] **Secrets Verification**: All production secrets accessible
- [ ] **Monitoring Verification**: Dashboards and alerts functional
- [ ] **Rollback Rehearsal**: Practice rollback procedure
- [ ] **Communication**: Notify stakeholders of maintenance window

#### Deployment Day (T-0)

- [ ] **Database Backup**: Full backup before migration
- [ ] **Database Migration**: Execute migration scripts
- [ ] **Application Deployment**: Deploy new backend version
- [ ] **Smoke Tests**: Verify critical paths work
- [ ] **Traffic Switch**: Gradually shift traffic to new version
- [ ] **Monitoring**: Watch metrics for anomalies
- [ ] **Validation**: Run post-deployment validation tests

#### Post-Deployment (T+1 day)

- [ ] **Metrics Review**: Check performance metrics (24-hour)
- [ ] **Error Rate Review**: Check error logs for spikes
- [ ] **User Feedback**: Monitor support tickets
- [ ] **Retrospective**: Document lessons learned
- [ ] **Cleanup**: Decommission old version

---

## Monitoring & Alerting

### Grafana Dashboards

#### Dashboard 1: Authentication Overview

**Panels:**
1. **Login Success Rate** (gauge): `rate(auth_login_attempts_total{status="success"}[5m]) / rate(auth_login_attempts_total[5m]) * 100`
2. **OAuth Login Breakdown** (pie chart): `oauth_login_attempts_total` by provider
3. **Rate Limit Violations** (graph): `rate(rate_limit_exceeded_total[1m])`
4. **Email Delivery Rate** (graph): `rate(email_sent_total{status="success"}[5m])`
5. **JWT Token Generation** (counter): `auth_token_generation_total`

#### Dashboard 2: OAuth Providers

**Panels:**
1. **Google OAuth Success Rate**: `rate(oauth_login_attempts_total{provider="google", status="success"}[5m])`
2. **Facebook OAuth Success Rate**: `rate(oauth_login_attempts_total{provider="facebook", status="success"}[5m])`
3. **Twitter OAuth Success Rate**: `rate(oauth_login_attempts_total{provider="twitter", status="success"}[5m])`
4. **OAuth Flow Latency** (heatmap): `oauth_authorization_duration_seconds`
5. **Account Linking Events**: `oauth_account_linked_total`

#### Dashboard 3: Email Delivery

**Panels:**
1. **Email Delivery Success Rate**: `rate(email_sent_total{status="success"}[5m]) / rate(email_sent_total[5m]) * 100`
2. **Email Delivery Latency** (p50, p95, p99): `email_delivery_duration_seconds`
3. **Email Retry Rate**: `rate(email_retries_total[5m])`
4. **Email Template Breakdown**: `email_sent_total` by template
5. **Email Provider Status**: SendGrid/SES API health

#### Dashboard 4: Rate Limiting

**Panels:**
1. **Rate Limit Checks** (counter): `rate_limit_check_total`
2. **Rate Limit Violations by Endpoint**: `rate_limit_exceeded_total` by endpoint
3. **Top Rate Limited IPs** (table): Group by IP address
4. **Rate Limit Check Latency**: `rate_limit_check_duration_seconds`
5. **Redis Connection Pool**: `redis_connection_pool_size`

### Alert Rules

Create `alerts/auth_security_oauth.yml`:

```yaml
groups:
  - name: auth_security
    interval: 30s
    rules:
      # Authentication Alerts
      - alert: HighLoginFailureRate
        expr: rate(auth_login_attempts_total{status="failed"}[5m]) > 10
        for: 5m
        labels:
          severity: warning
          component: authentication
        annotations:
          summary: "High login failure rate"
          description: "{{ $value }} failed login attempts per second"
          runbook: "https://docs.podforger.com/runbooks/high-login-failures"

      - alert: JWTTokenGenerationFailure
        expr: rate(auth_token_generation_total{status="failed"}[5m]) > 0
        for: 2m
        labels:
          severity: critical
          component: authentication
        annotations:
          summary: "JWT token generation failing"
          description: "Unable to generate JWT tokens"
          runbook: "https://docs.podforger.com/runbooks/jwt-token-failure"

      # Email Delivery Alerts
      - alert: EmailDeliveryFailureRate
        expr: rate(email_sent_total{status="failed"}[5m]) / rate(email_sent_total[5m]) > 0.05
        for: 10m
        labels:
          severity: warning
          component: email
        annotations:
          summary: "Email delivery failure rate above 5%"
          description: "{{ $value | humanizePercentage }} of emails failing to deliver"
          runbook: "https://docs.podforger.com/runbooks/email-delivery-failures"

      - alert: EmailDeliveryDown
        expr: rate(email_sent_total[5m]) == 0
        for: 15m
        labels:
          severity: critical
          component: email
        annotations:
          summary: "Email delivery completely stopped"
          description: "No emails sent in last 15 minutes"
          runbook: "https://docs.podforger.com/runbooks/email-service-down"

      # Rate Limiting Alerts
      - alert: HighRateLimitViolations
        expr: rate(rate_limit_exceeded_total[5m]) > 20
        for: 10m
        labels:
          severity: warning
          component: rate_limiting
        annotations:
          summary: "High rate of rate limit violations"
          description: "{{ $value }} violations per second"
          runbook: "https://docs.podforger.com/runbooks/high-rate-limit-violations"

      - alert: RedisConnectionFailure
        expr: up{job="redis"} == 0
        for: 1m
        labels:
          severity: critical
          component: redis
        annotations:
          summary: "Redis connection failed"
          description: "Rate limiting will fall back to in-memory storage"
          runbook: "https://docs.podforger.com/runbooks/redis-connection-failure"

      # OAuth Alerts
      - alert: OAuthProviderFailureRate
        expr: rate(oauth_login_attempts_total{status="failed"}[5m]) / rate(oauth_login_attempts_total[5m]) > 0.10
        for: 10m
        labels:
          severity: warning
          component: oauth
        annotations:
          summary: "OAuth provider failure rate above 10%"
          description: "Provider {{ $labels.provider }} failing at {{ $value | humanizePercentage }}"
          runbook: "https://docs.podforger.com/runbooks/oauth-provider-failures"

      - alert: OAuthProviderDown
        expr: rate(oauth_login_attempts_total{provider="google"}[10m]) == 0 AND time() - oauth_login_attempts_total{provider="google"} > 3600
        for: 30m
        labels:
          severity: critical
          component: oauth
        annotations:
          summary: "OAuth provider appears to be down"
          description: "No {{ $labels.provider }} logins in 30 minutes"
          runbook: "https://docs.podforger.com/runbooks/oauth-provider-down"
```

### Alert Notification Channels

**Slack Integration:**
```yaml
receivers:
  - name: 'slack-critical'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
        channel: '#alerts-critical'
        title: '🚨 {{ .GroupLabels.alertname }}'
        text: '{{ .CommonAnnotations.description }}'

  - name: 'slack-warning'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
        channel: '#alerts-warning'
        title: '⚠️ {{ .GroupLabels.alertname }}'
        text: '{{ .CommonAnnotations.description }}'
```

**PagerDuty Integration** (for critical alerts):
```yaml
  - name: 'pagerduty'
    pagerduty_configs:
      - service_key: 'YOUR-PAGERDUTY-SERVICE-KEY'
        description: '{{ .CommonAnnotations.summary }}'
        details:
          firing: '{{ .Alerts.Firing | len }}'
          runbook: '{{ .CommonAnnotations.runbook }}'
```

---

## Performance Testing

### Load Testing Scenarios

#### Scenario 1: Normal Load

**Objective:** Validate performance under typical production traffic.

**Configuration:**
- Users: 100 concurrent
- Duration: 10 minutes
- Endpoints:
  - 40% GET /api/v1/podcasts
  - 30% POST /auth/jwt/login
  - 20% POST /auth/register
  - 10% OAuth flows

**Success Criteria:**
- p95 latency < 500ms
- p99 latency < 1000ms
- Error rate < 0.1%

```python
# locust_normal_load.py
from locust import HttpUser, task, between

class PodForgerUser(HttpUser):
    wait_time = between(1, 3)

    @task(4)
    def get_podcasts(self):
        self.client.get("/api/v1/podcasts")

    @task(3)
    def login(self):
        self.client.post("/auth/jwt/login", data={
            "username": "test@example.com",
            "password": "password123"
        })

    @task(2)
    def register(self):
        self.client.post("/auth/register", json={
            "email": f"user{random.randint(1, 10000)}@example.com",
            "password": "SecureP@ssw0rd123"
        })

    @task(1)
    def oauth_google(self):
        self.client.get("/auth/google/authorize")
```

Run test:
```bash
locust -f locust_normal_load.py --host https://staging.podforger.com --users 100 --spawn-rate 10 --run-time 10m
```

#### Scenario 2: Peak Load

**Objective:** Validate performance during traffic spikes.

**Configuration:**
- Users: 500 concurrent
- Duration: 5 minutes
- Ramp-up: 50 users/second

**Success Criteria:**
- p95 latency < 1000ms
- p99 latency < 2000ms
- Error rate < 1%
- No rate limit false positives

#### Scenario 3: Brute Force Attack Simulation

**Objective:** Validate rate limiting under attack.

**Configuration:**
- Attackers: 10 concurrent
- Rate: 100 login attempts/second
- Duration: 5 minutes

**Success Criteria:**
- Rate limiter blocks >95% of attempts
- Legitimate users unaffected
- No performance degradation

```python
# locust_brute_force.py
from locust import HttpUser, task, constant

class BruteForceAttacker(HttpUser):
    wait_time = constant(0.01)  # 100 requests/second

    @task
    def login_attempt(self):
        self.client.post("/auth/jwt/login", data={
            "username": "victim@example.com",
            "password": f"wrong_password_{random.randint(1, 1000)}"
        })
```

---

## Security Hardening

### Production Security Checklist

#### Application Security

- [ ] **Environment Variables**:
  - [ ] No hardcoded secrets in code
  - [ ] All secrets from environment or secrets manager
  - [ ] `.env` files not committed to git

- [ ] **HTTPS Enforcement**:
  - [ ] All endpoints served over HTTPS only
  - [ ] HSTS header enabled (`Strict-Transport-Security`)
  - [ ] SSL/TLS certificate valid and not expiring soon

- [ ] **Headers Security**:
  ```python
  # Add security headers
  @app.middleware("http")
  async def add_security_headers(request: Request, call_next):
      response = await call_next(request)
      response.headers["X-Content-Type-Options"] = "nosniff"
      response.headers["X-Frame-Options"] = "DENY"
      response.headers["X-XSS-Protection"] = "1; mode=block"
      response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
      response.headers["Content-Security-Policy"] = "default-src 'self'"
      return response
  ```

- [ ] **CORS Restrictions**:
  - [ ] Only whitelisted origins
  - [ ] Minimal allowed methods (GET, POST, PUT, DELETE, PATCH)
  - [ ] Minimal allowed headers (Content-Type, Authorization, X-Request-ID)

- [ ] **Rate Limiting**:
  - [ ] Enabled on all auth endpoints
  - [ ] Tuned for production traffic
  - [ ] Monitoring and alerting configured

#### OAuth Security

- [ ] **Redirect URI Validation**:
  - [ ] Exact match only (no wildcards)
  - [ ] HTTPS required in production
  - [ ] Whitelisted in OAuth provider dashboards

- [ ] **State Parameter**:
  - [ ] CSRF protection enabled
  - [ ] State tokens generated with cryptographic randomness
  - [ ] State tokens validated on callback

- [ ] **Scope Minimization**:
  - [ ] Only request necessary scopes
  - [ ] Document why each scope is needed
  - [ ] Regular scope audit

#### Database Security

- [ ] **Connection Security**:
  - [ ] SSL/TLS required for database connections
  - [ ] Strong authentication (no default passwords)
  - [ ] Network isolation (VPC/private subnet)

- [ ] **Access Control**:
  - [ ] Principle of least privilege
  - [ ] Application user has minimal permissions
  - [ ] No direct database access from internet

- [ ] **Backup Security**:
  - [ ] Backups encrypted at rest
  - [ ] Backup retention policy defined
  - [ ] Backup restoration tested

#### Container Security

- [ ] **Image Security**:
  - [ ] Base images from trusted sources
  - [ ] Regular image updates
  - [ ] Vulnerability scanning (Trivy, Snyk)

- [ ] **Runtime Security**:
  - [ ] Non-root user in containers
  - [ ] Read-only root filesystem where possible
  - [ ] Resource limits configured

### Security Scanning

```bash
# Dependency vulnerability scan
pip-audit

# Container vulnerability scan
trivy image podforger-backend:latest

# OWASP ZAP scan
docker run -v $(pwd):/zap/wrk/:rw -t owasp/zap2docker-stable zap-full-scan.py \
  -t https://staging.podforger.com \
  -r zap_report.html

# Secrets scan
trufflehog git https://github.com/your-org/podforger --only-verified
```

---

## Incident Response

### Incident Response Team

| Role | Responsibilities | Contact |
|------|------------------|---------|
| **Incident Commander** | Coordinate response, make decisions | On-call rotation |
| **Technical Lead** | Diagnose issues, implement fixes | Backend team lead |
| **Communications Lead** | Update stakeholders, status page | Product manager |
| **Database Expert** | Database issues, migrations | DBA |
| **Security Expert** | Security incidents, forensics | Security team |

### Incident Severity Levels

| Severity | Definition | Response Time | Example |
|----------|------------|---------------|---------|
| **SEV-1 (Critical)** | Complete service outage | 15 minutes | All logins failing |
| **SEV-2 (High)** | Major feature broken | 1 hour | OAuth providers down |
| **SEV-3 (Medium)** | Minor feature degraded | 4 hours | Email delivery delayed |
| **SEV-4 (Low)** | Cosmetic issue | 1 business day | Typo in email template |

### Runbook: High Login Failure Rate

**Symptom:** Alert fires: `HighLoginFailureRate`

**Possible Causes:**
1. Database connection issues
2. JWT secret key mismatch
3. Password hashing algorithm issue
4. Malicious brute force attack

**Diagnostic Steps:**

```bash
# 1. Check recent login attempts
kubectl logs -l app=podforger-backend --tail=100 | grep "login_attempt"

# 2. Check database connectivity
kubectl exec -it podforger-backend-xxx -- python -c "
from app.core.database import get_db
import asyncio
asyncio.run(get_db().execute('SELECT 1'))
"

# 3. Check JWT token generation
kubectl exec -it podforger-backend-xxx -- python -c "
from app.auth.jwt_manager import create_access_token
print(create_access_token(user_id=1))
"

# 4. Check for brute force attack
kubectl logs -l app=podforger-backend | grep "rate_limit_exceeded" | wc -l
```

**Resolution:**

If database issue:
```bash
# Restart database connection pool
kubectl rollout restart deployment podforger-backend
```

If JWT secret mismatch:
```bash
# Verify SECRET_KEY matches across all pods
kubectl exec -it podforger-backend-xxx -- env | grep SECRET_KEY

# Update secret if needed
kubectl create secret generic podforger-secrets \
  --from-literal=SECRET_KEY=new-secret --dry-run=client -o yaml | kubectl apply -f -

kubectl rollout restart deployment podforger-backend
```

If brute force attack:
```bash
# Identify attacking IPs
kubectl logs -l app=podforger-backend | grep "rate_limit_exceeded" | \
  awk '{print $X}' | sort | uniq -c | sort -rn | head -10

# Block IPs at load balancer level
# (specific commands depend on your load balancer)
```

### Runbook: OAuth Provider Down

**Symptom:** Alert fires: `OAuthProviderDown`

**Possible Causes:**
1. OAuth provider API outage
2. Invalid OAuth credentials
3. Redirect URI mismatch
4. Network connectivity issues

**Diagnostic Steps:**

```bash
# 1. Check OAuth provider status pages
# Google: https://status.cloud.google.com
# Facebook: https://developers.facebook.com/status
# Twitter: https://api.twitterstat.us

# 2. Test OAuth authorization URL
curl -I https://accounts.google.com/o/oauth2/v2/auth

# 3. Check OAuth credentials in environment
kubectl exec -it podforger-backend-xxx -- env | grep GOOGLE_CLIENT

# 4. Test OAuth token exchange
# (Use provider's OAuth playground to verify credentials)
```

**Resolution:**

If provider outage:
```bash
# Enable maintenance mode message
kubectl set env deployment/podforger-backend \
  OAUTH_MAINTENANCE_MODE=true

# Update status page
curl -X POST https://status.podforger.com/api/incidents \
  -d '{"title": "Google OAuth Temporarily Unavailable", "status": "investigating"}'
```

If credentials invalid:
```bash
# Rotate OAuth credentials
# 1. Generate new credentials in provider dashboard
# 2. Update secrets
kubectl create secret generic oauth-secrets \
  --from-literal=GOOGLE_CLIENT_SECRET=new-secret \
  --dry-run=client -o yaml | kubectl apply -f -

# 3. Restart application
kubectl rollout restart deployment podforger-backend
```

---

## Rollback Procedures

### Immediate Rollback (< 5 minutes)

**Scenario:** Critical bug discovered immediately after deployment.

```bash
# 1. Switch traffic back to old version (Blue-Green)
kubectl patch service podforger-backend -p '{"spec":{"selector":{"version":"v1.0"}}}'

# 2. Verify old version healthy
kubectl get pods -l app=podforger-backend,version=v1.0

# 3. Monitor metrics
# Check Grafana dashboard for error rate normalization

# 4. Notify team
echo "Rolled back to v1.0 due to critical bug" | slack-notify

# 5. Incident postmortem
# Document what went wrong, why rollback was needed
```

### Database Rollback (< 1 hour)

**Scenario:** Database migration caused issues.

```bash
# 1. Stop application writes (maintenance mode)
kubectl scale deployment podforger-backend --replicas=0

# 2. Rollback migrations
kubectl exec -it podforger-db-xxx -- bash
alembic downgrade -1  # Or -N for N migrations

# 3. Verify database schema
psql -U podforger -d podforger_db -c "\d users"

# 4. Restart application with old version
kubectl patch service podforger-backend -p '{"spec":{"selector":{"version":"v1.0"}}}'
kubectl scale deployment podforger-backend --replicas=3

# 5. Verify application health
kubectl rollout status deployment podforger-backend
```

### Full Restoration from Backup (> 1 hour)

**Scenario:** Data corruption, need complete restoration.

```bash
# 1. CRITICAL: Stop all writes immediately
kubectl scale deployment podforger-backend --replicas=0

# 2. Create backup of current state (for forensics)
pg_dump -U podforger podforger_db > corrupted_backup_$(date +%Y%m%d_%H%M%S).sql

# 3. Drop corrupted database
dropdb -U podforger podforger_db

# 4. Restore from backup
createdb -U podforger podforger_db
pg_restore -U podforger -d podforger_db backup_2025-11-06_02-00.dump

# 5. Verify data integrity
psql -U podforger -d podforger_db -c "SELECT COUNT(*) FROM users;"
psql -U podforger -d podforger_db -c "SELECT COUNT(*) FROM user_oauth_accounts;"

# 6. Restart application
kubectl scale deployment podforger-backend --replicas=3

# 7. Post-restoration validation
# Run integration tests
pytest tests/integration/ --production-mode
```

---

## Documentation & Training

### Documentation Deliverables

- [ ] **API Documentation** (`docs/api/`)
  - [ ] OAuth endpoints documented
  - [ ] Request/response examples
  - [ ] Error codes and handling
  - [ ] Rate limit headers explained

- [ ] **Architecture Documentation** (`docs/architecture.md`)
  - [ ] Updated system diagrams
  - [ ] OAuth flow diagrams
  - [ ] Database schema diagrams
  - [ ] Sequence diagrams

- [ ] **Runbooks** (`docs/runbooks/`)
  - [ ] `high-login-failures.md`
  - [ ] `oauth-provider-down.md`
  - [ ] `email-delivery-failures.md`
  - [ ] `rate-limit-issues.md`
  - [ ] `database-migration-rollback.md`

- [ ] **Deployment Guide** (`docs/deployment/`)
  - [ ] `production-deployment.md`
  - [ ] `zero-downtime-migration.md`
  - [ ] `secret-rotation.md`
  - [ ] `rollback-procedures.md`

- [ ] **User Documentation** (`docs/user/`)
  - [ ] "How to link OAuth accounts"
  - [ ] "How to unlink OAuth providers"
  - [ ] "Account security best practices"

### Team Training

**Training Session 1: OAuth Architecture**
- Duration: 2 hours
- Topics:
  - OAuth 2.0 flow walkthrough
  - Account linking logic
  - Multi-provider management
  - Troubleshooting OAuth issues

**Training Session 2: Incident Response**
- Duration: 2 hours
- Topics:
  - Runbook walkthroughs
  - Monitoring dashboard tour
  - Alert investigation procedures
  - Rollback procedures practice

**Training Session 3: Production Deployment**
- Duration: 1 hour
- Topics:
  - Blue-green deployment process
  - Database migration execution
  - Post-deployment validation
  - Rollback decision criteria

---

## Post-Deployment Validation

### Validation Checklist

#### Day 1: Immediate Validation (within 4 hours)

- [ ] **Smoke Tests**:
  - [ ] User can log in with email/password
  - [ ] User can register new account
  - [ ] Password reset email delivered
  - [ ] Email verification works
  - [ ] Google OAuth login works
  - [ ] Facebook OAuth login works
  - [ ] Twitter OAuth login works

- [ ] **Metrics Verification**:
  - [ ] Prometheus scraping metrics
  - [ ] Grafana dashboards loading
  - [ ] All metrics populating
  - [ ] No spike in error rates

- [ ] **Alert Verification**:
  - [ ] Test alerts firing correctly
  - [ ] Notifications reaching Slack/PagerDuty
  - [ ] Runbooks linked and accessible

#### Week 1: Short-Term Validation

- [ ] **Performance Validation**:
  - [ ] p95 latency meets SLA (<500ms)
  - [ ] Error rate <0.1%
  - [ ] OAuth success rate >99%
  - [ ] Email delivery rate >99%

- [ ] **User Feedback**:
  - [ ] Monitor support tickets
  - [ ] Track user complaints
  - [ ] Review app store ratings (if applicable)

- [ ] **Cost Analysis**:
  - [ ] SendGrid usage within budget
  - [ ] Redis costs acceptable
  - [ ] OAuth API costs minimal

#### Month 1: Long-Term Validation

- [ ] **Feature Adoption**:
  - [ ] % of users using OAuth login
  - [ ] Most popular OAuth provider
  - [ ] Multi-provider account linking rate

- [ ] **Reliability Metrics**:
  - [ ] Uptime >99.9%
  - [ ] Mean time to resolution (MTTR) <1 hour
  - [ ] Number of incidents
  - [ ] Severity of incidents

- [ ] **Security Audit**:
  - [ ] No security incidents
  - [ ] Penetration test passed
  - [ ] Vulnerability scan clean

---

## Success Metrics

### Key Performance Indicators (KPIs)

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Deployment Success** | Zero downtime | Uptime monitoring |
| **Login Success Rate** | >99.5% | Prometheus |
| **OAuth Success Rate** | >99% | Prometheus |
| **Email Delivery Rate** | >99% | Prometheus |
| **p95 Latency** | <500ms | Prometheus |
| **Security Incidents** | 0 critical | Incident tracking |
| **Mean Time to Recovery** | <1 hour | Incident tracking |
| **User Adoption (OAuth)** | >30% within 3 months | Analytics |

---

## Related Documents

- **Master Plan**: `DD-14-Auth-Security-OAuth-Master.md`
- **Phase 1**: `DD-14-Phase-1-Email-Delivery.md`
- **Phase 2**: `DD-14-Phase-2-Rate-Limiting-CORS.md`
- **Phase 3**: `DD-14-Phase-3-OAuth-Google.md`
- **Phase 4**: `DD-14-Phase-4-OAuth-Facebook-Twitter.md`
- **Observability**: `docs/design/DD-13-Observability-Logging-System.md`

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-11-06 | Claude Code Agent | Initial Phase 5 document |

---

**Production deployment complete! 🚀**

Monitor dashboards, watch alerts, and celebrate with the team! 🎉
