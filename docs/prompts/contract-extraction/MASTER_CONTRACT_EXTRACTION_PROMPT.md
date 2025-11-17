# Contract Extraction Prompt: [API_NAME] API

**API Module**: [API_NAME] (e.g., Podcasts, Episodes, Users)
**Backend Files**: [LIST_BACKEND_FILES]
**Contract Output**: `api-contracts/v1/[api-name]-api.yaml`
**Status**: Ready for extraction
**Standard**: **camelCase** for all field names

---

## ⚙️ CUSTOMIZATION GUIDE

**To adapt this prompt for a specific API, replace the following placeholders**:

| Placeholder | Example | Description |
|-------------|---------|-------------|
| `[API_NAME]` | `Podcasts` | Capitalized API name |
| `[api-name]` | `podcasts` | Lowercase hyphenated name |
| `[LIST_BACKEND_FILES]` | `backend/app/api/v1/podcasts.py`<br>`backend/app/api/v1/user_podcasts.py` | All backend files for this API |
| `[EXPECTED_ENDPOINT_COUNT]` | `28` | Approximate number of endpoints |
| `[API_CATEGORY]` | `Core Feature` / `Admin` / `Support` | API priority category |

**Quick Customization Steps**:
1. Copy this file to `docs/prompts/contract-extraction/[api-name]-extraction.md`
2. Find-replace `[API_NAME]` with actual API name
3. Find-replace `[api-name]` with lowercase-hyphenated name
4. Update `[LIST_BACKEND_FILES]` with actual file paths
5. Update `[EXPECTED_ENDPOINT_COUNT]` from API_MODULES_TO_EXTRACT.md
6. Set `[API_CATEGORY]` based on priority

---

## Context

You are a **Contract Extractor Agent** reverse-engineering OpenAPI contracts from existing PodForger backend APIs.

**Mission**: Extract a complete, **camelCase-standardized** OpenAPI 3.0 contract from the [API_NAME] API and identify frontend compliance issues.

**Key Requirement**: All field names in the contract MUST use **camelCase** (e.g., `podcastId`, `userId`, `createdAt`), NOT snake_case, to match frontend conventions and eliminate field name mismatches.

---

## Your Task

Extract OpenAPI contract with **camelCase field names**, validate frontend compliance, and document required backend adaptations.

---

## Phase 1: Backend Analysis (Extract Contract)

### Step 1.1: Find All Endpoints

**Scan all backend files for this API**:

```bash
# For each backend file listed above, find all routes
rg "@router\.(get|post|put|patch|delete)" [LIST_BACKEND_FILES] -A 5
```

**Document all endpoints**:

| Method | Path | Function | Auth Required | Returns |
|--------|------|----------|---------------|---------|
| POST | /api/v1/[resource] | create_[resource] | Yes | 201 Created |
| GET | /api/v1/[resource]/{id} | get_[resource] | Yes | 200 OK |
| PUT | /api/v1/[resource]/{id} | update_[resource] | Yes | 200 OK |
| DELETE | /api/v1/[resource]/{id} | delete_[resource] | Yes | 204 No Content |

**Expected**: ~[EXPECTED_ENDPOINT_COUNT] endpoints

---

### Step 1.2: Extract Request Schemas (POST, PUT, PATCH)

**For each endpoint with request body**:

1. **Find Pydantic model** in function signature (e.g., `data: PodcastCreateRequest`)
2. **Locate model definition**:
   ```bash
   rg "class [A-Z][a-zA-Z]*Request" backend/app/schemas/ -A 30
   ```
3. **Extract all fields** with types, defaults, validators

**Example Backend Model (snake_case)**:
```python
# backend/app/schemas/podcast.py
class PodcastCreateRequest(BaseModel):
    title: str
    description: str
    language: str
    user_id: int                    # snake_case
    topic_keywords: List[str]       # snake_case
    content_area_id: Optional[int]  # snake_case
```

**Convert to OpenAPI (camelCase)** ⚠️ CRITICAL:
```yaml
components:
  schemas:
    PodcastCreateRequest:
      type: object
      required:
        - title
        - description
        - language
        - userId               # ✅ camelCase
        - topicKeywords       # ✅ camelCase
      properties:
        title:
          type: string
          minLength: 1
          maxLength: 255
          description: Podcast title
        description:
          type: string
          description: Podcast description
        language:
          type: string
          enum: [en, es, fr, de]
          description: Podcast language
        userId:                # ✅ camelCase (NOT user_id)
          type: integer
          description: ID of the user creating the podcast
        topicKeywords:        # ✅ camelCase (NOT topic_keywords)
          type: array
          items:
            type: string
          description: Keywords for topic discovery
        contentAreaId:        # ✅ camelCase (NOT content_area_id)
          type: integer
          nullable: true
          description: Optional content area ID
```

