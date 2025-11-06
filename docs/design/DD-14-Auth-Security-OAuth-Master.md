# DD-14: Authentication Security & OAuth Integration - Master Plan

**Document Version:** 1.0
**Created:** 2025-11-06
**Status:** 🟡 Planning
**Priority:** 🔴 Critical
**Estimated Timeline:** 6-8 weeks

---

## Executive Summary

This design document series outlines the implementation of critical authentication security improvements and OAuth provider integration for PodForge. The work is divided into **5 phases** to ensure manageable implementation, comprehensive testing, and production-ready deployment.

### Current State Assessment

PodForge has a solid authentication foundation built on FastAPI-Users, but has critical gaps:

| Component | Status | Severity | Impact |
|-----------|--------|----------|--------|
| Email Delivery | ❌ Not Implemented | 🔴 **Critical** | Password reset and email verification broken |
| Rate Limiting | ❌ Not Implemented | 🟡 Medium | Vulnerable to brute force attacks |
| CORS Configuration | ⚠️ Too Permissive | 🟢 Low | Potential security exposure |
| OAuth Integration | ❌ Not Implemented | 🔵 Feature Gap | Limited user onboarding options |
| Token Revocation | ⚠️ Partial | 🟡 Medium | Logout doesn't invalidate JWTs |

### Strategic Goals

1. **Security First**: Fix critical authentication vulnerabilities
2. **User Experience**: Enable seamless OAuth login (Google, Facebook, Twitter)
3. **Production Ready**: Comprehensive testing, monitoring, and deployment procedures
4. **Maintainable**: Follow TDD, documentation standards, and PodForge conventions

---

## Implementation Phases

### Phase 1: Email Delivery Integration (Week 1-2)
**Document:** `DD-14-Phase-1-Email-Delivery.md`
**Priority:** 🔴 Critical
**Estimated Effort:** 1-2 weeks

**Deliverables:**
- ✅ SendGrid/AWS SES integration
- ✅ Email template system (password reset, verification, welcome)
- ✅ Email service with retry logic and error handling
- ✅ Email delivery tracking and monitoring
- ✅ 80%+ test coverage

**Why First:**
- Blocks password reset and email verification flows
- Required for production-ready authentication
- Foundation for future notification features

**Key Files:**
- `backend/app/services/email_service.py`
- `backend/app/templates/email/`
- `backend/app/auth/user_manager.py` (complete TODOs)
- `backend/tests/unit/services/test_email_service.py`

---

### Phase 2: Rate Limiting & CORS Refinement (Week 2-3)
**Document:** `DD-14-Phase-2-Rate-Limiting-CORS.md`
**Priority:** 🟡 Medium
**Estimated Effort:** 1 week

**Deliverables:**
- ✅ SlowAPI rate limiting middleware
- ✅ Redis-backed rate limit storage
- ✅ Per-endpoint rate limit configuration
- ✅ CORS method/header restrictions
- ✅ Rate limit monitoring and metrics
- ✅ 80%+ test coverage

**Why Second:**
- Protects newly functional auth endpoints
- Prevents brute force attacks
- Hardens security perimeter

**Key Files:**
- `backend/app/middleware/rate_limiter.py`
- `backend/app/core/config.py` (CORS refinement)
- `backend/app/api/routes/auth.py` (rate limit decorators)
- `backend/tests/integration/test_rate_limiting.py`

---

### Phase 3: OAuth Infrastructure & Google (Week 3-5)
**Document:** `DD-14-Phase-3-OAuth-Google.md`
**Priority:** 🔵 High
**Estimated Effort:** 2 weeks

**Deliverables:**
- ✅ Database schema for OAuth (provider, oauth_id, metadata)
- ✅ OAuth base infrastructure (FastAPI-Users integration)
- ✅ Google OAuth 2.0 implementation
- ✅ Account linking by email
- ✅ OAuth-specific user manager hooks
- ✅ 80%+ test coverage (including contract tests)

**Why Third:**
- Requires email delivery (Phase 1) for account linking notifications
- Benefits from rate limiting (Phase 2) on OAuth endpoints
- Google is most popular OAuth provider (implement first)

**Key Files:**
- `backend/app/models/user.py` (OAuth fields)
- `backend/app/auth/oauth.py` (OAuth backends)
- `backend/app/auth/oauth_providers/google.py`
- `database/migrations/XXXX_add_oauth_fields.py`
- `backend/tests/integration/test_oauth_google.py`

---

### Phase 4: Facebook & Twitter OAuth (Week 5-6)
**Document:** `DD-14-Phase-4-OAuth-Facebook-Twitter.md`
**Priority:** 🔵 Medium
**Estimated Effort:** 1 week

