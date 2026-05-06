---
name: feature-architecture-design
description: Design feature architectures by analyzing existing codebase patterns and providing implementation blueprints. Use when asked to architect a new feature, design component structure, plan feature implementation with specific files, or create technical designs (e.g., "architect the notification system", "design the file structure for X", "create a blueprint for Y feature").
---

# Feature Architecture Design

Design feature architectures that align with existing patterns and provide actionable implementation blueprints.

## Architecture Process

### 1. Pattern Discovery
- Analyze similar existing features
- Identify naming conventions
- Document file organization patterns
- Note dependency injection approaches

### 2. Component Design
- Define required components
- Specify interfaces/contracts
- Design data flow
- Plan state management

### 3. Blueprint Creation
- List all files to create/modify
- Define component relationships
- Specify build sequence
- Document integration points

## Blueprint Structure

```markdown
## Feature: [Name]

### Components
| Component | Type | Location | Purpose |
|-----------|------|----------|---------|
| UserService | Service | backend/app/services/ | Business logic |
| UserSchema | Schema | backend/app/schemas/ | Validation |
| UserAPI | Endpoint | backend/app/api/v1/ | HTTP interface |

### File Manifest
**Create:**
- `backend/app/services/user_service.py`
- `backend/app/schemas/user.py`
- `backend/app/api/v1/users.py`

**Modify:**
- `backend/app/api/v1/__init__.py` (register router)
- `backend/app/main.py` (if route changes needed)

### Data Flow
1. Request → API endpoint
2. Validate with Pydantic schema
3. Process in service layer
4. Persist via repository
5. Return response

### Build Sequence
1. Database model (if needed)
2. Pydantic schemas
3. Service layer
4. API endpoints
5. Tests
6. Frontend integration
```

## Pattern Alignment

### Backend Patterns
- **Services**: `backend/app/services/{feature}_service.py`
- **Schemas**: `backend/app/schemas/{feature}.py`
- **APIs**: `backend/app/api/v1/{feature}.py`
- **Models**: `backend/app/models/{feature}.py`

### Frontend Patterns
- **Components**: `frontend/components/{feature}/`
- **Hooks**: `frontend/lib/hooks/use{Feature}.ts`
- **API Client**: `frontend/lib/api/{feature}.ts`
- **Pages**: `frontend/app/(dashboard)/{feature}/page.tsx`

## Interface Design

Define contracts between components:

```
Service Interface:
- create_{entity}(data: CreateSchema) -> Entity
- get_{entity}(id: int) -> Entity | None
- update_{entity}(id: int, data: UpdateSchema) -> Entity
- delete_{entity}(id: int) -> bool

API Contract:
- POST /{entities}/ -> 201 Created
- GET /{entities}/{id} -> 200 OK | 404 Not Found
- PUT /{entities}/{id} -> 200 OK | 404 Not Found
- DELETE /{entities}/{id} -> 204 No Content
```

## Dependency Mapping

Document what depends on what:

```
API Endpoint
├── requires: Schema (for validation)
├── requires: Service (for logic)
└── requires: Auth (for protection)

Service
├── requires: Repository/Model (for data)
├── requires: External services (if any)
└── optional: Cache (for performance)
```

## Output Requirements

1. **Complete file list**: Every file to create or modify
2. **Clear interfaces**: Public methods and their signatures
3. **Build order**: Sequence that respects dependencies
4. **Pattern compliance**: Follows existing codebase conventions

## Anti-Patterns

- **Don't invent patterns**: Follow existing codebase conventions
- **Don't skip discovery**: Always analyze similar features first
- **Don't overcomplicate**: Simple designs that can evolve
- **Don't ignore tests**: Include test files in blueprint
