---
name: backend-architecture
description: Design scalable backend APIs and microservices architectures. Use when asked to design APIs, create service boundaries, plan microservices, or architect backend systems (e.g., "design the API for X", "how should we structure the backend?", "create a REST API", "design a microservice for Y").
---

# Backend Architecture

Design scalable, maintainable backend systems with clear service boundaries and robust APIs.

## Architecture Principles

### Service Design
- Single responsibility per service
- Clear bounded contexts
- Explicit contracts between services
- Failure isolation

### API Design
- Resource-oriented (REST) or operation-oriented (RPC)
- Consistent naming conventions
- Versioning strategy
- Error handling standards

## API Design Patterns

### REST Resource Design

```
# Resource Hierarchy
/users
/users/{id}
/users/{id}/podcasts
/users/{id}/podcasts/{podcast_id}/episodes

# Standard Operations
GET    /resources      → List (paginated)
POST   /resources      → Create
GET    /resources/{id} → Read
PUT    /resources/{id} → Update (full)
PATCH  /resources/{id} → Update (partial)
DELETE /resources/{id} → Delete
```

### Request/Response Standards

```python
# Success Response
{
    "data": {...},
    "meta": {"page": 1, "total": 100}
}

# Error Response
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Human readable message",
        "details": [{"field": "email", "issue": "invalid format"}]
    }
}
```

## Service Layer Architecture

```
┌─────────────────────────────────────────┐
│              API Layer                   │
│  (Controllers/Routes - HTTP concerns)    │
├─────────────────────────────────────────┤
│            Service Layer                 │
│  (Business logic - orchestration)        │
├─────────────────────────────────────────┤
│           Repository Layer               │
│  (Data access - persistence concerns)    │
├─────────────────────────────────────────┤
│              Database                    │
└─────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Responsibilities | Should NOT |
|-------|-----------------|------------|
| API | HTTP handling, validation, auth | Business logic |
| Service | Business rules, orchestration | Database queries |
| Repository | Data access, queries | Business logic |

## Microservice Boundaries

### Decomposition Criteria
- Business capability alignment
- Data ownership clarity
- Team ownership
- Change frequency
- Scaling requirements

### Communication Patterns

| Pattern | Use When | Example |
|---------|----------|---------|
| Sync REST | Real-time needed | User lookup |
| Async Events | Fire-and-forget | Notification sent |
| Saga | Distributed transaction | Order processing |
| CQRS | Read/write asymmetry | Reporting |

## Resilience Patterns

### Circuit Breaker
```
States: CLOSED → OPEN → HALF_OPEN → CLOSED
- Track failure rate
- Open circuit at threshold
- Allow test requests in half-open
- Close on success
```

### Retry with Backoff
```
Attempt 1: immediate
Attempt 2: wait 1s
Attempt 3: wait 2s
Attempt 4: wait 4s
Max: 3 retries, 30s total
```

### Timeout Strategy
- Connect timeout: 5s
- Read timeout: 30s
- Total timeout: 60s

## API Versioning

```
# URL versioning (recommended)
/api/v1/users
/api/v2/users

# Header versioning
Accept: application/vnd.api+json;version=1
```

## Output Format

```markdown
## Backend Architecture: [Feature Name]

### API Endpoints
| Method | Path | Purpose | Auth |
|--------|------|---------|------|
| POST | /api/v1/episodes | Create episode | Required |
| GET | /api/v1/episodes/{id} | Get episode | Optional |

### Service Components
- **EpisodeService**: Episode lifecycle management
- **TTSService**: Audio generation coordination
- **StorageService**: File storage abstraction

### Data Flow
1. API receives request → validates
2. Service layer processes → applies business rules
3. Repository persists → handles transactions
4. Events emitted → async processing

### Inter-Service Communication
- Episode → TTS: Async queue (episode.generate event)
- Episode → Storage: Sync REST (upload audio)
- Episode → Notification: Async event (episode.completed)
```

## Anti-Patterns

- **Don't bypass layers**: API should not call repository directly
- **Don't share databases**: Each service owns its data
- **Don't create chatty APIs**: Batch operations where possible
- **Don't ignore failures**: Design for partial failures