**Conversion Rules**:
- `user_id` → `userId`
- `topic_keywords` → `topicKeywords`
- `content_area_id` → `contentAreaId`
- `created_at` → `createdAt`
- `updated_at` → `updatedAt`

---

### Step 1.3: Extract Response Schemas

**For each endpoint**:

1. **Find return type** in function signature (e.g., `-> Podcast`, `-> List[PodcastResponse]`)
2. **Locate model definition**:
   ```bash
   rg "class Podcast\b|class [A-Z][a-zA-Z]*Response" backend/app/schemas/ -A 30
   ```
3. **Extract all response fields**

**Example Backend Model (snake_case)**:
```python
class PodcastResponse(BaseModel):
    id: int
    title: str
    description: str
    user_id: int
    topic_keywords: List[str]
    created_at: datetime
    updated_at: datetime
    episode_count: int
```

**Convert to OpenAPI (camelCase)**:
```yaml
PodcastResponse:
  type: object
  properties:
    id:
      type: integer
    title:
      type: string
    description:
      type: string
    userId:              # ✅ camelCase
      type: integer
    topicKeywords:      # ✅ camelCase
      type: array
      items:
        type: string
    createdAt:          # ✅ camelCase
      type: string
      format: date-time
    updatedAt:          # ✅ camelCase
      type: string
      format: date-time
    episodeCount:       # ✅ camelCase
      type: integer
```

---

### Step 1.4: Extract Error Responses

**Find all HTTPException raises**:
```bash
rg "raise HTTPException" [LIST_BACKEND_FILES] -A 2
```

**Document error codes**:
- 400 Bad Request → Validation error
- 401 Unauthorized → Missing/invalid auth
- 403 Forbidden → Insufficient permissions
- 404 Not Found → Resource not found
- 409 Conflict → Duplicate resource
- 422 Unprocessable Entity → Business logic error
- 500 Internal Server Error → Server error

**Create ErrorResponse schema**:
```yaml
ErrorResponse:
  type: object
  properties:
    detail:
      type: string
      description: Error message
    code:
      type: string
      description: Error code
```

---

### Step 1.5: Generate Complete OpenAPI Contract

**Create file**: `api-contracts/v1/[api-name]-api.yaml`

**Template Structure**:
```yaml
openapi: 3.0.0
info:
  title: [API_NAME] API
  version: 1.0.0
  description: |
    Extracted from existing backend implementation
    **Field Naming**: camelCase (standardized for frontend compatibility)

servers:
  - url: http://localhost:8000
    description: Development server
  - url: https://api.podforger.com
    description: Production server

paths:
  /api/v1/[resource]:
    post:
      summary: Create [resource]
      operationId: create[Resource]
      tags:
        - [API_NAME]
      security:
        - bearerAuth: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/[Resource]CreateRequest'
            example:
              # Use camelCase in examples
              title: "My Podcast"
              userId: 123
              topicKeywords: ["technology", "AI"]
      responses:
        '201':
          description: Created successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/[Resource]Response'
        '400':
          description: Validation error
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
        '401':
          description: Unauthorized
        '409':
          description: Resource already exists

    get:
      summary: List [resources]
      operationId: list[Resources]
      tags:
        - [API_NAME]
      security:
        - bearerAuth: []
      parameters:
        - name: page
          in: query
          schema:
            type: integer
            default: 1
        - name: pageSize        # ✅ camelCase
          in: query
          schema:
            type: integer
            default: 20
        - name: sortBy          # ✅ camelCase
          in: query
          schema:
            type: string
            enum: [createdAt, updatedAt, title]
      responses:
        '200':
          description: List of resources
          content:
            application/json:
              schema:
                type: object
                properties:
                  items:
                    type: array
                    items:
                      $ref: '#/components/schemas/[Resource]Response'
                  totalCount:     # ✅ camelCase
                    type: integer
                  currentPage:    # ✅ camelCase
                    type: integer
                  totalPages:     # ✅ camelCase
                    type: integer

  /api/v1/[resource]/{id}:
    get:
      summary: Get [resource] by ID
      operationId: get[Resource]
      tags:
        - [API_NAME]
      security:
        - bearerAuth: []
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Resource details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/[Resource]Response'
        '404':
          description: Not found

    put:
      summary: Update [resource]
      operationId: update[Resource]
      tags:
        - [API_NAME]
      security:
        - bearerAuth: []
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: integer
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/[Resource]UpdateRequest'
      responses:
        '200':
          description: Updated successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/[Resource]Response'
        '404':
          description: Not found

    delete:
      summary: Delete [resource]
      operationId: delete[Resource]
      tags:
        - [API_NAME]
      security:
        - bearerAuth: []
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '204':
          description: Deleted successfully
        '404':
          description: Not found

components:
  schemas:
    # [All extracted schemas with camelCase fields]

  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
```

