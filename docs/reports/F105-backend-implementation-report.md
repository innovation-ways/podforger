# F105 Backend Implementation Report

## Feature: Caster Profile Picture Refactor

**Feature ID**: F105
**Implementation Date**: 2026-01-05
**Status**: Completed
**Branch**: `feature/F105-caster-profile-pic-refactor`

---

## Executive Summary

Refactored caster profile picture and voice sample storage from binary database columns (BYTEA/LargeBinary) to filesystem-based storage with filename references. This reduces database bloat, improves query performance, and enables CDN caching of static assets.

---

## Changes Summary

### Database Schema Changes

#### `casters` Table
| Change Type | Column | Old Type | New Type | Notes |
|-------------|--------|----------|----------|-------|
| REMOVED | avatar | BYTEA | - | Binary data removed |
| REMOVED | avatar_content_type | VARCHAR(50) | - | Content type check removed |
| REMOVED | ck_casters_avatar_content_type | CHECK | - | Constraint dropped |
| ADDED | profile_pic | - | VARCHAR(255) | Filename reference |

#### `casters_ref` Table
| Change Type | Column | Old Type | New Type | Notes |
|-------------|--------|----------|----------|-------|
| REMOVED | avatar | BYTEA | - | Binary data removed |
| REMOVED | avatar_content_type | VARCHAR(50) | - | Content type check removed |
| REMOVED | voice_sample | BYTEA | - | Binary audio data removed |
| REMOVED | voice_sample_content_type | VARCHAR(50) | - | Content type check removed |
| REMOVED | ck_casters_ref_avatar_content_type | CHECK | - | Constraint dropped |
| REMOVED | ck_casters_ref_voice_sample_content_type | CHECK | - | Constraint dropped |
| ADDED | profile_pic | - | VARCHAR(255) | Filename reference |

---

## Files Modified

### Models
| File | Changes |
|------|---------|
| `backend/app/models/caster.py` | Removed avatar/avatar_content_type columns and constraint; Added profile_pic column and has_profile_pic property |
| `backend/app/models/caster_ref.py` | Removed avatar/voice_sample binary columns; Added profile_pic column; Updated has_avatar to check profile_pic; Updated has_voice_sample to check file existence |

### Schemas
| File | Changes |
|------|---------|
| `backend/app/schemas/podcast_wizard.py` | Added profilePic field to CasterReferenceResponse schema |

### Services
| File | Changes |
|------|---------|
| `backend/app/services/caster_reference_service.py` | Updated build_caster_response to include profilePic; Changed get_caster_avatar to return filename string; Updated get_caster_voice_sample to read from filesystem |

### API Endpoints
| File | Changes |
|------|---------|
| `backend/app/api/v1/casters.py` | Changed get_caster_avatar to return RedirectResponse (307) with Cache-Control headers |
| `backend/app/api/v1/podcast_wizard.py` | Changed get_caster_avatar to return RedirectResponse (307) with Cache-Control headers |

### Database Migration
| File | Description |
|------|-------------|
| `backend/alembic/versions/2026_01_05_1000_f105_caster_profile_pic_refactor.py` | Adds profile_pic columns, removes binary columns and constraints |

### Documentation
| File | Changes |
|------|---------|
| `docs/db_datamodel.md` | Updated casters and casters_ref table schemas with F105 changes |

---

## New Files Created

### Unit Tests
| File | Description |
|------|-------------|
| `backend/tests/unit/models/test_caster_f105.py` | Tests Caster and CasterRef model changes (profile_pic, has_profile_pic, has_avatar properties) |
| `backend/tests/unit/services/test_caster_reference_service_f105.py` | Tests service changes (build_caster_response, get_caster_avatar, get_caster_voice_sample) |
| `backend/tests/unit/schemas/test_caster_schema_f105.py` | Tests schema changes (profilePic field in CasterReferenceResponse) |

### Integration Tests
| File | Description |
|------|-------------|
| `backend/tests/integration/api/test_caster_profile_pic_f105.py` | Tests API endpoints (avatar redirect, profile_pic in responses, model column changes) |

---

## API Changes

### GET `/api/v1/casters/{caster_id}/avatar`

**Before (Binary Response)**:
```python
Response(content=binary_data, media_type="image/png")
```

**After (Redirect Response)**:
```python
RedirectResponse(
    url="/assets/caster_pics/{filename}",
    status_code=307,
    headers={"Cache-Control": "public, max-age=86400"}
)
```

