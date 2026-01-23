# Contract-First Development

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: AI Agents (primary), Human Developers (reference)

---

## Overview

Contract-First Development is a methodology where API contracts and database schemas are designed and approved BEFORE any implementation begins. This ensures frontend and backend teams can work in parallel, reduces integration issues, and provides a single source of truth.

## Why This Matters

Implementation-first approaches cause problems:
- **Integration failures** when frontend and backend make different assumptions
- **Wasted effort** when implementations don't match expectations
- **Breaking changes** that cascade through the system
- **Documentation drift** when code and docs diverge

Contract-first addresses this by establishing agreements before code is written.

---

## The Three Contracts

Every feature that touches the full stack requires three contracts:

### 1. API Contract (OpenAPI)

Defines the interface between frontend and backend.

**Contents**:
- Endpoint paths and methods
- Request body schemas
- Response schemas
- Error response formats
- Authentication requirements

### 2. Database Contract (db_datamodel.md)

Defines the data storage schema.

**Contents**:
- Table definitions
- Column types and constraints
- Relationships and foreign keys
- Indexes
- Migration requirements

### 3. Type Contract (Generated Types)

Ensures type safety across boundaries.

**Generated From**:
- OpenAPI → TypeScript types (frontend)
- OpenAPI → Pydantic models (backend)
- SQLAlchemy models → Database schema

---

## Contract Workflow

```
Requirements
    ↓
Design Phase
    ├── Draft OpenAPI specification
    ├── Draft database schema in db_datamodel.md
    └── Create design document (DD-XXX)
    ↓
Human Review & Approval
    ↓
Contract Validation
    ├── Validate OpenAPI syntax
    ├── Generate TypeScript types
    ├── Generate Pydantic models
    └── Verify db_datamodel.md matches migration
    ↓
Implementation (parallel)
    ├── Backend: Implement API per contract
    └── Frontend: Implement UI per contract
    ↓
Integration Testing
```

---

## OpenAPI Contract Specification

### File Location

```
backend/openapi/
├── openapi.yaml          # Main specification
└── components/
    ├── schemas/          # Reusable schemas
    ├── responses/        # Reusable responses
    └── parameters/       # Reusable parameters
```

### Contract Template

```yaml
openapi: 3.1.0
info:
  title: Feature Name API
  version: 1.0.0
  description: |
    API contract for [Feature Name].

    Design Document: DD-XXX-feature-name.md
    Created: YYYY-MM-DD
    Author: [Name]

paths:
  /api/v1/resource:
    get:
      operationId: listResources
      summary: List all resources
      description: |
        Returns a paginated list of resources.

        **Authorization**: Requires authenticated user.
        **Rate Limit**: 100 requests/minute
      tags:
        - Resources
      security:
        - bearerAuth: []
      parameters:
        - $ref: '#/components/parameters/PageParam'
        - $ref: '#/components/parameters/LimitParam'
      responses:
        '200':
          description: Successful response
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ResourceList'
        '401':
          $ref: '#/components/responses/Unauthorized'
        '500':
          $ref: '#/components/responses/InternalError'

    post:
      operationId: createResource
      summary: Create a new resource
      description: |
        Creates a new resource with the provided data.

        **Authorization**: Requires authenticated user.
        **Validation**: Name must be unique per user.
      tags:
        - Resources
      security:
        - bearerAuth: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ResourceCreate'
      responses:
        '201':
          description: Resource created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Resource'
        '400':
          $ref: '#/components/responses/ValidationError'
        '401':
          $ref: '#/components/responses/Unauthorized'
        '409':
          description: Resource already exists
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Error'

components:
  schemas:
    Resource:
      type: object
      required:
        - id
        - name
        - created_at
      properties:
        id:
          type: integer
          description: Unique identifier
          example: 1
        name:
          type: string
          description: Resource name
          minLength: 1
          maxLength: 255
          example: "My Resource"
        description:
          type: string
          nullable: true
          description: Optional description
        created_at:
          type: string
          format: date-time
          description: Creation timestamp
        updated_at:
          type: string
          format: date-time
          description: Last update timestamp

    ResourceCreate:
      type: object
      required:
        - name
      properties:
        name:
          type: string
          minLength: 1
          maxLength: 255
        description:
          type: string
          nullable: true

    ResourceList:
      type: object
      required:
        - items
        - total
        - page
        - limit
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/Resource'
        total:
          type: integer
          description: Total number of resources
        page:
          type: integer
          description: Current page number
        limit:
          type: integer
          description: Items per page

    Error:
      type: object
      required:
        - detail
      properties:
        detail:
          type: string
          description: Error message

  parameters:
    PageParam:
      name: page
      in: query
      schema:
        type: integer
        minimum: 1
        default: 1
      description: Page number

    LimitParam:
      name: limit
      in: query
      schema:
        type: integer
        minimum: 1
        maximum: 100
        default: 20
      description: Items per page

  responses:
    Unauthorized:
      description: Authentication required
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/Error'

    ValidationError:
      description: Validation failed
      content:
        application/json:
          schema:
            type: object
            properties:
              detail:
                type: array
                items:
                  type: object
                  properties:
                    loc:
                      type: array
                      items:
                        type: string
                    msg:
                      type: string
                    type:
                      type: string

    InternalError:
      description: Internal server error
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/Error'

  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
```

