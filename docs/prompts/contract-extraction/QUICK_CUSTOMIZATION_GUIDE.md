# Quick Customization Guide for Contract Extraction

**Purpose**: Step-by-step guide to create extraction prompts for each of the 13 API modules

**Master Template**: `MASTER_CONTRACT_EXTRACTION_PROMPT.md`
**API List**: `docs/contracts/API_MODULES_TO_EXTRACT.md`

---

## 5-Minute Customization Process

### Step 1: Copy Master Template

```bash
# For each API, copy the master template
cp docs/prompts/contract-extraction/MASTER_CONTRACT_EXTRACTION_PROMPT.md \
   docs/prompts/contract-extraction/[api-name]-extraction.md

# Example:
cp docs/prompts/contract-extraction/MASTER_CONTRACT_EXTRACTION_PROMPT.md \
   docs/prompts/contract-extraction/podcasts-extraction.md
```

---

### Step 2: Find-Replace Placeholders

**Use your text editor's find-replace feature** with the following substitutions:

| Placeholder | Replace With | Example |
|-------------|--------------|---------|
| `[API_NAME]` | API name (capitalized) | `Podcasts` |
| `[api-name]` | API name (lowercase-hyphenated) | `podcasts` |
| `[LIST_BACKEND_FILES]` | Actual file paths | See table below |
| `[EXPECTED_ENDPOINT_COUNT]` | Number from API_MODULES_TO_EXTRACT.md | `28` |
| `[API_CATEGORY]` | Priority category | `Core Feature` |
| `[resource]` | Resource name (singular, lowercase) | `podcast` |
| `[resources]` | Resource name (plural, lowercase) | `podcasts` |
| `[Resource]` | Resource name (singular, PascalCase) | `Podcast` |
| `[Resources]` | Resource name (plural, PascalCase) | `Podcasts` |

---

## API-Specific Customization Values

### 1. Authentication API

```yaml
API_NAME: Authentication
api-name: auth
LIST_BACKEND_FILES: |
  backend/app/api/v1/auth.py (if exists)
  OR: Check main.py for auth routes
EXPECTED_ENDPOINT_COUNT: 8
API_CATEGORY: Foundation (HIGH Priority)
resource: auth
resources: auth
Resource: Auth
Resources: Auth
```

---

### 2. Users API

```yaml
API_NAME: Users
api-name: users
LIST_BACKEND_FILES: |
  backend/app/api/v1/user_profile.py
  backend/app/api/v1/admin/users.py
EXPECTED_ENDPOINT_COUNT: 12
API_CATEGORY: Core Feature (HIGH Priority)
resource: user
resources: users
Resource: User
Resources: Users
```

---

### 3. Podcasts API

```yaml
API_NAME: Podcasts
api-name: podcasts
LIST_BACKEND_FILES: |
  backend/app/api/v1/podcasts.py
  backend/app/api/v1/user_podcasts.py
  backend/app/api/v1/public_podcasts.py
  backend/app/api/v1/podcast_wizard.py
  backend/app/api/v1/podcasts_f004.py
  backend/app/api/v1/podcasts_f058.py
EXPECTED_ENDPOINT_COUNT: 39 (28 core + 11 F058)
API_CATEGORY: Core Feature (CRITICAL Priority)
resource: podcast
resources: podcasts
Resource: Podcast
Resources: Podcasts
NOTE: "Consider splitting into 3 contracts: podcasts-core, podcasts-wizard, podcasts-enhanced"
```

---

### 4. Episodes API

```yaml
API_NAME: Episodes
api-name: episodes
LIST_BACKEND_FILES: |
  backend/app/api/v1/episodes.py
  backend/app/api/v1/admin/episodes.py
EXPECTED_ENDPOINT_COUNT: 24
API_CATEGORY: Core Feature (CRITICAL Priority)
resource: episode
resources: episodes
Resource: Episode
Resources: Episodes
```

---

### 5. Casters API

```yaml
API_NAME: Casters
api-name: casters
LIST_BACKEND_FILES: |
  backend/app/api/v1/casters.py
  backend/app/api/v1/caster_references.py
  backend/app/api/v1/admin/casters.py
EXPECTED_ENDPOINT_COUNT: 18
API_CATEGORY: Core Feature (HIGH Priority)
resource: caster
resources: casters
Resource: Caster
Resources: Casters
```

---

### 6. RSS Sources API

```yaml
API_NAME: RSS Sources
api-name: rss-sources
LIST_BACKEND_FILES: |
  backend/app/api/v1/rss_sources.py
  backend/app/api/v1/admin/rss_sources.py
EXPECTED_ENDPOINT_COUNT: 16
API_CATEGORY: Content Ingestion (HIGH Priority)
resource: rss-source
resources: rss-sources
Resource: RssSource
Resources: RssSources
```

