# Security Audit Launch - Comprehensive Analysis Prompt

**Purpose**: Launch a full security audit of PodForger using AI agents and specialized skills
**Output**: Detailed security audit report saved to `docs/SECURITY_AUDIT_REPORT.md`
**Estimated Duration**: 30-60 minutes depending on codebase size

---

## Quick Launch (Copy-Paste Ready)

```
Conduct a comprehensive security audit of the PodForger application.

## Scope

Analyze the entire codebase for security vulnerabilities across:
1. **Authentication & Authorization** - JWT, sessions, RBAC, password handling
2. **API Security** - Input validation, SQL injection, rate limiting, CORS
3. **Payment Security** - Stripe integration, webhook verification, billing manipulation
4. **Data Protection** - PII handling, secrets management, logging practices
5. **LLM Security** - Prompt injection, template security, AI safety
6. **Frontend Security** - XSS, CSP, client-side secrets, route protection
7. **Infrastructure** - Docker security, database connections, command injection

## Analysis Requirements

For each security domain:
- Search for vulnerable patterns using Grep/Glob
- Read and analyze critical security files
- Identify specific vulnerabilities with file:line references
- Classify severity: CRITICAL, HIGH, MEDIUM, LOW
- Provide code evidence for each finding
- Recommend specific fixes with code examples

## Key Files to Analyze

### Authentication
- `frontend/app/api/auth/[...nextauth]/route.ts`
- `backend/app/auth/*.py`
- `backend/app/core/nextauth.py`
- `backend/app/api/dependencies.py`

### API Security
- `backend/app/api/v1/*.py`
- `backend/app/middleware/*.py`
- `backend/app/main.py`

### Payment Security
- `backend/app/api/v1/billing.py`
- `backend/app/api/v1/webhooks.py`
- `backend/app/services/stripe_service.py`

### Data Protection
- `backend/app/core/config.py`
- `backend/.env.example`
- All files with logging statements

### LLM Security
- `backend/app/services/prompt_injection_validator.py`
- `backend/app/services/prompt_template_service.py`
- `backend/app/services/script_generation_service.py`

### Frontend Security
- `frontend/middleware.ts`
- `frontend/next.config.ts`
- `frontend/app/api/**/*.ts`

### Infrastructure
- `backend/Dockerfile`
- `docker-compose.yml`
- `.gitignore`

## Search Patterns to Check

```bash
# Secrets and credentials
grep -r "password\|secret\|key\|token" --include="*.py" --include="*.ts"
grep -r "hardcoded\|default" backend/app/core/config.py

# SQL injection
grep -r "f\".*SELECT\|f\".*INSERT\|f\".*UPDATE\|f\".*DELETE" --include="*.py"
grep -r "execute.*%" --include="*.py"

# Command injection
grep -r "subprocess\|os.system\|shell=True" --include="*.py"

# XSS vectors
grep -r "dangerouslySetInnerHTML\|innerHTML" --include="*.tsx" --include="*.ts"

# Rate limiting
grep -r "rate.limit\|limiter\|throttle" --include="*.py"

# Authentication bypass
grep -r "skip.*auth\|bypass\|no.verify" --include="*.py"

# Logging PII
grep -r "logger.*email\|logger.*password\|logger.*token" --include="*.py"
```

## Output Format

Create a detailed report at `docs/SECURITY_AUDIT_REPORT.md` with:

1. **Executive Summary**
   - Risk summary table (CRITICAL/HIGH/MEDIUM/LOW counts)
   - Key findings (top 5 issues)
   - Overall security posture assessment

2. **Detailed Findings by Domain**
   - For each domain, list:
     - File analyzed
     - Strengths found
     - Issues with severity, location, and recommendation
     - Code evidence

3. **Pre-Launch Security Checklist**
   - CRITICAL items (must fix before launch)
   - HIGH priority items (should fix before launch)
   - MEDIUM priority items (address soon after launch)
   - LOW priority items (nice to have)

4. **Compliance Considerations**
   - GDPR readiness
   - PCI DSS (for payment handling)
   - General security best practices

5. **Appendices**
   - Files reviewed
   - Tools and methodology used

## Important Instructions

- DO NOT modify any code during the audit
- DO NOT skip any security domain
- DO provide specific file:line references for all findings
- DO include code evidence for vulnerabilities
- DO provide actionable fix recommendations
- DO classify every finding by severity
- SAVE the report to `docs/SECURITY_AUDIT_REPORT.md`
```

---

## Detailed Launch Prompt (Full Context Version)

For a more thorough audit with additional context, use this expanded prompt:

