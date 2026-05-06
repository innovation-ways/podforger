# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |

Older versions do not receive security patches. Please upgrade to the latest release.

## Reporting a Vulnerability

**Do not open a public GitHub issue for security vulnerabilities.** Public disclosure before a fix is available puts users at risk.

Instead, please send a report to:

**info@podforger.com**

Include as much of the following as possible:

- Description of the vulnerability and its potential impact
- Steps to reproduce (proof-of-concept or exploit code if available)
- Affected component (API, frontend, TTS service, auth, etc.)
- Any suggested mitigation

## Response Timeline

| Milestone | Target |
| --------- | ------ |
| Acknowledgement | Within 48 hours |
| Initial assessment | Within 5 business days |
| Fix or mitigation | Within 90 days (critical issues sooner) |
| Public disclosure | Coordinated with reporter |

We will keep you informed of progress throughout the process.

## Scope

**In scope:**

- Authentication and session handling (NextAuth.js, httpOnly cookies)
- API endpoints (`/api/v1/`)
- Prompt injection via user-supplied content
- Data exposure or privilege escalation
- TTS job queue and async processing
- Dependency vulnerabilities with direct exploitability

**Out of scope:**

- Denial-of-service attacks requiring excessive resources
- Social engineering
- Vulnerabilities in third-party services (Ollama, OpenAI, Anthropic) — report those upstream
- Issues in unsupported versions

## Disclosure Policy

We follow **coordinated vulnerability disclosure**. Once a fix is released, we will publish a security advisory crediting the reporter (unless you prefer to remain anonymous).

## Preferred Languages

We accept reports in English and Portuguese.