---

### 7. Articles API

```yaml
API_NAME: Articles
api-name: articles
LIST_BACKEND_FILES: |
  backend/app/api/v1/articles.py
EXPECTED_ENDPOINT_COUNT: 10
API_CATEGORY: Content Management (MEDIUM Priority)
resource: article
resources: articles
Resource: Article
Resources: Articles
```

---

### 8. Topics API

```yaml
API_NAME: Topics
api-name: topics
LIST_BACKEND_FILES: |
  backend/app/api/v1/topics.py
EXPECTED_ENDPOINT_COUNT: 12
API_CATEGORY: Content Organization (MEDIUM Priority)
resource: topic
resources: topics
Resource: Topic
Resources: Topics
```

---

### 9. Content Areas API

```yaml
API_NAME: Content Areas
api-name: content-areas
LIST_BACKEND_FILES: |
  backend/app/api/v1/content_areas.py
EXPECTED_ENDPOINT_COUNT: 8
API_CATEGORY: Configuration (MEDIUM Priority)
resource: content-area
resources: content-areas
Resource: ContentArea
Resources: ContentAreas
```

---

### 10. LLM Configurations API

```yaml
API_NAME: LLM Configurations
api-name: llm-configs
LIST_BACKEND_FILES: |
  backend/app/api/v1/llm_configs.py
  backend/app/api/v1/admin/llm_configs.py
EXPECTED_ENDPOINT_COUNT: 14
API_CATEGORY: AI Settings (MEDIUM Priority)
resource: llm-config
resources: llm-configs
Resource: LlmConfig
Resources: LlmConfigs
```

---

### 11. Schedules API

```yaml
API_NAME: Schedules
api-name: schedules
LIST_BACKEND_FILES: |
  backend/app/api/v1/podcast_schedules.py
  backend/app/api/v1/admin_schedules.py
EXPECTED_ENDPOINT_COUNT: 10
API_CATEGORY: Automation (MEDIUM Priority)
resource: schedule
resources: schedules
Resource: Schedule
Resources: Schedules
```

---

### 12. Audio API

```yaml
API_NAME: Audio
api-name: audio
LIST_BACKEND_FILES: |
  backend/app/api/v1/audio.py
EXPECTED_ENDPOINT_COUNT: 8
API_CATEGORY: Audio Management (HIGH Priority)
resource: audio
resources: audio-files
Resource: Audio
Resources: AudioFiles
```

---

### 13. Admin Dashboard API

```yaml
API_NAME: Admin Dashboard
api-name: admin
LIST_BACKEND_FILES: |
  backend/app/api/v1/admin/dashboard.py
  backend/app/api/v1/admin/analytics.py
  backend/app/api/v1/admin/metrics.py
  backend/app/api/v1/admin/task_queue.py
  backend/app/api/v1/admin/audit_security.py
  backend/app/api/v1/admin/launch_processes.py
EXPECTED_ENDPOINT_COUNT: 18+
API_CATEGORY: Admin Tools (MEDIUM Priority)
resource: admin
resources: admin
Resource: Admin
Resources: Admin
```

---

### 14. TTS Jobs API (Separate Service)

```yaml
API_NAME: TTS Jobs
api-name: tts-jobs
LIST_BACKEND_FILES: |
  tts_service/api/tts_jobs.py
EXPECTED_ENDPOINT_COUNT: 16
API_CATEGORY: Async TTS (HIGH Priority - DD-16)
resource: tts-job
resources: tts-jobs
Resource: TtsJob
Resources: TtsJobs
NOTE: "Separate service, different base URL"
```

---

## Example: Creating Podcasts Extraction Prompt

**Step 1**: Copy master template
```bash
cp docs/prompts/contract-extraction/MASTER_CONTRACT_EXTRACTION_PROMPT.md \
   docs/prompts/contract-extraction/podcasts-extraction.md
```

**Step 2**: Open in editor and find-replace:
```
Find: [API_NAME]
Replace: Podcasts

Find: [api-name]
Replace: podcasts

Find: [LIST_BACKEND_FILES]
Replace:
  backend/app/api/v1/podcasts.py
  backend/app/api/v1/user_podcasts.py
  backend/app/api/v1/public_podcasts.py
  backend/app/api/v1/podcast_wizard.py
  backend/app/api/v1/podcasts_f004.py
  backend/app/api/v1/podcasts_f058.py

Find: [EXPECTED_ENDPOINT_COUNT]
Replace: 39

Find: [API_CATEGORY]
Replace: Core Feature (CRITICAL Priority)

Find: [resource]
Replace: podcast

Find: [resources]
Replace: podcasts

Find: [Resource]
Replace: Podcast

Find: [Resources]
Replace: Podcasts
```

