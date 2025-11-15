# AI Agent Prompt: Update Schedules API Backend Pydantic Models

**Contract**: `api-contracts/v1/schedules-api.yaml`

## Key Field Mappings
- `schedule_id` → `scheduleId`
- `podcast_id` → `podcastId`
- `cron_expression` → `cronExpression`
- `next_run_at` → `nextRunAt`
- `last_run_at` → `lastRunAt`
- `is_active` → `isActive`
- `created_date` → `createdDate`

## Files to Update
- `backend/app/schemas/schedule.py`

## Reference
- **Report**: `docs/reports/contract-extraction/schedules-backend-updates.md`