### OpenAPI Best Practices

1. **Use operationId**: Every endpoint needs a unique operationId for code generation
2. **Document thoroughly**: Include authorization, rate limits, validation rules
3. **Use components**: Reuse schemas, responses, parameters
4. **Include examples**: Help frontend developers understand expected data
5. **Define all responses**: Include error responses, not just success

---

## Database Contract (db_datamodel.md)

### Update Protocol

**Rule**: `db_datamodel.md` must be updated in the SAME commit as the migration.

### Documentation Format

```markdown
## Table: resources

[Description of what this table stores]

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| id | SERIAL | NO | auto | Primary key |
| user_id | INTEGER | NO | - | Owner (FK → users) |
| name | VARCHAR(255) | NO | - | Resource name |
| description | TEXT | YES | NULL | Optional description |
| created_at | TIMESTAMP | NO | NOW() | Creation timestamp |
| updated_at | TIMESTAMP | NO | NOW() | Last update timestamp |

**Primary Key**: id

**Foreign Keys**:
- `user_id` → `users.id` (ON DELETE CASCADE)

**Indexes**:
- `ix_resources_user_id` on `user_id`
- `ix_resources_name` on `name`

**Constraints**:
- `uq_resources_user_name` UNIQUE (user_id, name)

**Referenced By**:
- `resource_items.resource_id` → `resources.id`
```

### Verification Checklist

Before implementation:
- [ ] Table count updated in header
- [ ] All columns documented
- [ ] Foreign keys documented
- [ ] Indexes documented
- [ ] Constraints documented
- [ ] Relationships documented
- [ ] Migration SQL matches documentation

---

## Type Generation

### TypeScript Generation (Frontend)

**Tool**: openapi-typescript or similar

```bash
# Generate types from OpenAPI
npx openapi-typescript backend/openapi/openapi.yaml -o frontend/src/types/api.generated.ts
```

**Generated Output**:
```typescript
// frontend/src/types/api.generated.ts
// AUTO-GENERATED - DO NOT EDIT

export interface Resource {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface ResourceCreate {
  name: string;
  description?: string | null;
}

export interface ResourceList {
  items: Resource[];
  total: number;
  page: number;
  limit: number;
}
```

**Usage**:
```typescript
import { Resource, ResourceCreate, ResourceList } from '@/types/api.generated';

// Type-safe API calls
const createResource = async (data: ResourceCreate): Promise<Resource> => {
  const response = await api.post<Resource>('/api/v1/resources', data);
  return response.data;
};
```

### Pydantic Generation (Backend)

**Option 1**: Manual Pydantic models matching OpenAPI

```python
# backend/app/schemas/resource.py
from pydantic import BaseModel, Field
from datetime import datetime

class ResourceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None

class ResourceCreate(ResourceBase):
    pass

class ResourceResponse(ResourceBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ResourceListResponse(BaseModel):
    items: list[ResourceResponse]
    total: int
    page: int
    limit: int
```

**Option 2**: datamodel-code-generator

```bash
# Generate Pydantic models from OpenAPI
datamodel-codegen --input openapi.yaml --output schemas.py
```

---

## Contract Validation

### Pre-Implementation Checks

```bash
# 1. Validate OpenAPI syntax
npx @redocly/cli lint openapi.yaml

# 2. Generate and verify TypeScript types
npx openapi-typescript openapi.yaml -o types.generated.ts
tsc --noEmit types.generated.ts

# 3. Verify Pydantic models match
python -c "from app.schemas.resource import *; print('Schemas valid')"

# 4. Verify migration matches db_datamodel.md
# (Manual check or custom script)
```

### Automated Validation Script

