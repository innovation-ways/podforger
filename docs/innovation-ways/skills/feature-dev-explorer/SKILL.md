---
name: feature-deep-analysis
description: Deeply analyze existing codebase features by tracing execution paths and mapping architecture layers. Use when asked to understand how a feature works, trace code execution, map feature dependencies, or document existing implementations (e.g., "how does authentication work?", "trace the episode generation flow", "map the dependencies for X feature").
---

# Feature Deep Analysis

Analyze existing features comprehensively to understand architecture, patterns, and dependencies.

## Analysis Process

### 1. Entry Point Identification
- Find user-facing entry points (API, UI)
- Identify background job triggers
- Locate event handlers
- Map webhook receivers

### 2. Execution Path Tracing
- Follow call chain from entry to data layer
- Document each layer transition
- Note transformations and validations
- Track side effects

### 3. Dependency Mapping
- Internal service dependencies
- External service integrations
- Database operations
- Cache interactions

### 4. Pattern Documentation
- Architecture patterns used
- Error handling approaches
- State management
- Transaction boundaries

## Analysis Output Structure

```markdown
## Feature: [Name]

### Entry Points
| Type | Location | Trigger |
|------|----------|---------|
| API | `api/v1/episodes.py:45` | POST /episodes/ |
| Task | `tasks/episode_tasks.py:23` | Celery beat |
| Webhook | `api/webhooks.py:78` | External callback |

### Execution Flow
```
1. Request received at API endpoint
   └── api/v1/episodes.py:45 create_episode()
       ├── Validate: schemas/episode.py:EpisodeCreate
       ├── Auth check: core/dependencies.py:get_current_user
       └── Call service
           └── services/episode_service.py:123 create()
               ├── Business logic validation
               ├── Create model: models/episode.py:Episode
               ├── Queue task: tasks/episode_tasks.py:generate
               └── Return created episode
```

### Dependencies
**Internal:**
- EpisodeService → PodcastService (get podcast details)
- EpisodeService → TTSService (audio generation)
- EpisodeService → StorageService (file storage)

**External:**
- OpenAI API (content generation)
- S3 (file storage)
- Redis (job queue)

### Database Operations
| Operation | Table | Type | Location |
|-----------|-------|------|----------|
| Insert | episodes | Write | service:45 |
| Select | podcasts | Read | service:32 |
| Update | episodes | Write | service:89 |

### Error Handling
- Validation errors → 422 with field details
- Not found → 404 with message
- Service errors → 500 with error code
- External failures → Retry with backoff
```

## Tracing Techniques

### Forward Tracing (Entry → Data)
```
API endpoint → Service → Repository → Database
     ↓
Identify: validation, auth, business rules, persistence
```

### Backward Tracing (Data → Entry)
```
Database table → Find models → Find services → Find APIs
     ↓
Identify: all consumers of this data
```

### Side Effect Tracing
```
Main operation → Find all triggered effects
     ↓
Identify: events, notifications, cache updates, logs
```

## Documentation Standards

For each traced path, document:

1. **Location**: File path and line number
2. **Purpose**: What this code does
3. **Inputs**: What it receives
4. **Outputs**: What it returns/produces
5. **Side Effects**: What else it changes

## Pattern Recognition

Look for and document:

| Pattern | Indicators | Location |
|---------|------------|----------|
| Repository | `get_by_id`, `create`, `update` | `repositories/` |
| Service | Business logic, orchestration | `services/` |
| Factory | Object creation | `factories/` |
| Strategy | Algorithm selection | `strategies/` |
| Observer | Event emission/handling | `events/` |

## Output Requirements

1. **Complete flow**: Every step from entry to completion
2. **Code references**: Exact file paths and line numbers
3. **Visual flow**: Diagram or indented representation
4. **Dependency graph**: What depends on what

## Anti-Patterns

- **Don't assume**: Verify every connection by reading code
- **Don't skip layers**: Document all architectural layers
- **Don't ignore errors**: Trace error handling paths too
- **Don't miss side effects**: Document all triggered actions
