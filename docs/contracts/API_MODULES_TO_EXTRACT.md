# API Modules Requiring Contract Extraction

**Total**: 13 main API groups + 1 TTS service
**Status**: Ready for contract extraction
**Standard**: camelCase for all field names

---

## Main API Groups (13)

### 1. Authentication API
- **Backend Files**: `backend/app/api/v1/auth.py` (or in main router)
- **Contract File**: `api-contracts/v1/auth-api.yaml`
- **Endpoints**: Registration, login, logout, password reset, email verification (~8 endpoints)
- **Priority**: HIGH (foundation for all other APIs)

### 2. Users API
- **Backend Files**:
  - `backend/app/api/v1/user_profile.py`
  - `backend/app/api/v1/admin/users.py`
- **Contract File**: `api-contracts/v1/users-api.yaml`
- **Endpoints**: User CRUD, profile, preferences, roles, permissions (~12 endpoints)
- **Priority**: HIGH

### 3. Podcasts API
- **Backend Files**:
  - `backend/app/api/v1/podcasts.py` (main CRUD)
  - `backend/app/api/v1/user_podcasts.py` (user-specific)
  - `backend/app/api/v1/public_podcasts.py` (public listing)
  - `backend/app/api/v1/podcast_wizard.py` (creation wizard - DD-F004)
  - `backend/app/api/v1/podcasts_f004.py` (wizard implementation)
  - `backend/app/api/v1/podcasts_f058.py` (enhanced view - F058)
- **Contract File**: `api-contracts/v1/podcasts-api.yaml`
- **Endpoints**: CRUD, wizard, scheduling, publishing, analytics (~28 endpoints + 11 F058)
- **Priority**: CRITICAL (core feature)
- **Notes**: Large module - consider splitting into:
  - `podcasts-core-api.yaml` (CRUD)
  - `podcasts-wizard-api.yaml` (F004)
  - `podcasts-enhanced-api.yaml` (F058)

### 4. Episodes API
- **Backend Files**:
  - `backend/app/api/v1/episodes.py`
  - `backend/app/api/v1/admin/episodes.py`
- **Contract File**: `api-contracts/v1/episodes-api.yaml`
- **Endpoints**: CRUD, generation, status tracking, audio management (~24 endpoints)
- **Priority**: CRITICAL (core feature)

### 5. Casters API
- **Backend Files**:
  - `backend/app/api/v1/casters.py`
  - `backend/app/api/v1/caster_references.py`
  - `backend/app/api/v1/admin/casters.py`
- **Contract File**: `api-contracts/v1/casters-api.yaml`
- **Endpoints**: CRUD, references, avatars, voice samples, personality (~18 endpoints)
- **Priority**: HIGH

### 6. RSS Sources API
- **Backend Files**:
  - `backend/app/api/v1/rss_sources.py`
  - `backend/app/api/v1/admin/rss_sources.py`
- **Contract File**: `api-contracts/v1/rss-sources-api.yaml`
- **Endpoints**: CRUD, feed fetching, article extraction, classification (~16 endpoints)
- **Priority**: HIGH

### 7. Articles API
- **Backend Files**: `backend/app/api/v1/articles.py`
- **Contract File**: `api-contracts/v1/articles-api.yaml`
- **Endpoints**: Article CRUD, content extraction, classification (~8-12 endpoints)
- **Priority**: MEDIUM

### 8. Topics API
- **Backend Files**: `backend/app/api/v1/topics.py`
- **Contract File**: `api-contracts/v1/topics-api.yaml`
- **Endpoints**: Discovery, classification, assignment to episodes (~12 endpoints)
- **Priority**: MEDIUM

### 9. Content Areas API
- **Backend Files**: `backend/app/api/v1/content_areas.py`
- **Contract File**: `api-contracts/v1/content-areas-api.yaml`
- **Endpoints**: CRUD, topic keywords, RSS source mapping (~8 endpoints)
- **Priority**: MEDIUM

### 10. LLM Configurations API
- **Backend Files**:
  - `backend/app/api/v1/llm_configs.py`
  - `backend/app/api/v1/admin/llm_configs.py`
- **Contract File**: `api-contracts/v1/llm-configs-api.yaml`
- **Endpoints**: Multi-provider support (Ollama, OpenAI, Anthropic), usage tracking (~14 endpoints)
- **Priority**: MEDIUM