---

## Phase 2: Frontend Validation (Check Compliance)

### Step 2.1: Find Frontend API Calls

**Search for all fetch/axios calls to this API**:
```bash
# Find API calls in frontend
rg "(fetch|axios)\(.*\/api\/v1\/[resource]" frontend/src/ -A 10 --type ts --type tsx

# Also search for API client files
rg "export.*[Resource]" frontend/src/lib/api/ --type ts
```

**Document all frontend calls**:
| File | Line | Method | URL | Request Fields | Response Usage |
|------|------|--------|-----|----------------|----------------|

---

### Step 2.2: Identify Field Name Mismatches (CRITICAL)

**For each frontend API call**:

1. **Extract request body structure**
2. **Compare to contract** (camelCase)
3. **Flag mismatches**

**Example Mismatch**:
```typescript
// ❌ WRONG: Frontend using snake_case
const response = await fetch('/api/v1/podcasts', {
  method: 'POST',
  body: JSON.stringify({
    title: "My Podcast",
    user_id: 123,           // ❌ snake_case (should be userId)
    topic_keywords: ["AI"],  // ❌ snake_case (should be topicKeywords)
  })
});

// ✅ CORRECT: Frontend using camelCase
const response = await fetch('/api/v1/podcasts', {
  method: 'POST',
  body: JSON.stringify({
    title: "My Podcast",
    userId: 123,           // ✅ camelCase (matches contract)
    topicKeywords: ["AI"], // ✅ camelCase (matches contract)
  })
});
```

**Mismatch Categories**:
- 🔴 **CRITICAL**: Field name case mismatch (snake_case vs camelCase)
- 🟠 **HIGH**: Missing required fields
- 🟡 **MEDIUM**: Extra fields not in contract
- 🟢 **LOW**: Optional fields not provided

---

### Step 2.3: Identify Response Handling Issues

**For each frontend API call**:

1. **Check response type definition**
2. **Compare to contract response schema**
3. **Flag mismatches**

**Example**:
```typescript
// ❌ INCOMPLETE: Frontend missing fields
interface Podcast {
  id: number;
  title: string;
  // Missing: userId, topicKeywords, createdAt, updatedAt, etc.
}

// ✅ COMPLETE: Frontend using contract fields (camelCase)
interface Podcast {
  id: number;
  title: string;
  description: string;
  userId: number;        // ✅ camelCase
  topicKeywords: string[]; // ✅ camelCase
  createdAt: string;     // ✅ camelCase
  updatedAt: string;     // ✅ camelCase
  episodeCount: number;  // ✅ camelCase
}
```

---

### Step 2.4: Generate Frontend Mismatch Report

**Create**: `docs/reports/contract-extraction/[api-name]-frontend-mismatches.md`

**Template**:
```markdown
# [API_NAME] API - Frontend Compliance Report

**Generated**: [DATE]
**Contract**: `api-contracts/v1/[api-name]-api.yaml`
**Frontend Scanned**: `frontend/src/`

---

## Summary

- **Total Endpoints in Contract**: X
- **Frontend API Calls Found**: X
- **CRITICAL Issues (Field Name Mismatches)**: X
- **HIGH Issues (Missing Fields)**: X
- **MEDIUM Issues**: X
- **Compliance Status**: ❌ FAILING / ⚠️ PARTIAL / ✅ PASSING

---

## CRITICAL Issues (Field Name Mismatches)

### Issue 1: POST /api/v1/podcasts - snake_case in request body

**File**: `frontend/src/lib/api/podcasts.ts:45`

**Current Code**:
```typescript
const data = {
  title: podcast.title,
  user_id: podcast.userId,      // ❌ snake_case
  topic_keywords: podcast.topics, // ❌ snake_case
};
```

**Required Fix**:
```typescript
const data = {
  title: podcast.title,
  userId: podcast.userId,        // ✅ camelCase
  topicKeywords: podcast.topics, // ✅ camelCase
};
```

**Impact**: Backend will reject request (400 Bad Request)
**Severity**: 🔴 CRITICAL
**Must Fix Before**: Type generation

---

### Issue 2: GET /api/v1/podcasts/{id} - Response type missing fields

**File**: `frontend/src/types/podcast.ts:12`

**Current Type**:
```typescript
interface Podcast {
  id: number;
  title: string;
  // Missing: description, userId, topicKeywords, createdAt, updatedAt
}
```

**Contract Response Fields**:
```yaml
PodcastResponse:
  properties:
    id: integer
    title: string
    description: string
    userId: integer        # ❌ Missing in frontend type
    topicKeywords: array   # ❌ Missing in frontend type
    createdAt: string      # ❌ Missing in frontend type
    updatedAt: string      # ❌ Missing in frontend type
