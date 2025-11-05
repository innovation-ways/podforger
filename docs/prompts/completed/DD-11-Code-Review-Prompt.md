# DD-11 Code Review Prompt: Podcast Management API

## Role & Context

**Elite Code Review Agent** reviewing **Podcast Management API** for PodForger. Ensure multi-tenant podcast management, user ownership, collaboration (owner/editor/viewer roles), and caster assignments.

## Required Reading

1. `docs/design/DD-11-Podcast-Management-API.md`
2. `docs/db_datamodel.md` - podcasts, user_podcasts tables
3. `docs/prompts/DD-11-Implementation-Prompt.md`

## Review Checklist

### 1. Podcast Service (2 hours)

**Podcast Service** (`backend/services/podcast_service.py`):
- [ ] create_podcast(user_id, title, description, language_code, target_duration_minutes, eligible_host_casters, eligible_guest_casters)
- [ ] update_podcast(podcast_id, user_id, **kwargs)
- [ ] delete_podcast(podcast_id, user_id) - soft delete (is_active=false)
- [ ] list_user_podcasts(user_id, page, per_page)
- [ ] get_podcast_by_id(podcast_id, user_id)
- [ ] check_user_access(user_id, podcast_id, required_role="viewer")

**Podcast Creation**:
- [ ] Creates podcast entry in podcasts table
- [ ] Creates user_podcasts entry with role="owner"
- [ ] Both in same transaction (atomic)
- [ ] Returns created podcast with ownership info

**Tests**:
- [ ] test_create_podcast_success()
- [ ] test_user_becomes_owner_on_creation()
- [ ] test_update_podcast_as_owner()
- [ ] test_update_podcast_as_non_owner_fails()
- [ ] test_soft_delete_podcast()
- [ ] test_list_user_podcasts()

### 2. User Ownership & Access Control (2 hours)

**User Podcast Junction Table** (user_podcasts):
- [ ] user_id: FK to users
- [ ] podcast_id: FK to podcasts
- [ ] role: Enum ("owner", "editor", "viewer")
- [ ] UNIQUE constraint on (user_id, podcast_id)
- [ ] CHECK constraint on role

**Role Hierarchy**:
```python
ROLE_HIERARCHY = {"owner": 3, "editor": 2, "viewer": 1}
```
- [ ] Owner can: view, edit, delete, manage collaborators
- [ ] Editor can: view, edit (not delete, not manage collaborators)
- [ ] Viewer can: view only

**Access Check Logic**:
```python
def check_user_access(user_id, podcast_id, required_role="viewer"):
    user_podcast = get_user_podcast(user_id, podcast_id)
    if not user_podcast:
        return False
    user_level = ROLE_HIERARCHY[user_podcast.role]
    required_level = ROLE_HIERARCHY[required_role]
    return user_level >= required_level
```

**Tests**:
- [ ] test_owner_has_all_permissions()
- [ ] test_editor_can_edit_not_delete()
- [ ] test_viewer_can_only_view()
- [ ] test_non_member_has_no_access()
- [ ] test_role_hierarchy_enforcement()

### 3. Collaboration Management (1.5 hours)

**Collaboration Service** (`backend/services/collaboration_service.py`):
- [ ] add_collaborator(podcast_id, user_id, target_user_id, role)
- [ ] remove_collaborator(podcast_id, user_id, target_user_id)
- [ ] update_collaborator_role(podcast_id, user_id, target_user_id, new_role)
- [ ] list_collaborators(podcast_id, user_id)

**Authorization**:
- [ ] Only owner can add/remove collaborators
- [ ] Only owner can change roles
- [ ] Owner cannot remove themselves (must transfer ownership first)

**Tests**:
- [ ] test_owner_add_collaborator()
- [ ] test_non_owner_cannot_add_collaborator()
- [ ] test_remove_collaborator()
- [ ] test_owner_cannot_remove_self()
- [ ] test_update_collaborator_role()

### 4. Caster Assignment (1 hour)

**Caster Fields**:
- [ ] eligible_host_casters: INTEGER[] (array of caster IDs)
- [ ] eligible_guest_casters: INTEGER[] (array of caster IDs)

**Validation**:
- [ ] Validate all caster IDs exist in casters table
- [ ] Validate casters are active (is_active=true)
- [ ] At least one eligible host required

**Tests**:
- [ ] test_assign_eligible_casters()
- [ ] test_invalid_caster_id_rejected()
- [ ] test_inactive_caster_rejected()
- [ ] test_at_least_one_host_required()

### 5. Podcast Configuration (1 hour)

**Configuration Fields**:
- [ ] title: VARCHAR(200), required
- [ ] description: TEXT, optional
- [ ] language_code: VARCHAR(10), default "en"
- [ ] target_duration_minutes: INTEGER, default 15 (5-120 range)
- [ ] topic_focus: TEXT, optional
- [ ] is_active: BOOLEAN, default true

