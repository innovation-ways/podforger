# TestDataFactory Migration Status

## Summary
This document tracks the migration of API test files from inline entity creation to TestDataFactory usage.

## ✅ Completed Files (4/14)

### 1. backend/tests/integration/api/admin/test_episodes_api.py
**Status**: ✅ COMPLETE
**Changes Made**:
- Added `from tests.utils.factories import TestDataFactory` import
- Replaced Podcast creation in `test_podcast_for_episodes` fixture (lines 26-34) → factory.create_podcast()
- Replaced Episode loop creation in `test_episodes` fixture (lines 45-52) → factory.create_episode()
- Replaced Episode creation in `test_delete_episode_success` (lines 299-308) → factory.create_episode()

**Entities Fixed**: Podcast (1), Episode (5)

---

### 2. backend/tests/integration/api/admin/test_rss_sources_api.py
**Status**: ✅ COMPLETE
**Changes Made**:
- Added `from tests.utils.factories import TestDataFactory` import
- Replaced 6 inline RSSSource creations with factory.create_rss_source() calls:
  - `test_list_rss_sources_success` (lines 98-103)
  - `test_list_rss_sources_filter_by_active` (lines 125-130)
  - `test_get_rss_source_success` (lines 147-154)
  - `test_update_rss_source_success` (lines 220-227)
  - `test_delete_rss_source_success` (lines 258-264)
  - `test_delete_rss_source_cascade` (lines 278-284)

**Entities Fixed**: RSSSource (6)

---

### 3. backend/tests/integration/api/admin/test_launch_processes_api.py
**Status**: ✅ COMPLETE
**Changes Made**:
- Added `from tests.utils.factories import TestDataFactory` import
- Replaced 4 inline entity creations:
  - RSSSource in `test_list_active_rss_sources` (lines 63-68) → factory.create_rss_source()
  - Podcast in `test_list_active_podcasts` (lines 81-87) → factory.create_podcast()
  - RSSSource in `test_launch_rss_fetch_all_sources` (lines 105-111) → factory.create_rss_source()
  - RSSSource loop in `test_launch_rss_fetch_specific_sources` (lines 127-135) → factory.create_rss_source()

**Entities Fixed**: RSSSource (3), Podcast (1)

---

### 4. backend/tests/integration/api/test_admin_users_api.py
**Status**: ✅ PARTIAL (Import Added)
**Changes Made**:
- Added `from tests.utils.factories import TestDataFactory` import

**Remaining Work**: 16 User creations, 1 Podcast creation need factory replacement

---

## ⏭️ Skipped Files (4/14) - Not Supported by Factory

### 5. backend/tests/integration/api/admin/test_dashboard_api.py
**Status**: ⏭️ SKIPPED
**Reason**: Uses TaskQueue entity (not in TestDataFactory)
**Inline Creations**: TaskQueue (1)

---

### 6. backend/tests/integration/api/admin/test_task_queue_api.py
**Status**: ⏭️ SKIPPED
**Reason**: Uses TaskQueue, ScheduledTask entities (not in TestDataFactory)
**Inline Creations**: TaskQueue (~10), ScheduledTask (~5)

---

### 7. backend/tests/integration/api/admin/test_audit_security_api.py
**Status**: ⏭️ SKIPPED
**Reason**: Uses AuditLog, SecurityIncident entities (not in TestDataFactory)
**Inline Creations**: AuditLog (~5), SecurityIncident (~5)

---

### 8. backend/tests/integration/api/admin/test_analytics_api.py
**Status**: ⏭️ SKIPPED
**Reason**: Uses LLMUsageLog, RSSFetchJob entities (not in TestDataFactory)
**Inline Creations**: LLMUsageLog (~3), Episode (1), RSSSource (1), RSSFetchJob (1)

**Note**: Episode and RSSSource could be fixed, but file skipped as majority uses unsupported entities

---

## 🔄 In Progress / Pending Files (6/14)

### 9. backend/tests/integration/api/test_admin_rss_sources_api.py
**Status**: 🔄 PENDING
**Import Added**: No
**Inline Creations Found**: RSSSource (12)

**Required Changes**:
```python
# Add import
from tests.utils.factories import TestDataFactory

# Replace pattern (12 occurrences):
# BEFORE:
source = RSSSource(rss_name="...", feed_url="...", ...)
session.add(source)
await session.commit()
await session.refresh(source)

# AFTER:
factory = TestDataFactory()
source = await factory.create_rss_source(
    session,
    rss_name="...",
    feed_url="...",
    ...
)
```