**Step 3**: Launch agent with customized prompt
```bash
# Copy the entire contents of podcasts-extraction.md
# Paste into Claude Code and hit Enter
```

---

## Batch Creation Script (Optional)

**For advanced users**: Create all 13 prompts at once

```bash
#!/bin/bash
# create-all-extraction-prompts.sh

APIS=(
  "auth:Authentication:backend/app/api/v1/auth.py:8:Foundation"
  "users:Users:backend/app/api/v1/user_profile.py:12:Core Feature"
  "podcasts:Podcasts:backend/app/api/v1/podcasts.py:39:Core Feature"
  "episodes:Episodes:backend/app/api/v1/episodes.py:24:Core Feature"
  "casters:Casters:backend/app/api/v1/casters.py:18:Core Feature"
  "rss-sources:RSS Sources:backend/app/api/v1/rss_sources.py:16:Content Ingestion"
  "articles:Articles:backend/app/api/v1/articles.py:10:Content Management"
  "topics:Topics:backend/app/api/v1/topics.py:12:Content Organization"
  "content-areas:Content Areas:backend/app/api/v1/content_areas.py:8:Configuration"
  "llm-configs:LLM Configurations:backend/app/api/v1/llm_configs.py:14:AI Settings"
  "schedules:Schedules:backend/app/api/v1/podcast_schedules.py:10:Automation"
  "audio:Audio:backend/app/api/v1/audio.py:8:Audio Management"
  "admin:Admin Dashboard:backend/app/api/v1/admin/dashboard.py:18:Admin Tools"
)

for api in "${APIS[@]}"; do
  IFS=':' read -r api_name api_title backend_file endpoint_count category <<< "$api"

  echo "Creating extraction prompt for $api_title..."

  cp docs/prompts/contract-extraction/MASTER_CONTRACT_EXTRACTION_PROMPT.md \
     docs/prompts/contract-extraction/${api_name}-extraction.md

  # Use sed to replace placeholders (basic example)
  # Note: In practice, you'd need more sophisticated replacement

  echo "Created: ${api_name}-extraction.md"
done

echo "All extraction prompts created!"
```

---

## Launch Checklist

Before launching each extraction agent, verify:

- [ ] Copied master template to `[api-name]-extraction.md`
- [ ] Replaced `[API_NAME]` with actual API name
- [ ] Replaced `[api-name]` with lowercase-hyphenated name
- [ ] Updated `[LIST_BACKEND_FILES]` with actual file paths
- [ ] Set `[EXPECTED_ENDPOINT_COUNT]` from API_MODULES_TO_EXTRACT.md
- [ ] Set `[API_CATEGORY]` priority level
- [ ] Replaced all `[resource]` placeholders
- [ ] Replaced all `[Resource]` placeholders
- [ ] Created output directories:
  - `api-contracts/v1/`
  - `docs/reports/contract-extraction/`

---

## Parallel Extraction Strategy

**Recommended**: Extract APIs in parallel to save time

**Group 1 (Foundation)** - Extract First:
1. Authentication
2. Users

**Group 2 (Core Features)** - Extract in Parallel:
3. Podcasts (may need split)
4. Episodes
5. Casters

**Group 3 (Content)** - Extract in Parallel:
6. RSS Sources
7. Articles
8. Topics

**Group 4 (Support)** - Extract in Parallel:
9. Content Areas
10. LLM Configurations
11. Schedules
12. Audio
13. Admin Dashboard

**Group 5 (Separate Service)**:
14. TTS Jobs

---

## After Each Extraction

1. **Validate contract**:
   ```bash
   openapi-spec-validator api-contracts/v1/[api-name]-api.yaml
   ```

2. **Review mismatch report**:
   - Count CRITICAL issues
   - Count HIGH issues
   - Track overall compliance

3. **Document completion**:
   - Mark API as "Extracted" in API_MODULES_TO_EXTRACT.md
   - Note any issues or blockers
   - Estimate backend update effort

4. **Move to next API** or **fix critical issues** if blocking

---

## Tips for Success

1. **Start with Authentication** - It's the foundation for all other APIs
2. **Do Podcasts early** - It's the largest and most complex
3. **Look for patterns** - Many APIs follow similar CRUD structures
4. **Don't skip validation** - Always run openapi-spec-validator
5. **Track mismatches** - Keep a running list of common frontend issues
6. **Backend updates can wait** - Extract all contracts first, then batch update Pydantic models

---

**Document Created**: 2025-11-14
**Version**: 1.0
**Ready to Use**: Yes