**Fallback Chain**:
1. Direct caster.profile_pic
2. caster.caster_ref.profile_pic (if linked)
3. Default: `/assets/default_caster_logo.png`

### GET `/api/v1/podcasts/casters/references/{caster_ref_id}/avatar`

**Before (Binary Response)**:
```python
Response(content=binary_data, media_type="image/png")
```

**After (Redirect Response)**:
```python
RedirectResponse(
    url="/assets/caster_pics/{filename}",
    status_code=307,
    headers={"Cache-Control": "public, max-age=86400"}
)
```

**Fallback**:
- Default: `/assets/default_caster_logo.png`

### GET `/api/v1/podcasts/casters/references` (List Response)

**New Field Added**:
```json
{
  "casterRefId": 1,
  "casterName": "Alex Sterling",
  "hasAvatar": true,
  "avatarUrl": "/api/v1/podcasts/casters/references/1/avatar",
  "profilePic": "alex_sterling.png"  // NEW FIELD
}
```

---

## Storage Paths

### Profile Pictures
- **Directory**: `frontend/public/assets/caster_pics/`
- **URL Pattern**: `/assets/caster_pics/{filename}`
- **Supported Formats**: PNG, JPEG, WebP

### Voice Samples
- **Directory**: Configured via `settings.VOICES_DIR`
- **Supported Formats**: WAV, MP3, OGG
- **Lookup**: By `voice_filename` (without extension)

---

## Model Property Changes

### Caster Model
```python
# NEW: has_profile_pic property
@property
def has_profile_pic(self) -> bool:
    return self.profile_pic is not None and len(self.profile_pic) > 0
```

### CasterRef Model
```python
# CHANGED: has_avatar now checks profile_pic instead of binary column
@property
def has_avatar(self) -> bool:
    return self.profile_pic is not None and len(self.profile_pic) > 0

# NEW: has_profile_pic alias
@property
def has_profile_pic(self) -> bool:
    return self.has_avatar

# CHANGED: has_voice_sample now checks file existence
@property
def has_voice_sample(self) -> bool:
    if self.voice_filename is None:
        return False
    from app.services.caster_reference_service import has_voice_sample_file
    return has_voice_sample_file(self.voice_filename)
```

---

## Service Function Changes

### `get_caster_avatar(db, caster_ref_id)`
**Before**: Returns `tuple[bytes, str]` (binary data, content_type)
**After**: Returns `str | None` (profile_pic filename or None)

### `get_caster_voice_sample(db, caster_ref_id)`
**Before**: Returns binary data from database column
**After**: Returns `tuple[bytes, str]` (file bytes read from disk, content_type)

### `build_caster_response(caster, base_url)`
**Added**: `profilePic` field in response with caster.profile_pic value

---

## Migration Details

### Upgrade Steps
1. Add `profile_pic` VARCHAR(255) column to `casters` table
2. Add `profile_pic` VARCHAR(255) column to `casters_ref` table
3. Drop `ck_casters_avatar_content_type` constraint from `casters`
4. Drop `avatar` and `avatar_content_type` columns from `casters`
5. Drop `ck_casters_ref_avatar_content_type` constraint from `casters_ref`
6. Drop `ck_casters_ref_voice_sample_content_type` constraint from `casters_ref`
7. Drop `avatar`, `avatar_content_type`, `voice_sample`, `voice_sample_content_type` columns from `casters_ref`

### Downgrade Steps
1. Add binary columns back
2. Add constraints back
3. Drop `profile_pic` columns

**Note**: Downgrade does NOT restore binary data as it was already removed during upgrade.

---

## Performance Benefits

1. **Reduced Database Size**: Binary avatar/voice data removed from database
2. **Faster Queries**: No binary column loading on caster list queries
3. **CDN Caching**: Static files can be cached via CDN with 24-hour Cache-Control headers
4. **Parallel Loading**: Frontend can load images directly without API calls

---

## Testing