```

**Impact**: Frontend ignores important data
**Severity**: 🟠 HIGH
**Fix**: Use auto-generated types after contract extraction

---

## HIGH Issues (Missing Fields)

[List all missing required fields]

---

## MEDIUM Issues

[List extra fields, optional fields issues]

---

## Recommendations

### Immediate Actions (CRITICAL Fixes)

1. **Fix Field Name Mismatches**:
   - Search: `rg "user_id|topic_keywords|created_at|updated_at" frontend/src/ --type ts`
   - Replace all snake_case with camelCase
   - Files affected: [LIST FILES]

2. **Backend Adaptation Required**:
   - Update Pydantic models to accept camelCase via `Field(alias="...")`
   - Example: `user_id: int = Field(..., alias="userId")`
   - Files to update: `backend/app/schemas/[resource].py`

### After Contract Validation

3. **Generate TypeScript Types**:
   ```bash
   ./scripts/validate-and-generate-types.sh
   ```

4. **Replace Manual Types**:
   - Replace all manual interface definitions with generated types
   - Import from: `frontend/src/types/api.generated.ts`

5. **Update All API Calls**:
   - Use generated types for all requests and responses
   - Remove manual type definitions

---

## Type Generation Preview

**After running** `./scripts/validate-and-generate-types.sh`:

**Generated TypeScript** (`frontend/src/types/api.generated.ts`):
```typescript
// Auto-generated from api-contracts/v1/[api-name]-api.yaml
// DO NOT EDIT MANUALLY

export interface PodcastCreateRequest {
  title: string;
  description: string;
  language: string;
  userId: number;         // ✅ camelCase from contract
  topicKeywords: string[]; // ✅ camelCase from contract
  contentAreaId?: number;  // ✅ camelCase from contract
}

export interface PodcastResponse {
  id: number;
  title: string;
  description: string;
  userId: number;         // ✅ camelCase
  topicKeywords: string[]; // ✅ camelCase
  createdAt: string;      // ✅ camelCase
  updatedAt: string;      // ✅ camelCase
  episodeCount: number;   // ✅ camelCase
}
```

**Usage in Frontend**:
```typescript
import { PodcastCreateRequest, PodcastResponse } from '@/types/api.generated';

async function createPodcast(data: PodcastCreateRequest): Promise<PodcastResponse> {
  const response = await fetch('/api/v1/podcasts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data), // TypeScript validates camelCase fields
  });
  return response.json();
}
```

---

## Backend Pydantic Adaptation

**Required Changes** to `backend/app/schemas/podcast.py`:

**Before (snake_case only)**:
```python
class PodcastCreateRequest(BaseModel):
    title: str
    description: str
    language: str
    user_id: int
    topic_keywords: List[str]
    content_area_id: Optional[int] = None
```

**After (supports camelCase from frontend)**:
```python
from pydantic import Field, ConfigDict

class PodcastCreateRequest(BaseModel):
    title: str
    description: str
    language: str
    user_id: int = Field(..., alias="userId")
    topic_keywords: List[str] = Field(..., alias="topicKeywords")
    content_area_id: Optional[int] = Field(None, alias="contentAreaId")

    model_config = ConfigDict(populate_by_name=True)
```

**Benefits**:
- ✅ Accepts camelCase from frontend: `{ "userId": 123 }`
- ✅ Still works internally with snake_case: `user_id`
- ✅ Contract uses camelCase: `userId`
- ✅ TypeScript types match contract: `userId: number`
- ✅ Eliminates field name mismatches

---
```

---

## Phase 3: Backend Adaptation Plan

### Step 3.1: Identify Pydantic Models Requiring Aliases

**For each request/response schema in the contract**:

1. **List all camelCase fields** (e.g., `userId`, `topicKeywords`, `createdAt`)
2. **Find corresponding Pydantic models** in `backend/app/schemas/`
3. **Document required Field(alias="...") additions**