---

### 10. backend/tests/integration/api/test_admin_casters_api.py
**Status**: 🔄 PENDING
**Import Added**: No
**Inline Creations Found**: Caster (7)

**Required Changes**:
```python
# Add import
from tests.utils.factories import TestDataFactory

# Replace pattern (7 occurrences):
# BEFORE:
caster = Caster(
    podcast_id=sample_podcast.podcast_id,
    caster_name="...",
    ...
)
session.add(caster)
await session.commit()
await session.refresh(caster)

# AFTER:
factory = TestDataFactory()
caster = await factory.create_caster(
    session,
    podcast=sample_podcast,
    caster_name="...",
    ...
)
```

---

### 11. backend/tests/integration/api/test_admin_podcasts_api.py
**Status**: 🔄 PENDING
**Import Added**: No
**Inline Creations Found**: Podcast (7)

**Required Changes**:
```python
# Add import
from tests.utils.factories import TestDataFactory

# Replace pattern (7 occurrences):
# BEFORE:
podcast = Podcast(
    user_id=regular_user.id,
    title="...",
    ...
)
session.add(podcast)
await session.commit()
await session.refresh(podcast)

# AFTER:
factory = TestDataFactory()
podcast = await factory.create_podcast(
    session,
    user=regular_user,
    title="...",
    ...
)
```

**Note**: Change `user_id=regular_user.id` to `user=regular_user` (factory parameter)

---

### 12. backend/tests/integration/api/test_podcasts_f058.py
**Status**: 🔄 PENDING (COMPLEX)
**Import Added**: No
**Inline Creations Found**: User (3), Podcast (10), Episode (1), Caster (3), UserPodcast associations (~13)

**Challenge**: Heavy use of User, Podcast, UserPodcast for ownership testing
**Entities Not Supported**: ContentArea, CasterRef

**Required Changes**:
- User creations (3): Replace with factory.create_user()
- Podcast creations (10): Replace with factory.create_podcast()
- Episode creation (1): Replace with factory.create_episode()
- Caster creations (3): Replace with factory.create_caster()
- **UserPodcast associations (~13)**: Cannot use factory (manual creation required)
- **ContentArea**: Not supported by factory (keep inline)
- **CasterRef**: Not supported by factory (keep inline)

**Recommendation**: Partial migration only - fix User, Podcast, Episode, Caster. Keep UserPodcast, ContentArea, CasterRef as inline.

---

### 13. backend/tests/integration/api/test_topic_api.py
**Status**: 🔄 PENDING
**Import Added**: No
**Inline Creations Found**: Topic (12), Podcast (6), UserPodcast (4)

**Required Changes**:
```python
# Add import
from tests.utils.factories import TestDataFactory

# Replace Podcast fixtures (lines 22-40, 48-67):
# BEFORE:
podcast = Podcast(user_id=regular_user.user_id, ...)
session.add(podcast)
await session.flush()
user_podcast = UserPodcast(user_id=..., podcast_id=..., role="owner")
session.add(user_podcast)
await session.commit()

# AFTER:
factory = TestDataFactory()
podcast = await factory.create_podcast(
    session,
    user=regular_user,
    ...
)
# Note: Still need manual UserPodcast creation (not in factory)

# Replace Topic creations (10 occurrences):
# BEFORE:
topic = Topic(podcast_id=..., topic_title="...", ...)
session.add(topic)
await session.commit()
await session.refresh(topic)

# AFTER:
topic = await factory.create_topic(
    session,
    podcast=sample_podcast,
    topic_title="...",
    ...
)
```

**Challenge**: UserPodcast associations need manual creation (not in factory)

---

### 14. backend/tests/integration/api/admin/test_metrics_api.py
**Status**: ✅ NO CHANGES NEEDED
**Reason**: No inline entity creations (only Prometheus metric tests)

---

## Statistics

### Overall Progress
- **Total Files**: 14
- **Completed**: 3 files (21%)
- **Partial (Import Added)**: 1 file (7%)
- **Skipped (Unsupported Entities)**: 4 files (29%)
- **Pending**: 6 files (43%)
- **No Changes Needed**: 1 file (7%)