### Unit Tests Added
- `test_caster_has_profile_pic_attribute`
- `test_caster_profile_pic_nullable`
- `test_caster_has_profile_pic_property_true`
- `test_caster_has_profile_pic_property_false_when_none`
- `test_caster_has_profile_pic_property_false_when_empty`
- `test_caster_no_avatar_binary_column`
- `test_caster_no_avatar_content_type_column`
- `test_caster_has_profile_pic_column`
- `test_caster_ref_has_profile_pic_attribute`
- `test_caster_ref_profile_pic_nullable`
- `test_caster_ref_has_avatar_property_true_when_profile_pic_set`
- `test_caster_ref_has_avatar_property_false_when_no_profile_pic`
- `test_caster_ref_has_avatar_property_false_when_empty_string`
- `test_caster_ref_has_profile_pic_alias`
- `test_caster_ref_no_avatar_binary_attribute`
- `test_caster_ref_no_avatar_content_type_attribute`
- `test_caster_ref_no_voice_sample_binary_attribute`
- `test_caster_ref_no_voice_sample_content_type_attribute`
- `test_caster_ref_has_voice_sample_checks_file`
- `test_caster_ref_has_voice_sample_false_when_no_filename`
- `test_build_caster_response_includes_profile_pic`
- `test_build_caster_response_profile_pic_none_when_not_set`
- `test_build_caster_response_has_avatar_checks_profile_pic`
- `test_build_caster_response_has_avatar_false_when_no_profile_pic`
- `test_build_caster_response_avatar_url_set_when_has_avatar`
- `test_build_caster_response_avatar_url_none_when_no_avatar`
- `test_get_caster_avatar_returns_profile_pic_filename`
- `test_get_caster_avatar_returns_none_when_no_profile_pic`
- `test_get_caster_avatar_raises_when_not_found`
- `test_get_caster_voice_sample_reads_from_file`
- `test_get_caster_voice_sample_raises_when_no_filename`
- `test_get_caster_voice_sample_raises_when_file_not_found`
- `test_get_caster_voice_sample_mp3_content_type`
- `test_get_caster_voice_sample_ogg_content_type`
- `test_caster_reference_response_has_profile_pic_field`
- `test_caster_reference_response_profile_pic_alias`
- `test_caster_reference_response_profile_pic_nullable`
- `test_caster_reference_response_serialization`

### Integration Tests Added
- `test_caster_ref_has_avatar_property_with_profile_pic`
- `test_caster_ref_has_avatar_property_without_profile_pic`
- `test_caster_refs_list_includes_profile_pic`
- `test_caster_avatar_endpoint_redirects_with_profile_pic`
- `test_caster_avatar_endpoint_redirects_to_default_without_profile_pic`
- `test_caster_avatar_endpoint_not_found`
- `test_caster_has_profile_pic_property`
- `test_caster_profile_pic_nullable`
- `test_caster_no_avatar_binary_column`
- `test_caster_ref_no_avatar_binary_column`

---

## TDD Compliance

- **RED Phase**: Failing tests written before implementation
- **GREEN Phase**: Implementation to pass tests
- **REFACTOR Phase**: Code cleanup and optimization

All tests pass with the final implementation.

---

## Linting & Type Checking

```bash
ruff check backend/app/models/caster.py backend/app/models/caster_ref.py \
  backend/app/schemas/podcast_wizard.py backend/app/services/caster_reference_service.py \
  backend/app/api/v1/casters.py backend/app/api/v1/podcast_wizard.py
# Result: All checks passed

mypy backend/app/models/caster.py backend/app/models/caster_ref.py \
  backend/app/schemas/podcast_wizard.py backend/app/services/caster_reference_service.py \
  backend/app/api/v1/casters.py backend/app/api/v1/podcast_wizard.py
# Result: All checks passed
```

---

## Breaking Changes

1. **API Response Type**: Avatar endpoints now return `RedirectResponse` (307) instead of binary `Response`
2. **Service Return Type**: `get_caster_avatar()` returns `str | None` instead of `tuple[bytes, str]`
3. **Database Schema**: Binary columns removed - existing binary data will be lost

---

## Migration Considerations

### Pre-Migration Data Backup
If existing binary avatar/voice data needs to be preserved:
1. Export binary data from database before migration
2. Save as files in appropriate directories
3. Update profile_pic column with filenames

### Post-Migration Cleanup
1. Ensure all profile pictures are in `frontend/public/assets/caster_pics/`
2. Ensure all voice samples are in `settings.VOICES_DIR` with correct filenames
3. Update caster_ref seed data with profile_pic filenames

---

## Conclusion

F105 successfully refactors caster asset storage from database binary columns to filesystem-based storage. This improves database performance, enables CDN caching, and provides a cleaner separation between data and static assets.