**Validation**:
- [ ] Language code: ISO 639-1 (en, es, fr, de, pt, it, nl, pl)
- [ ] Duration: 5 to 120 minutes
- [ ] Title: not empty, max 200 chars

**Tests**:
- [ ] test_valid_language_code()
- [ ] test_invalid_language_code_rejected()
- [ ] test_duration_range_validation()
- [ ] test_title_validation()

### 6. Podcast API Endpoints (1 hour)

**Endpoints**:
- [ ] POST /podcasts - create podcast (user becomes owner)
- [ ] GET /podcasts - list user's podcasts
- [ ] GET /podcasts/{id} - podcast details (if user has access)
- [ ] PUT /podcasts/{id} - update podcast (owner/editor only)
- [ ] DELETE /podcasts/{id} - soft delete (owner only)
- [ ] GET /podcasts/{id}/collaborators - list collaborators
- [ ] POST /podcasts/{id}/collaborators - add collaborator (owner only)
- [ ] DELETE /podcasts/{id}/collaborators/{user_id} - remove (owner only)

**Request/Response Schemas**:
- [ ] PodcastCreate: title, description, language_code, target_duration_minutes, eligible_host_casters, eligible_guest_casters
- [ ] PodcastUpdate: all fields optional
- [ ] PodcastResponse: all fields + user_role, collaborator_count
- [ ] CollaboratorAdd: user_email, role

**Authorization**:
- [ ] All endpoints require authentication
- [ ] Operations enforce role hierarchy
- [ ] 403 Forbidden if insufficient permissions

**Tests**:
- [ ] test_create_podcast_endpoint()
- [ ] test_list_podcasts_endpoint()
- [ ] test_get_podcast_details_with_access()
- [ ] test_get_podcast_details_without_access_fails()
- [ ] test_update_podcast_as_owner()
- [ ] test_delete_podcast_as_owner()
- [ ] test_add_collaborator_endpoint()
- [ ] test_remove_collaborator_endpoint()

### 7. Podcast Statistics (30 minutes)

**Statistics Fields** (computed):
- [ ] episode_count: Count of active episodes
- [ ] last_episode_date: Max(episodes.created_date)
- [ ] total_duration_minutes: Sum of episode durations

**Statistics Endpoint**:
- [ ] GET /podcasts/{id}/stats

**Tests**:
- [ ] test_episode_count_calculated()
- [ ] test_last_episode_date()
- [ ] test_total_duration()

### 8. Soft Delete & Cascade Behavior (1 hour)

**Soft Delete**:
- [ ] is_active=false (not physical delete)
- [ ] Deleted podcasts excluded from list queries
- [ ] Deleted podcasts preserve data for audit

**Cascade Considerations**:
- [ ] When podcast deleted: episodes remain (for audit) but marked inactive
- [ ] User-podcast associations remain
- [ ] RSS source associations remain

**Tests**:
- [ ] test_soft_delete_podcast()
- [ ] test_deleted_podcast_not_in_list()
- [ ] test_episodes_marked_inactive_on_podcast_delete()

### 9. Error Handling (30 minutes)

**Error Scenarios**:
- [ ] Duplicate podcast title for user → Allow (titles not globally unique)
- [ ] Invalid language code → 400
- [ ] Duration out of range → 400
- [ ] Invalid caster ID → 400
- [ ] User not owner trying to delete → 403
- [ ] Podcast not found → 404
- [ ] User not a collaborator → 403

**Tests**:
- [ ] test_error_handling_comprehensive()

### 10. Observability (30 minutes)

**Logging**:
- [ ] Podcast created: podcast_id, title, user_id
- [ ] Podcast updated: podcast_id, changes, user_id
- [ ] Podcast deleted: podcast_id, user_id
- [ ] Collaborator added: podcast_id, user_id, target_user_id, role
- [ ] Collaborator removed: podcast_id, user_id, target_user_id

**Metrics**:
- [ ] podcasts_total{user, language}
- [ ] podcast_collaborators{podcast, role}
- [ ] podcast_operations_total{operation, status}

### 11. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_podcast_service.py - 15 tests
- [ ] tests/unit/test_collaboration_service.py - 10 tests
- [ ] tests/integration/test_podcast_api.py - 14 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_podcast_service.py -v
pytest tests/unit/test_collaboration_service.py -v
pytest tests/integration/test_podcast_api.py -v
pytest --cov=backend/services/podcast --cov-report=term-missing

# Functional test
# 1. User creates podcast → becomes owner
# 2. User lists podcasts → sees created podcast
# 3. User adds collaborator (editor role)
# 4. Editor updates podcast → success
# 5. Editor tries to delete → 403 Forbidden
# 6. Viewer tries to edit → 403 Forbidden
# 7. Owner deletes podcast → soft deleted
```

## Success Criteria

1. ✅ User ownership on podcast creation
2. ✅ Role hierarchy (owner > editor > viewer) enforced
3. ✅ Collaboration management functional
4. ✅ Caster assignment working
5. ✅ Soft delete implemented
6. ✅ Test coverage ≥80%

**Time**: 4.5-5.5 hours