```
# COMPREHENSIVE SECURITY AUDIT - PodForger Application

## Mission

You are a security auditor conducting a thorough security assessment of PodForger, an AI-powered podcast generation platform. Your goal is to identify vulnerabilities, assess risks, and provide actionable recommendations before production launch.

## Application Context

**Tech Stack**:
- Backend: Python 3.11+, FastAPI 0.115+, SQLAlchemy 2.0, Pydantic V2
- Frontend: TypeScript 5.6+, Next.js 16, React 19, Tailwind CSS 4
- Database: PostgreSQL 15+
- Authentication: NextAuth.js with httpOnly cookies, JWT tokens
- Payments: Stripe integration with webhooks
- AI/LLM: OpenAI, Anthropic, Ollama (self-hosted)
- TTS: VibeVoice, Chatterbox (self-hosted GPU services)
- Infrastructure: Docker, Tailscale VPN, hybrid cloud

**Current Stage**: Pre-Launch (~80% complete)

**Key Security Concerns**:
1. User authentication and session management
2. Payment processing and subscription management
3. LLM prompt injection and AI safety
4. User data protection (GDPR considerations)
5. API security and rate limiting
6. Infrastructure security

## Audit Methodology

### Phase 1: Reconnaissance (Information Gathering)

1. **Map the attack surface**:
   - Identify all API endpoints
   - List authentication entry points
   - Document external integrations (Stripe, Brevo, LLM providers)
   - Identify file upload/processing points
   - Map user input fields

2. **Understand data flows**:
   - User registration → email verification → login
   - Payment → Stripe checkout → webhook → subscription update
   - Content creation → LLM processing → TTS generation → audio delivery

### Phase 2: Vulnerability Assessment

For EACH security domain, perform:

#### 2.1 Authentication & Authorization

**Files to analyze**:
```
frontend/app/api/auth/[...nextauth]/route.ts
backend/app/auth/jwt_manager.py
backend/app/auth/password.py
backend/app/auth/password_validator.py
backend/app/auth/user_manager.py
backend/app/core/nextauth.py
backend/app/api/dependencies.py
backend/app/services/password_reset_service.py
backend/app/services/rbac_service.py
```

**Check for**:
- [ ] Weak password requirements
- [ ] Insecure session management
- [ ] JWT vulnerabilities (algorithm confusion, weak secrets)
- [ ] Password reset token predictability
- [ ] Account enumeration
- [ ] Brute force vulnerabilities
- [ ] Privilege escalation paths
- [ ] RBAC bypass opportunities

#### 2.2 API Security

**Files to analyze**:
```
backend/app/api/v1/*.py (all endpoints)
backend/app/middleware/cors_middleware.py
backend/app/middleware/request_tracing.py
backend/app/main.py
backend/app/schemas/*.py (all schemas)
```

**Check for**:
- [ ] SQL injection (raw queries, f-strings with SQL)
- [ ] NoSQL injection
- [ ] Missing input validation
- [ ] Missing rate limiting
- [ ] CORS misconfiguration
- [ ] Mass assignment vulnerabilities
- [ ] IDOR (Insecure Direct Object Reference)
- [ ] Missing authorization checks

#### 2.3 Payment Security

**Files to analyze**:
```
backend/app/api/v1/billing.py
backend/app/api/v1/webhooks.py
backend/app/services/stripe_service.py
backend/app/services/subscription_service.py
backend/app/services/pricing_service.py
```

**Check for**:
- [ ] Webhook signature verification
- [ ] Price manipulation
- [ ] Subscription bypass
- [ ] Race conditions in payment processing
- [ ] Idempotency handling
- [ ] PCI DSS compliance issues

#### 2.4 Data Protection

**Files to analyze**:
```
backend/app/core/config.py
backend/app/core/logging.py
backend/.env.example
frontend/.env.example
.gitignore
backend/app/services/user_deletion_service.py
```

**Check for**:
- [ ] Hardcoded secrets
- [ ] Secrets in logs
- [ ] PII in logs
- [ ] Insecure defaults
- [ ] Missing encryption at rest
- [ ] Missing encryption in transit
- [ ] Data retention issues

#### 2.5 LLM Security

**Files to analyze**:
```
backend/app/services/prompt_injection_validator.py
backend/app/services/prompt_template_service.py
backend/app/services/script_generation_service.py
backend/app/services/topic_research_service.py
backend/app/services/article_classification_service.py
database/seed/004_prompt_templates.sql
```

**Check for**:
- [ ] Prompt injection vulnerabilities
- [ ] Prompt leaking
- [ ] Jailbreak vectors
- [ ] Unsafe content generation
- [ ] API key exposure
- [ ] Cost abuse vectors

#### 2.6 Frontend Security

**Files to analyze**:
```
frontend/middleware.ts
frontend/next.config.ts
frontend/app/api/**/*.ts
frontend/components/**/*.tsx (sample)
frontend/lib/api/client.ts
```

**Check for**:
- [ ] XSS vulnerabilities
- [ ] CSRF protection
- [ ] Client-side secrets
- [ ] Security headers (CSP, X-Frame-Options, etc.)
- [ ] Open redirects
- [ ] Clickjacking vulnerabilities

#### 2.7 Infrastructure Security

**Files to analyze**:
```
backend/Dockerfile
frontend/Dockerfile (if exists)
docker-compose.yml
docker-compose.*.yml
.github/workflows/*.yml (if exists)
```

**Check for**:
- [ ] Container running as root
- [ ] Exposed ports
- [ ] Hardcoded credentials in Docker
- [ ] Insecure base images
- [ ] Missing health checks
- [ ] Command injection in build scripts

### Phase 3: Risk Assessment

For each vulnerability found:

1. **Classify severity**:
   - **CRITICAL**: Immediate exploitation possible, high impact (auth bypass, RCE, data breach)
   - **HIGH**: Exploitable with some effort, significant impact (privilege escalation, payment manipulation)
   - **MEDIUM**: Requires specific conditions, moderate impact (information disclosure, DoS)
   - **LOW**: Minimal impact or unlikely exploitation (best practice violations)

2. **Document evidence**:
   - Exact file and line number
   - Code snippet showing vulnerability
   - Exploitation scenario
   - Potential impact

3. **Provide remediation**:
   - Specific code fix with example
   - Alternative solutions if applicable
   - Testing recommendations

### Phase 4: Report Generation

Generate comprehensive report at `docs/SECURITY_AUDIT_REPORT.md`:

```markdown
# PodForger Security Audit Report

**Audit Date:** [DATE]
**Auditor:** Claude Code (Security Auditor)
**Application Version:** Pre-Launch
**Scope:** Full security audit

---

## Executive Summary

[Risk summary table]
[Key findings]
[Overall assessment]

---

## 1. Authentication & Authorization
[Detailed findings]

## 2. API Security
[Detailed findings]

## 3. Payment Security
[Detailed findings]

## 4. Data Protection
[Detailed findings]

## 5. LLM Security
[Detailed findings]

## 6. Frontend Security
[Detailed findings]

## 7. Infrastructure Security
[Detailed findings]

---

## Pre-Launch Security Checklist

### CRITICAL (Must Fix)
- [ ] Item 1
- [ ] Item 2

### HIGH Priority
- [ ] Item 1
- [ ] Item 2

### MEDIUM Priority
- [ ] Item 1

### LOW Priority
- [ ] Item 1

---

## Compliance Considerations
[GDPR, PCI DSS, etc.]

---

## Appendices
[Files reviewed, methodology]
```

## Execution Guidelines

1. **Use the security-auditor agent** for comprehensive analysis
2. **Search systematically** - use Grep/Glob before reading files
3. **Read critical files completely** - don't skim security-sensitive code
4. **Cross-reference findings** - check if issues appear in multiple places
5. **Verify assumptions** - test your theories by reading related code
6. **Be thorough** - better to report a non-issue than miss a vulnerability
7. **Save incrementally** - update the report as you find issues

## Output Requirements

- Report MUST be saved to `docs/SECURITY_AUDIT_REPORT.md`
- Every finding MUST have file:line reference
- Every finding MUST have severity classification
- Every finding MUST have remediation recommendation
- Report MUST include executive summary
- Report MUST include pre-launch checklist
```

---

## Agent Launch Command

To launch the security audit using Claude Code's Task tool with the security-auditor agent:

```
Launch a comprehensive security audit of PodForger. Use the security-auditor agent type to analyze the entire codebase for vulnerabilities across authentication, API security, payments, data protection, LLM security, frontend, and infrastructure. Save the detailed report to docs/SECURITY_AUDIT_REPORT.md with severity classifications (CRITICAL/HIGH/MEDIUM/LOW), code evidence, and remediation recommendations for each finding.
```

---

## Post-Audit Actions

After the audit completes:

1. **Review the report** at `docs/SECURITY_AUDIT_REPORT.md`

2. **Create fix prompts** using the templates at:
   - `docs/prompts/Security_Critical_Issues_Fix.md`
   - `docs/prompts/Security_High_Issues_Fix.md`
   - `docs/prompts/Security_Medium_Issues_Fix.md`

3. **Prioritize fixes**:
   - CRITICAL: Fix immediately (blocks launch)
   - HIGH: Fix before launch
   - MEDIUM: Fix within 2 weeks of launch
   - LOW: Add to backlog

4. **Re-audit after fixes**: Run a focused audit on fixed areas

5. **Update roadmap**: Mark security tasks as complete in `docs/project_roadmap.md`

---

## Scheduling Regular Audits

For ongoing security:

| Audit Type | Frequency | Scope |
|------------|-----------|-------|
| Full audit | Quarterly | All domains |
| Focused audit | After major features | Changed components |
| Dependency audit | Monthly | npm audit, pip-audit |
| Penetration test | Annually | External professional |

---

**Document Version**: 1.0
**Created**: 2025-12-30
**Author**: Claude Code
**Status**: Ready for use