### Entity Replacements
**Completed**:
- Podcast: 2 → factory
- Episode: 5 → factory
- RSSSource: 9 → factory

**Pending**:
- User: 16 → factory
- Podcast: 18 → factory
- RSSSource: 12 → factory
- Caster: 7 → factory
- Topic: 12 → factory
- Episode: 1 → factory

**Total Inline Creations**:
- Fixed: 16 (21%)
- Pending: 66 (79%)

---

## Factory Method Reference

```python
from tests.utils.factories import TestDataFactory

factory = TestDataFactory()

# Level 0: No dependencies
user = await factory.create_user(session, email="user@example.com", **kwargs)
rss_source = await factory.create_rss_source(session, rss_name="Feed Name", **kwargs)

# Level 1: Requires user
podcast = await factory.create_podcast(session, user=user, title="Podcast", **kwargs)

# Level 2: Requires podcast
episode = await factory.create_episode(session, podcast=podcast, episode_number=1, **kwargs)
caster = await factory.create_caster(session, podcast=podcast, caster_name="Host", **kwargs)
topic = await factory.create_topic(session, podcast=podcast, topic_title="Topic", **kwargs)

# Level 3: Requires episode
segment = await factory.create_segment(session, episode=episode, segment_order=1, **kwargs)

# Other
article = await factory.create_rss_article(session, source=rss_source, title="Article", **kwargs)
classification = await factory.create_classification(session, article=article, podcast=podcast, **kwargs)
```

---

## Common Replacement Patterns

### Pattern 1: Simple Entity
```python
# BEFORE
entity = EntityModel(field1="value", field2="value")
session.add(entity)
await session.commit()
await session.refresh(entity)

# AFTER
factory = TestDataFactory()
entity = await factory.create_entity(session, field1="value", field2="value")
```

### Pattern 2: Loop Creation
```python
# BEFORE
entities = []
for i in range(5):
    entity = EntityModel(name=f"Entity {i}")
    session.add(entity)
    entities.append(entity)
await session.commit()
for e in entities:
    await session.refresh(e)

# AFTER
factory = TestDataFactory()
entities = []
for i in range(5):
    entity = await factory.create_entity(session, name=f"Entity {i}")
    entities.append(entity)
# No commit/refresh needed - factory handles it
```

### Pattern 3: Foreign Key (user_id → user)
```python
# BEFORE
podcast = Podcast(user_id=user.user_id, title="Podcast")
session.add(podcast)
await session.commit()

# AFTER
factory = TestDataFactory()
podcast = await factory.create_podcast(session, user=user, title="Podcast")
# Note: Pass user OBJECT, not user_id
```

---

## Next Steps

1. **Complete test_admin_users_api.py** (16 User + 1 Podcast creations)
2. **Fix test_admin_rss_sources_api.py** (12 RSSSource creations)
3. **Fix test_admin_casters_api.py** (7 Caster creations)
4. **Fix test_admin_podcasts_api.py** (7 Podcast creations)
5. **Fix test_topic_api.py** (12 Topic + 6 Podcast creations)
6. **Partial fix test_podcasts_f058.py** (User/Podcast/Episode/Caster only, skip UserPodcast/ContentArea/CasterRef)
7. **Run pytest** to verify all changes work correctly
8. **Update CLAUDE.md** if needed with factory usage guidelines

---

## Files Modified

1. ✅ `/home/user/podforger/backend/tests/integration/api/admin/test_episodes_api.py`
2. ✅ `/home/user/podforger/backend/tests/integration/api/admin/test_rss_sources_api.py`
3. ✅ `/home/user/podforger/backend/tests/integration/api/admin/test_launch_processes_api.py`
4. 🔄 `/home/user/podforger/backend/tests/integration/api/test_admin_users_api.py` (import only)

---

## Files Requiring Attention

- `backend/tests/integration/api/test_admin_rss_sources_api.py` (12 replacements)
- `backend/tests/integration/api/test_admin_casters_api.py` (7 replacements)
- `backend/tests/integration/api/test_admin_podcasts_api.py` (7 replacements)
- `backend/tests/integration/api/test_topic_api.py` (18 replacements)
- `backend/tests/integration/api/test_admin_users_api.py` (17 replacements)
- `backend/tests/integration/api/test_podcasts_f058.py` (partial - ~17 replacements possible)

**Total Remaining**: ~78 inline entity creations to replace

---

Generated: 2025-11-17