**Deliverables:**
- ✅ Facebook OAuth integration
- ✅ Twitter OAuth 2.0 integration
- ✅ Provider-specific scope handling
- ✅ Multi-provider account linking UI/API
- ✅ 80%+ test coverage

**Why Fourth:**
- Builds on OAuth infrastructure from Phase 3
- Incremental provider addition (lower risk)
- Demonstrates extensibility of OAuth system

**Key Files:**
- `backend/app/auth/oauth_providers/facebook.py`
- `backend/app/auth/oauth_providers/twitter.py`
- `backend/app/api/routes/user_accounts.py` (account management)
- `backend/tests/integration/test_oauth_multi_provider.py`

---

### Phase 5: Production Deployment & Monitoring (Week 6-8)
**Document:** `DD-14-Phase-5-Production-Deployment.md`
**Priority:** 🔴 Critical
**Estimated Effort:** 2 weeks

**Deliverables:**
- ✅ Production environment configuration
- ✅ Secret management (OAuth credentials, email API keys)
- ✅ Database migration runbook
- ✅ Monitoring dashboards (auth metrics, email delivery, OAuth flows)
- ✅ Incident response playbooks
- ✅ Performance testing and optimization
- ✅ User documentation and migration guides

**Why Last:**
- All features implemented and tested
- End-to-end validation
- Production readiness verification

**Key Files:**
- `docs/deployment/auth-oauth-deployment.md`
- `docs/runbooks/auth-incident-response.md`
- `monitoring/dashboards/auth-metrics.json`
- `.env.production.template`

---

## Cross-Phase Requirements

### TDD Enforcement (All Phases)

**Mandatory Red-Green-Refactor Workflow:**

1. **🔴 RED**: Write failing test first
   - Define expected behavior
   - Test must fail initially
   - Use descriptive test names

2. **🟢 GREEN**: Implement minimal code to pass
   - Get to green quickly
   - No premature optimization
   - Pass all tests

3. **🔵 REFACTOR**: Clean up code
   - Improve structure
   - Tests still pass
   - Extract functions, improve naming

**Coverage Requirements:**
- **Minimum 80% code coverage** for all new code
- **Unit tests**: 90%+ coverage of business logic
- **Integration tests**: Critical user journeys covered
- **Contract tests**: OAuth provider integrations validated

### Documentation Standards (All Phases)

**Update Documentation Together with Code:**

1. **`docs/db_datamodel.md`** - When schema changes (Phase 3)
2. **`docs/architecture.md`** - When adding new services (Phases 1, 2, 3)
3. **`docs/api-design.md`** - When adding OAuth endpoints (Phases 3, 4)
4. **`CLAUDE.md`** - When changing development patterns
5. **`README.md`** - When user-facing features change

### Security Standards (All Phases)

**Security Checklist for Each Phase:**

- ✅ Input validation (Pydantic schemas)
- ✅ SQL injection prevention (SQLAlchemy ORM)
- ✅ XSS protection (proper encoding)
- ✅ CSRF protection (where applicable)
- ✅ Rate limiting (Phase 2+)
- ✅ Audit logging (all security events)
- ✅ Secret management (environment variables)
- ✅ Error handling (no sensitive data in errors)

### Observability Standards (All Phases)

**Metrics to Implement:**

```python
# Email metrics (Phase 1)
email_sent_total{status="success|failed", template="reset|verify|welcome"}
email_delivery_duration_seconds{provider="sendgrid|ses"}

# Rate limiting metrics (Phase 2)
rate_limit_exceeded_total{endpoint="/auth/jwt/login", user_id="X"}
rate_limit_remaining_gauge{endpoint="/auth/jwt/login", user_id="X"}

# OAuth metrics (Phases 3-4)
oauth_login_attempts_total{provider="google|facebook|twitter", status="success|failed"}
oauth_account_linking_total{provider="google|facebook|twitter", status="linked|created"}
oauth_authorization_duration_seconds{provider="google|facebook|twitter"}
```

**Logging Standards:**

- Use structlog for structured logging
- Include correlation IDs (from request tracing middleware)
- Log security events: login attempts, OAuth flows, account linking
- Log performance: email delivery times, OAuth response times

---

## Dependencies & Prerequisites

### Python Packages (Add to requirements.txt)