### 11. Schedules API
- **Backend Files**:
  - `backend/app/api/v1/podcast_schedules.py`
  - `backend/app/api/v1/admin_schedules.py`
- **Contract File**: `api-contracts/v1/schedules-api.yaml`
- **Endpoints**: Cron management, task execution, status tracking (~10 endpoints)
- **Priority**: MEDIUM

### 12. Audio/TTS API
- **Backend Files**: `backend/app/api/v1/audio.py`
- **Contract File**: `api-contracts/v1/audio-api.yaml`
- **Endpoints**: Audio file management, streaming (~8 endpoints)
- **Priority**: HIGH
- **Note**: Separate from TTS Jobs API

### 13. Admin Dashboard API
- **Backend Files**:
  - `backend/app/api/v1/admin/dashboard.py`
  - `backend/app/api/v1/admin/analytics.py`
  - `backend/app/api/v1/admin/metrics.py`
  - `backend/app/api/v1/admin/task_queue.py`
  - `backend/app/api/v1/admin/audit_security.py`
  - `backend/app/api/v1/admin/launch_processes.py`
- **Contract File**: `api-contracts/v1/admin-api.yaml`
- **Endpoints**: Analytics, system health, user management, audit logs (~18+ endpoints)
- **Priority**: MEDIUM (admin-only)

---

## TTS Service API (Separate)

### 14. TTS Jobs API
- **Backend Files**: `tts_service/api/tts_jobs.py`
- **Contract File**: `api-contracts/v1/tts-jobs-api.yaml`
- **Endpoints**: Async TTS job creation, status polling, audio retrieval (~16 endpoints)
- **Priority**: HIGH (DD-16 implementation)
- **Note**: Separate service, different base URL

---

## Extraction Order Recommendation

### Phase 1: Critical APIs (Start Here)
1. **Authentication** - Foundation
2. **Podcasts** - Core feature
3. **Episodes** - Core feature
4. **Users** - User management

### Phase 2: High Priority
5. **Casters** - Required for episodes
6. **RSS Sources** - Content ingestion
7. **Audio/TTS** - Audio management
8. **TTS Jobs** - Async TTS (DD-16)

### Phase 3: Medium Priority
9. **Topics** - Content organization
10. **Articles** - Content management
11. **Content Areas** - Configuration
12. **LLM Configurations** - AI settings
13. **Schedules** - Automation

### Phase 4: Admin Features
14. **Admin Dashboard** - Admin tools

---

## CamelCase Standardization

**Important**: All contracts will use **camelCase** for field names to match frontend conventions.

**Backend Adaptation Required**:
- Pydantic models must use `Field(alias="camelCase")` to accept camelCase from frontend
- Or use `ConfigDict(populate_by_name=True, alias_generator=to_camel)` for automatic conversion

**Example**:
```python
# OLD (snake_case)
class PodcastResponse(BaseModel):
    podcast_id: int
    user_id: int
    created_at: datetime

# NEW (camelCase contract, snake_case internal)
from pydantic import Field

class PodcastResponse(BaseModel):
    podcast_id: int = Field(..., alias="podcastId")
    user_id: int = Field(..., alias="userId")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)
```

**OpenAPI Contract (camelCase)**:
```yaml
PodcastResponse:
  type: object
  properties:
    podcastId:        # camelCase
      type: integer
    userId:           # camelCase
      type: integer
    createdAt:        # camelCase
      type: string
      format: date-time
```

**Generated TypeScript (camelCase)**:
```typescript
interface PodcastResponse {
  podcastId: number;
  userId: number;
  createdAt: string;
}
```

---

## Total Estimated Endpoints

Based on api-design.md:
- **Total Endpoints**: 212
- **Across 13 Main Groups**: Authentication (8), Users (12), Podcasts (39), Episodes (24), Casters (18), RSS (16), Articles (8), Topics (12), Content Areas (8), LLM (14), Schedules (10), Audio (16), Admin (18), TTS (16)

---

## Next Steps

1. Create contract extraction prompts for each API group
2. Launch agents sequentially or in parallel
3. Validate extracted contracts
4. Update backend Pydantic models with camelCase aliases
5. Run `validate-and-generate-types.sh` to generate TypeScript types
6. Update frontend to use generated types

---

**Document Created**: 2025-11-14
**Status**: Ready for extraction