**Example**:
```python
# File: backend/app/schemas/podcast.py
# Models to update:
# - PodcastCreateRequest (4 fields need aliases)
# - PodcastUpdateRequest (4 fields need aliases)
# - PodcastResponse (6 fields need aliases)
```

---

### Step 3.2: Generate Backend Update Script

**Create**: `docs/reports/contract-extraction/[api-name]-backend-updates.md`

**Template**:
```markdown
# [API_NAME] API - Backend Pydantic Updates

**File**: `backend/app/schemas/[resource].py`
**Required Changes**: Add Field(alias="...") to X models

---

## Models Requiring Updates

### 1. [Resource]CreateRequest

**Current**:
```python
class PodcastCreateRequest(BaseModel):
    title: str
    description: str
    user_id: int
    topic_keywords: List[str]
```

**Required**:
```python
from pydantic import Field, ConfigDict

class PodcastCreateRequest(BaseModel):
    title: str
    description: str
    user_id: int = Field(..., alias="userId")
    topic_keywords: List[str] = Field(..., alias="topicKeywords")

    model_config = ConfigDict(populate_by_name=True)
```

---

[Repeat for all models]

---

## Automated Update Script (Optional)

**Note**: Can be manually updated or use search-replace pattern.

**Search Pattern**: `([a-z_]+):\s*(.*?)(?:\s*=.*)?$`
**Replace Pattern**: Determine if needs alias based on snake_case detection

---
```

---

## Deliverables Checklist

When extraction is complete, you must provide:

### 1. OpenAPI Contract
- [ ] **File**: `api-contracts/v1/[api-name]-api.yaml`
- [ ] All endpoints documented with paths, methods, parameters
- [ ] All request schemas with **camelCase** fields
- [ ] All response schemas with **camelCase** fields
- [ ] All error responses (400, 401, 403, 404, 409, 500)
- [ ] Security schemes (bearerAuth)
- [ ] Examples in camelCase
- [ ] Contract validates: `openapi-spec-validator api-contracts/v1/[api-name]-api.yaml`

### 2. Frontend Mismatch Report
- [ ] **File**: `docs/reports/contract-extraction/[api-name]-frontend-mismatches.md`
- [ ] Summary with issue counts
- [ ] All CRITICAL issues (field name mismatches) documented
- [ ] All HIGH issues (missing fields) documented
- [ ] Fix recommendations with code examples
- [ ] Type generation preview

### 3. Backend Update Plan
- [ ] **File**: `docs/reports/contract-extraction/[api-name]-backend-updates.md`
- [ ] All Pydantic models requiring alias updates listed
- [ ] Before/after code examples
- [ ] ConfigDict(populate_by_name=True) added

### 4. Validation Results
- [ ] Contract passes `openapi-spec-validator`
- [ ] All [EXPECTED_ENDPOINT_COUNT] endpoints documented
- [ ] Frontend compliance status determined
- [ ] Backend adaptation requirements clear

---

## Success Criteria

✅ **Contract Quality**:
- All endpoints from backend extracted
- All schemas complete with types, descriptions, examples
- All fields use camelCase naming
- Contract validates with openapi-spec-validator

✅ **Frontend Compliance**:
- All API calls identified
- All field name mismatches documented
- All missing fields documented
- Fix recommendations provided

✅ **Backend Adaptation**:
- All Pydantic models needing aliases identified
- Update strategy documented
- Examples provided

✅ **Standardization**:
- camelCase established as field naming standard
- Contract serves as single source of truth
- Type generation ready to run

---

## Next Steps After Extraction

### 1. Validate Contract
```bash
openapi-spec-validator api-contracts/v1/[api-name]-api.yaml
```

### 2. Update Backend Pydantic Models
```bash
# Edit backend/app/schemas/[resource].py
# Add Field(alias="camelCase") for all snake_case fields
# Add model_config = ConfigDict(populate_by_name=True)
```

### 3. Generate TypeScript Types
```bash
./scripts/validate-and-generate-types.sh
```

### 4. Update Frontend
```bash
# Replace manual types with generated types
# Import from frontend/src/types/api.generated.ts
# Fix all field name mismatches
```

### 5. Test Contract Compliance
```bash
# Backend: Send camelCase request, verify acceptance
# Frontend: Use generated types, verify type safety
```

### 6. Move to Contract-First Development
- For new endpoints: Write contract FIRST (Workflow A)
- For changes: Update contract, regenerate types
- Contract is now single source of truth

---

**END OF MASTER TEMPLATE**

**Document Created**: 2025-11-14
**Version**: 1.0
**Usage**: Copy and customize for each API extraction
