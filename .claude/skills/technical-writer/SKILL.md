---
name: technical-documentation
description: Create clear, comprehensive technical documentation tailored to specific audiences. Use when asked to write documentation, create API docs, write user guides, or document technical systems (e.g., "document this API", "write a user guide", "create technical specs", "document this system").
---

# Technical Documentation

Create clear, comprehensive documentation that serves its intended audience effectively.

## Documentation Principles

### Core Principles
- **Audience-first**: Know who you're writing for
- **Task-oriented**: Focus on what users need to do
- **Scannable**: Headers, lists, tables for quick reference
- **Accurate**: Keep synchronized with code
- **Complete**: Cover edge cases and errors

### Audience Analysis

| Audience | Needs | Style |
|----------|-------|-------|
| **Developers** | API details, code examples | Technical, precise |
| **End Users** | How-to guides, tutorials | Step-by-step, visual |
| **Operators** | Runbooks, troubleshooting | Procedural, decision trees |
| **Executives** | Overview, capabilities | High-level, benefits |

## Documentation Types

### API Documentation

```markdown
## Create User

Creates a new user account.

### Endpoint
`POST /api/v1/users`

### Authentication
Required. Bearer token with `users:write` scope.

### Request Body

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| email | string | Yes | Valid email address |
| name | string | Yes | 2-100 characters |
| role | string | No | Default: "user" |

### Example Request
```json
{
  "email": "user@example.com",
  "name": "John Doe",
  "role": "admin"
}
```

### Responses

#### 201 Created
```json
{
  "id": 123,
  "email": "user@example.com",
  "name": "John Doe",
  "created_at": "2024-01-15T10:30:00Z"
}
```

#### 400 Bad Request
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid email format"
  }
}
```

#### 409 Conflict
```json
{
  "error": {
    "code": "DUPLICATE_EMAIL",
    "message": "Email already registered"
  }
}
```
```

### How-To Guide

```markdown
## How to Configure Email Notifications

This guide explains how to set up email notifications for your podcast.

### Prerequisites
- Admin access to your podcast
- Verified email address

### Steps

1. **Navigate to Settings**
   Go to Dashboard → Your Podcast → Settings → Notifications

2. **Enable Email Notifications**
   Toggle "Email Notifications" to ON

3. **Configure Notification Types**
   Select which events trigger emails:
   - [ ] New episode published
   - [ ] Subscriber milestone reached
   - [ ] Weekly analytics summary

4. **Verify Your Email**
   Click "Send Test Email" to confirm delivery

### Troubleshooting

**Not receiving emails?**
- Check spam/junk folder
- Verify email address is correct
- Ensure notifications are enabled

### Next Steps
- [Configure push notifications](#push-notifications)
- [Set up Slack integration](#slack-integration)
```

### Architecture Documentation

```markdown
## System Architecture

### Overview
PodForger is a podcast generation platform using a microservices architecture.

### Components

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend  │────►│   API       │────►│  Database   │
│   (Next.js) │     │  (FastAPI)  │     │ (PostgreSQL)│
└─────────────┘     └──────┬──────┘     └─────────────┘
                          │
                          ▼
                   ┌─────────────┐
                   │ TTS Service │
                   │  (Docker)   │
                   └─────────────┘
```

### Data Flow
1. User creates podcast via frontend
2. API validates and stores configuration
3. Scheduler triggers episode generation
4. TTS service generates audio
5. Audio stored and made available

### Technology Stack
| Component | Technology | Rationale |
|-----------|------------|-----------|
| Frontend | Next.js 15 | SSR, React ecosystem |
| Backend | FastAPI | Async, auto-docs |
| Database | PostgreSQL | ACID, reliability |
```

## Writing Guidelines

### Structure Standards

```markdown
# Document Title

Brief introduction (1-2 sentences).

## Section 1
Content...

### Subsection 1.1
Detailed content...

## Section 2
Content...

## See Also
- [Related Document 1](link)
- [Related Document 2](link)
```

### Code Examples

```markdown
Good code example practices:
1. Complete and runnable
2. Minimal (show only relevant code)
3. Commented where non-obvious
4. Tested and verified working
5. Include expected output
```

### Formatting Guidelines

| Element | Use For |
|---------|---------|
| **Bold** | UI elements, important terms |
| `Code` | Commands, file names, code |
| *Italic* | Emphasis, new terms |
| > Blockquote | Notes, warnings |
| Lists | Steps, options, features |
| Tables | Comparisons, reference data |

## README Template

```markdown
# Project Name

Brief description of what this project does.

## Features
- Feature 1
- Feature 2

## Quick Start

```bash
# Install
npm install project-name

# Configure
cp .env.example .env

# Run
npm start
```

## Documentation
- [API Reference](docs/api.md)
- [Configuration Guide](docs/config.md)
- [Contributing](CONTRIBUTING.md)

## Requirements
- Node.js 18+
- PostgreSQL 15+

## License
MIT
```

## Documentation Quality Checklist

- [ ] Purpose clearly stated
- [ ] Audience identified
- [ ] Prerequisites listed
- [ ] Steps are numbered and clear
- [ ] Code examples are tested
- [ ] Error cases documented
- [ ] Links are valid
- [ ] No jargon without explanation
- [ ] Reviewed for accuracy

## Output Requirements

1. **Appropriate for audience**: Match technical level
2. **Complete**: Cover the full topic
3. **Accurate**: Verify against actual behavior
4. **Maintainable**: Easy to update

## Anti-Patterns

- **Don't assume knowledge**: Define terms
- **Don't skip error cases**: Users hit errors
- **Don't write walls of text**: Use structure
- **Don't let docs rot**: Keep updated with code