```
# Phase 1: Email
sendgrid==6.11.0                 # SendGrid client
boto3==1.34.0                    # AWS SDK (for SES)
jinja2==3.1.3                    # Email templating

# Phase 2: Rate Limiting
slowapi==0.1.9                   # Rate limiting for FastAPI
redis==5.0.1                     # Redis client (rate limit storage)

# Phase 3-4: OAuth
httpx-oauth==0.13.0              # OAuth clients for FastAPI-Users
authlib==1.3.0                   # OAuth2/OIDC library
python-multipart==0.0.6          # Form data parsing (OAuth callbacks)

# Testing
pytest-asyncio==0.23.0           # Async test support
pytest-mock==3.12.0              # Mocking utilities
responses==0.24.0                # HTTP request mocking
```

### Infrastructure Requirements

**Phase 1 - Email:**
- SendGrid account + API key OR AWS SES credentials
- Email domain verification (SPF, DKIM records)

**Phase 2 - Rate Limiting:**
- Redis instance (add to docker-compose.yml)
- Redis connection in config

**Phase 3-4 - OAuth:**
- Google Cloud Project + OAuth credentials
- Facebook App + OAuth credentials
- Twitter Developer App + OAuth credentials
- OAuth redirect URIs configured in each provider

**Phase 5 - Production:**
- Production PostgreSQL database
- Production Redis instance
- Secret management system (AWS Secrets Manager, HashiCorp Vault, etc.)
- Monitoring infrastructure (Prometheus, Grafana)

---

## Testing Strategy

### Test Pyramid Approach

```
                    E2E Tests (5%)
                 /                 \
            Integration Tests (25%)
          /                           \
       Unit Tests (70%)
```

### Test Categories by Phase

**Phase 1 - Email:**
- Unit: Email template rendering, email service methods
- Integration: Email delivery with mock SMTP server
- Contract: SendGrid/SES API contract tests

**Phase 2 - Rate Limiting:**
- Unit: Rate limit calculation logic
- Integration: Rate limit enforcement on endpoints
- Performance: High-load rate limit testing

**Phase 3 - OAuth (Google):**
- Unit: OAuth token validation, user creation logic
- Integration: Full OAuth flow with mock provider
- Contract: Google OAuth API contract tests
- E2E: Real OAuth flow in staging environment

**Phase 4 - OAuth (Facebook/Twitter):**
- Unit: Provider-specific token handling
- Integration: Multi-provider account linking
- Contract: Facebook/Twitter API contract tests

**Phase 5 - Production:**
- Load testing: Auth endpoints under realistic load
- Security testing: Penetration testing, vulnerability scanning
- Chaos testing: Failure scenarios (email down, Redis down, OAuth provider down)

### Test Fixtures (Shared Across Phases)

Located in `backend/tests/conftest.py`:

```python
@pytest.fixture
async def test_db():
    """Isolated test database session"""

@pytest.fixture
async def test_user(test_db):
    """Standard test user with password"""

@pytest.fixture
async def test_admin(test_db):
    """Admin user for permission tests"""

@pytest.fixture
async def authenticated_client(test_user):
    """HTTP client with valid JWT"""

@pytest.fixture
def mock_email_service(monkeypatch):
    """Mock email service for testing"""

@pytest.fixture
def mock_redis(monkeypatch):
    """Mock Redis for rate limiting tests"""

@pytest.fixture
def mock_oauth_provider(monkeypatch):
    """Mock OAuth provider responses"""
```

---

## Risk Assessment

### High Risks

| Risk | Mitigation | Phase |
|------|------------|-------|
| **Email delivery failures** | Implement retry logic, fallback providers, monitoring | Phase 1 |
| **OAuth provider downtime** | Graceful degradation, maintain email/password login | Phases 3-4 |
| **Rate limiting too aggressive** | Configurable limits, whitelist for admins, monitoring | Phase 2 |
| **Account linking conflicts** | Transaction safety, conflict resolution UI, audit logs | Phases 3-4 |
| **Production migration issues** | Comprehensive runbook, rollback procedures, staged rollout | Phase 5 |

### Medium Risks

| Risk | Mitigation | Phase |
|------|------------|-------|
| **Email template rendering errors** | Template validation in tests, error handling | Phase 1 |
| **Redis connection failures** | In-memory fallback, connection pooling, monitoring | Phase 2 |
| **OAuth scope creep** | Minimal scopes requested, documented in code | Phases 3-4 |
| **Token expiry edge cases** | Comprehensive token lifecycle tests | All |

---

## Success Criteria

### Phase 1 Success Metrics
- ✅ 100% of password reset emails delivered within 30 seconds
- ✅ Email verification flow <2% failure rate
- ✅ 80%+ test coverage
- ✅ Email delivery monitoring dashboard operational

