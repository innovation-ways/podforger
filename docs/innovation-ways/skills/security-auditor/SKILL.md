---
name: security-audit-compliance
description: Perform comprehensive security audits with DevSecOps integration, OWASP compliance, and incident response planning. Use when asked to audit security comprehensively, implement DevSecOps, verify compliance, or plan incident response (e.g., "full security audit", "implement DevSecOps", "GDPR compliance check", "incident response plan").
---

# Security Audit & Compliance

Perform comprehensive security audits with compliance verification and DevSecOps integration.

## Audit Framework

### Audit Scope

| Area | Coverage |
|------|----------|
| Application | Code, APIs, authentication, authorization |
| Infrastructure | Servers, containers, networks, cloud |
| Data | Encryption, access, retention, privacy |
| Process | CI/CD, incident response, change management |
| Compliance | OWASP, GDPR, SOC2, HIPAA (as applicable) |

## DevSecOps Integration

### CI/CD Security Pipeline

```yaml
# GitHub Actions security pipeline
name: Security Checks

on: [push, pull_request]

jobs:
  security:
    runs-on: ubuntu-latest
    steps:
      # Dependency scanning
      - name: Dependency Check
        uses: dependency-check/Dependency-Check_Action@main

      # SAST (Static Analysis)
      - name: Run Bandit (Python)
        run: bandit -r backend/ -f json -o bandit-results.json

      # Secret scanning
      - name: Detect Secrets
        uses: trufflesecurity/trufflehog@main

      # Container scanning
      - name: Scan Container
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: 'app:latest'
          severity: 'CRITICAL,HIGH'

      # DAST (Dynamic Analysis) - on staging
      - name: OWASP ZAP Scan
        if: github.ref == 'refs/heads/staging'
        uses: zaproxy/action-full-scan@v0.4.0
```

### Security Gates

| Gate | Check | Fail Criteria |
|------|-------|---------------|
| Pre-commit | Secret detection | Any secrets found |
| Build | Dependency CVEs | Critical or High CVE |
| Test | SAST findings | Critical security issues |
| Deploy | Container scan | Critical vulnerabilities |
| Post-deploy | DAST scan | OWASP Top 10 violations |

## Compliance Frameworks

### OWASP ASVS (Application Security Verification Standard)

```markdown
## Level 1 (Minimum)
- [ ] V1: Architecture, Design, Threat Modeling
- [ ] V2: Authentication (password policy, MFA)
- [ ] V3: Session Management
- [ ] V4: Access Control
- [ ] V5: Validation, Sanitization, Encoding

## Level 2 (Standard)
- [ ] V6: Stored Cryptography
- [ ] V7: Error Handling, Logging
- [ ] V8: Data Protection
- [ ] V9: Communications Security
- [ ] V10: Malicious Code
```

### GDPR Requirements

| Requirement | Implementation |
|-------------|----------------|
| Consent | Explicit opt-in, documented |
| Right to Access | Data export endpoint |
| Right to Erasure | Account deletion, data purge |
| Data Portability | Standard format export |
| Breach Notification | 72-hour process |
| Privacy by Design | Data minimization |

### SOC2 Trust Principles

| Principle | Controls |
|-----------|----------|
| Security | Access control, encryption, monitoring |
| Availability | Uptime SLAs, disaster recovery |
| Processing Integrity | Input validation, output verification |
| Confidentiality | Data classification, encryption |
| Privacy | PII handling, consent management |

## Incident Response Plan

### Response Phases

```markdown
## 1. Detection & Analysis
- [ ] Identify incident scope
- [ ] Classify severity (P1-P4)
- [ ] Notify response team
- [ ] Begin documentation

## 2. Containment
- [ ] Isolate affected systems
- [ ] Preserve evidence
- [ ] Block attack vectors
- [ ] Prevent spread

## 3. Eradication
- [ ] Remove malware/artifacts
- [ ] Patch vulnerabilities
- [ ] Reset compromised credentials
- [ ] Verify clean state

## 4. Recovery
- [ ] Restore from clean backups
- [ ] Validate system integrity
- [ ] Monitor for recurrence
- [ ] Resume normal operations

## 5. Post-Incident
- [ ] Document timeline
- [ ] Root cause analysis
- [ ] Update procedures
- [ ] Report to stakeholders
```

### Severity Classification

| Level | Description | Response Time |
|-------|-------------|---------------|
| P1 Critical | Data breach, system compromise | Immediate |
| P2 High | Active attack, service down | < 1 hour |
| P3 Medium | Vulnerability discovered | < 24 hours |
| P4 Low | Security improvement | < 1 week |

## Audit Output Format

```markdown
## Security Audit Report

**Audit Date**: YYYY-MM-DD
**Scope**: [Application Name]
**Auditor**: [Name]

### Executive Summary
Overall Security Posture: STRONG | ADEQUATE | NEEDS IMPROVEMENT | CRITICAL

Key Findings: X Critical, Y High, Z Medium

### Findings by Category

#### Authentication & Authorization
| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| AUTH-01 | Weak password policy | High | Open |

#### Data Protection
| ID | Finding | Severity | Status |
|----|---------|----------|--------|

### Compliance Status

| Framework | Status | Gap Analysis |
|-----------|--------|--------------|
| OWASP Top 10 | 8/10 | A03, A07 need work |
| GDPR | Compliant | - |
| SOC2 | In Progress | Security principle |

### Recommendations (Prioritized)
1. [Critical] Implement MFA for all admin accounts
2. [High] Add rate limiting to authentication endpoints
3. [Medium] Enable security headers

### Remediation Timeline
| Finding | Owner | Due Date | Status |
|---------|-------|----------|--------|
```

## Anti-Patterns

- **Don't audit once and forget**: Continuous security
- **Don't skip logging**: Audit trails are essential
- **Don't ignore compliance**: Regulations have penalties
- **Don't delay incident response**: Minutes matter