```python
#!/usr/bin/env python
"""validate_contracts.py - Verify all contracts are in sync."""

import yaml
import re
from pathlib import Path

def validate_openapi():
    """Validate OpenAPI specification syntax."""
    openapi_path = Path("backend/openapi/openapi.yaml")
    if not openapi_path.exists():
        return False, "OpenAPI spec not found"

    try:
        with open(openapi_path) as f:
            spec = yaml.safe_load(f)

        required_fields = ["openapi", "info", "paths"]
        for field in required_fields:
            if field not in spec:
                return False, f"Missing required field: {field}"

        return True, "OpenAPI valid"
    except Exception as e:
        return False, f"OpenAPI parse error: {e}"

def validate_db_datamodel():
    """Verify db_datamodel.md has required sections."""
    datamodel_path = Path("docs/db_datamodel.md")
    if not datamodel_path.exists():
        return False, "db_datamodel.md not found"

    content = datamodel_path.read_text()

    # Check for table count
    if not re.search(r"\*\*Tables\*\*:\s*\d+", content):
        return False, "Missing table count"

    return True, "db_datamodel.md valid"

def main():
    results = []

    valid, msg = validate_openapi()
    results.append(("OpenAPI", valid, msg))

    valid, msg = validate_db_datamodel()
    results.append(("db_datamodel", valid, msg))

    print("\n=== Contract Validation ===\n")
    all_valid = True
    for name, valid, msg in results:
        status = "✅" if valid else "❌"
        print(f"{status} {name}: {msg}")
        if not valid:
            all_valid = False

    return 0 if all_valid else 1

if __name__ == "__main__":
    exit(main())
```

---

## Implementation Rules

### Backend Implementation

```python
# backend/app/api/v1/resources.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.resource import ResourceCreate, ResourceResponse, ResourceListResponse
from app.services.resource_service import ResourceService

router = APIRouter(prefix="/resources", tags=["Resources"])

@router.get("", response_model=ResourceListResponse)
async def list_resources(
    page: int = 1,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
) -> ResourceListResponse:
    """
    List all resources.

    Contract: GET /api/v1/resources (openapi.yaml)
    """
    service = ResourceService(db)
    return await service.list_resources(
        user_id=current_user.id,
        page=page,
        limit=limit
    )

@router.post("", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED)
async def create_resource(
    data: ResourceCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
) -> ResourceResponse:
    """
    Create a new resource.

    Contract: POST /api/v1/resources (openapi.yaml)
    """
    service = ResourceService(db)
    return await service.create_resource(
        user_id=current_user.id,
        data=data
    )
```

### Frontend Implementation

```typescript
// frontend/lib/api/resources.ts
import { Resource, ResourceCreate, ResourceList } from '@/types/api.generated';
import { apiClient } from './client';

/**
 * List all resources.
 * Contract: GET /api/v1/resources (openapi.yaml)
 */
export async function listResources(
  page: number = 1,
  limit: number = 20
): Promise<ResourceList> {
  const response = await apiClient.get<ResourceList>('/api/v1/resources', {
    params: { page, limit }
  });
  return response.data;
}

/**
 * Create a new resource.
 * Contract: POST /api/v1/resources (openapi.yaml)
 */
export async function createResource(data: ResourceCreate): Promise<Resource> {
  const response = await apiClient.post<Resource>('/api/v1/resources', data);
  return response.data;
}
```

```typescript
// frontend/lib/hooks/useResources.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { listResources, createResource } from '@/lib/api/resources';
import { ResourceCreate } from '@/types/api.generated';

export function useResources(page: number = 1, limit: number = 20) {
  return useQuery({
    queryKey: ['resources', page, limit],
    queryFn: () => listResources(page, limit),
  });
}

export function useCreateResource() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ResourceCreate) => createResource(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resources'] });
    },
  });
}
```

---

## Contract Change Protocol

When contracts need to change after approval:

### Minor Changes (Non-Breaking)

- Adding optional fields
- Adding new endpoints
- Relaxing constraints

**Process**:
1. Update OpenAPI/db_datamodel.md
2. Regenerate types
3. Implement changes
4. Note in PR: "Contract updated: [description]"

### Major Changes (Breaking)

- Removing fields
- Changing field types
- Tightening constraints

**Process**:
1. Document breaking change in design document
2. Get human approval for contract change
3. Plan migration path for existing data/clients
4. Implement with backwards compatibility period if needed
5. PR requires explicit "Breaking Change" label

---

## References

- [11-DATABASE_MANAGEMENT.md](../process/11-DATABASE_MANAGEMENT.md) - Database practices
- [OpenAPI Specification](https://spec.openapis.org/oas/latest.html)
- [Pydantic V2 Documentation](https://docs.pydantic.dev/)

---

**Document End**