### Phase 2 Success Metrics
- ✅ 0 successful brute force attacks in penetration testing
- ✅ Rate limit violations logged and tracked
- ✅ <1% false positive rate on legitimate traffic
- ✅ CORS policy restricts to documented methods only

### Phase 3 Success Metrics
- ✅ Google OAuth login success rate >99%
- ✅ Account linking by email works in 100% of test cases
- ✅ OAuth flow latency <2 seconds (p95)
- ✅ Contract tests pass against live Google OAuth API

### Phase 4 Success Metrics
- ✅ Facebook and Twitter OAuth >99% success rate
- ✅ Multi-provider account management UI functional
- ✅ No account duplication with same email across providers

### Phase 5 Success Metrics
- ✅ Production deployment successful with zero downtime
- ✅ All monitoring dashboards operational
- ✅ Incident response playbooks tested
- ✅ User documentation complete and published

---

## Rollback Procedures

### Phase 1 Rollback
- Revert email service integration
- Restore TODO comments in user_manager.py
- Remove email service from dependency injection

### Phase 2 Rollback
- Disable rate limiting middleware
- Revert CORS configuration to permissive
- Remove Redis dependency

### Phase 3-4 Rollback
- Disable OAuth routes (don't delete code)
- Revert database migration (oauth fields nullable)
- Remove OAuth clients from authentication backends

### Phase 5 Rollback
- Full database backup before migration
- Blue-green deployment for zero-downtime rollback
- Feature flags to disable OAuth without code deployment

---

## Timeline & Milestones

```
Week 1-2:  Phase 1 - Email Delivery
           ├─ Week 1: Implementation + Unit Tests
           └─ Week 2: Integration Tests + Documentation

Week 2-3:  Phase 2 - Rate Limiting & CORS
           └─ Week 2-3: Implementation + Tests + Security Review

Week 3-5:  Phase 3 - OAuth Infrastructure & Google
           ├─ Week 3: Database migration + OAuth base
           ├─ Week 4: Google OAuth implementation
           └─ Week 5: Testing + Documentation

Week 5-6:  Phase 4 - Facebook & Twitter OAuth
           ├─ Week 5: Facebook implementation
           └─ Week 6: Twitter + Multi-provider UI

Week 6-8:  Phase 5 - Production Deployment
           ├─ Week 6: Production config + Migration runbook
           ├─ Week 7: Performance testing + Monitoring
           └─ Week 8: Deployment + Documentation
```

**Total Timeline:** 6-8 weeks (including testing and documentation)

---

## Document Navigation

| Phase | Document | Priority | Estimated Effort |
|-------|----------|----------|------------------|
| **Phase 1** | [DD-14-Phase-1-Email-Delivery.md](DD-14-Phase-1-Email-Delivery.md) | 🔴 Critical | 1-2 weeks |
| **Phase 2** | [DD-14-Phase-2-Rate-Limiting-CORS.md](DD-14-Phase-2-Rate-Limiting-CORS.md) | 🟡 Medium | 1 week |
| **Phase 3** | [DD-14-Phase-3-OAuth-Google.md](DD-14-Phase-3-OAuth-Google.md) | 🔵 High | 2 weeks |
| **Phase 4** | [DD-14-Phase-4-OAuth-Facebook-Twitter.md](DD-14-Phase-4-OAuth-Facebook-Twitter.md) | 🔵 Medium | 1 week |
| **Phase 5** | [DD-14-Phase-5-Production-Deployment.md](DD-14-Phase-5-Production-Deployment.md) | 🔴 Critical | 2 weeks |

---

## Related Documents

- **Database Schema**: `docs/db_datamodel.md` - User and auth table definitions
- **Architecture**: `docs/architecture.md` - System design and tech stack
- **API Design**: `docs/api-design.md` - REST API specifications
- **Observability**: `docs/design/DD-13-Observability-Logging-System.md` - Logging and metrics
- **CLAUDE.md**: Project development guidelines and TDD standards

---

## Approval & Sign-Off

| Role | Name | Approval Date | Signature |
|------|------|---------------|-----------|
| **Author** | Claude Code Agent | 2025-11-06 | ✅ |
| **Tech Lead** | TBD | Pending | ⏳ |
| **Security Reviewer** | TBD | Pending | ⏳ |
| **Product Owner** | TBD | Pending | ⏳ |

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-11-06 | Claude Code Agent | Initial master plan creation |

---

**Next Steps:**
1. Review master plan with team
2. Begin Phase 1: Email Delivery Integration
3. Read detailed implementation guide: [DD-14-Phase-1-Email-Delivery.md](DD-14-Phase-1-Email-Delivery.md)
