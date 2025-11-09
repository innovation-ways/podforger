# Implementation Prompt: F040-Part2 - Content Moderation API Endpoints

**Feature ID**: F040-Part2
**Design Document**: `docs/design/F040-Part2-Content-Moderation-API.md`
**Dependencies**: F040-Part1 COMPLETE (database + service)
**Target**: 2-3 days | 85%+ coverage

---

## TDD WORKFLOW (MANDATORY)

🔴 RED → 🟢 GREEN → 🔵 REFACTOR

NEVER write implementation before tests!

---

## Implementation Checklist

### Day 1: Core Endpoints (6 hours)

#### Task 1.1: Submit Moderation Job Endpoint

**🔴 RED**: Write test first
```python
# backend/tests/integration/test_moderation_api.py
@pytest.mark.asyncio
async def test_submit_moderation_job_creates_job_and_returns_201(client, auth_headers):
    response = await client.post(
        "/api/v1/moderation/submit",
        json={
            "content_type": "episode",
            "content_id": 123,
            "content_text": "Test content",
            "priority": 5
        },
        headers=auth_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["job_id"] is not None
    assert data["status"] == "pending"
```

**🟢 GREEN**: Implement endpoint
```python
# backend/app/api/v1/moderation.py
@router.post("/moderation/submit", status_code=201)
async def submit_moderation_job(
    request: ModerationSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Validate ownership, submit job, return response
    pass
```

**✅ Tests to Write** (5 tests):
- test_submit_moderation_job_creates_job_and_returns_201
- test_submit_moderation_job_unauthorized_returns_401
- test_submit_moderation_job_not_owner_returns_403
- test_submit_moderation_job_invalid_content_type_returns_400
- test_submit_moderation_job_content_not_found_returns_404

---

#### Task 1.2: List Moderation Jobs Endpoint (Admin)

**🔴 RED**: Write tests for filtering, pagination, sorting

**🟢 GREEN**: Implement with SQLAlchemy query builder

**✅ Tests to Write** (7 tests):
- test_list_moderation_jobs_returns_paginated_results
- test_list_moderation_jobs_filter_by_status_works
- test_list_moderation_jobs_filter_by_content_type_works
- test_list_moderation_jobs_filter_by_flagged_category_works
- test_list_moderation_jobs_not_admin_returns_403
- test_list_moderation_jobs_pagination_works
- test_list_moderation_jobs_sorting_works

---

#### Task 1.3: Get Moderation Job Details Endpoint (Admin)

**🔴 RED**: Write tests for details retrieval

**🟢 GREEN**: Implement with join to content_moderation_results

**✅ Tests to Write** (3 tests):
- test_get_moderation_job_details_returns_full_data
- test_get_moderation_job_details_not_admin_returns_403
- test_get_moderation_job_details_not_found_returns_404

---

### Day 2: Admin Actions & Settings (6 hours)

#### Task 2.1: Approve Moderation Job Endpoint

**🔴 RED**: Test admin override updates result + episode status

**🟢 GREEN**: Implement with transaction (update result, update episode, log audit)

**✅ Tests to Write** (6 tests):
- test_approve_moderation_job_updates_result_and_episode_status
- test_approve_moderation_job_logs_audit_event
- test_approve_moderation_job_not_admin_returns_403
- test_approve_moderation_job_not_found_returns_404
- test_approve_moderation_job_already_approved_returns_400
- test_approve_moderation_job_reason_too_short_returns_422

---

#### Task 2.2: Reject Moderation Job Endpoint

**✅ Tests to Write** (4 tests):
- test_reject_moderation_job_updates_result_and_episode_status
- test_reject_moderation_job_sends_notification_to_user
- test_reject_moderation_job_logs_audit_event
- test_reject_moderation_job_not_admin_returns_403

---

#### Task 2.3: Update Podcast Moderation Settings

**✅ Tests to Write** (5 tests):
- test_update_podcast_moderation_settings_by_owner_succeeds
- test_update_podcast_moderation_settings_by_admin_succeeds
- test_update_podcast_moderation_settings_set_exempt_by_non_admin_returns_403
- test_update_podcast_moderation_settings_not_owner_returns_403
- test_update_podcast_moderation_settings_logs_audit_event

---

### Day 3: Workflow Integration (6 hours)

#### Task 3.1: Integrate Moderation with Episode Generation

**Update**: `backend/app/services/episode_generation_service.py`

```python
async def generate_episode_script(episode_id: int):
    # ... existing script generation ...

    # Check if auto-moderation enabled
    podcast = await db.get(Podcast, episode.podcast_id)

    if podcast.auto_moderation_enabled and not podcast.moderation_exempt:
        # Submit moderation job
        job = await moderation_service.submit_moderation_job(...)

        # Moderate content
        result = await moderation_service.moderate_content(job.job_id)

        if not result.is_approved:
            episode.moderation_status = 'rejected'
            episode.status = 'moderation_failed'
            await send_rejection_notification(episode, result)
            return  # STOP - don't generate audio

        episode.moderation_status = 'approved'

    # Continue to audio generation
    await generate_episode_audio(episode_id)
```

**✅ Tests to Write** (4 tests):
- test_episode_generation_triggers_moderation_if_auto_moderation_enabled
- test_episode_generation_skips_moderation_if_auto_moderation_disabled
- test_episode_generation_stops_if_moderation_rejects
- test_episode_generation_continues_if_moderation_approves

---

#### Task 3.2: User Notification on Rejection

**Create**: `backend/app/services/moderation_notification_service.py`

```python
async def send_rejection_notification(episode: Episode, result: ModerationResult):
    user = await db.get(User, episode.podcast.user_id)

    # Email notification
    await email_service.send_template(
        to=user.email,
        template='moderation_rejection',
        data={
            'episode_title': episode.title,
            'flagged_categories': result.flagged_categories,
            'violation_details': result.violation_details
        }
    )

    # In-app notification
    notification = Notification(
        user_id=user.id,
        type='moderation_rejection',
        message=f'Episode "{episode.title}" rejected due to policy violations',
        data={'episode_id': episode.id, 'job_id': result.job_id}
    )
    db.add(notification)
    await db.commit()
```

---

## Definition of Done Checklist

**API Endpoints**:
- [ ] All 6 endpoints implemented
- [ ] All request/response schemas validated (Pydantic)
- [ ] Error handling comprehensive (401, 403, 404, 400, 422, 500)
- [ ] Audit logging for all actions

**Workflow Integration**:
- [ ] Episode generation triggers moderation
- [ ] Moderation blocks publication if rejected
- [ ] User notifications sent on rejection

**Testing**:
- [ ] Integration test coverage ≥ 85%
- [ ] All tests passing (100%)
- [ ] No linting errors (ruff, mypy)

**Documentation**:
- [ ] docs/api-design.md updated with 6 endpoints
- [ ] OpenAPI spec auto-generated (FastAPI /docs)
- [ ] Implementation report created

---

**BEGIN IMPLEMENTATION. Follow TDD strictly!**
