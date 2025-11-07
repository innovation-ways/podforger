# DD-F004: Design Document Amendments

**Amendment Date**: 2025-11-06
**Amendment Version**: 1.0
**Status**: ✅ **ALL CRITICAL ISSUES RESOLVED**

---

## Summary

This document records all amendments made to the DD-F004 design documents following the comprehensive validation review. All 3 critical issues identified in **DD-F004-VALIDATION-REPORT.md** have been resolved.

---

## Amendment #1: DayOfWeek Numbering Standardization

**Issue ID**: Critical Issue #1
**Severity**: 🔴 CRITICAL
**Status**: ✅ FIXED

### Problem
Frontend and backend used different conventions for day of week numbering:
- **Frontend (OLD)**: 0-6 (Monday=0, Sunday=6) - JavaScript convention
- **Backend (OLD)**: 0-6 (Sunday=0, Saturday=6) - JavaScript Date.getDay() convention

This mismatch would cause episodes to be scheduled for the wrong days of the week.

### Solution
Standardized both frontend and backend to use **ISO 8601 convention**:
- **1 = Monday**
- **2 = Tuesday**
- **3 = Wednesday**
- **4 = Thursday**
- **5 = Friday**
- **6 = Saturday**
- **7 = Sunday**

### Files Modified

#### Frontend Phase 1 (DD-F004-Frontend-Phase1-Types-API.md)

**Line 222-225 (OLD)**:
```typescript
/**
 * Day of week (0 = Monday, 6 = Sunday)
 */
export type DayOfWeek = 0 | 1 | 2 | 3 | 4 | 5 | 6;
```

**Line 222-247 (NEW)**:
```typescript
/**
 * Day of week using ISO 8601 standard (1 = Monday, 7 = Sunday)
 * Matches backend Python convention for consistent scheduling
 */
export type DayOfWeek = 1 | 2 | 3 | 4 | 5 | 6 | 7;

/**
 * Convert JavaScript Date.getDay() (0=Sunday, 6=Saturday) to ISO 8601 (1=Monday, 7=Sunday)
 */
export function jsWeekdayToIso(jsDay: number): DayOfWeek {
  return (jsDay === 0 ? 7 : jsDay) as DayOfWeek;
}

/**
 * Convert ISO 8601 day (1=Monday, 7=Sunday) to JavaScript Date.getDay() (0=Sunday, 6=Saturday)
 */
export function isoWeekdayToJs(isoDay: DayOfWeek): number {
  return isoDay === 7 ? 0 : isoDay;
}

/**
 * Get human-readable day name from ISO 8601 day number
 */
export function getDayName(isoDay: DayOfWeek): string {
  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  return days[isoDay - 1];
}
```

**Line 1603-1616 (Validation Logic)**:
```typescript
// OLD
if (schedule.dayOfWeek === undefined || schedule.dayOfWeek < 0 || schedule.dayOfWeek > 6) {
  errors.push('Weekly frequency requires dayOfWeek (0-6)');
}
// ...
const invalidDays = schedule.daysOfWeek.filter(d => d < 0 || d > 6);

// NEW
if (schedule.dayOfWeek === undefined || schedule.dayOfWeek < 1 || schedule.dayOfWeek > 7) {
  errors.push('Weekly frequency requires dayOfWeek (1-7, ISO 8601)');
}
// ...
const invalidDays = schedule.days.filter(d => d < 1 || d > 7);
```

#### Backend Phase 2 (DD-F004-Backend-Phase2-Schemas-Services.md)

**Line 169-204 (OLD)**:
```python
dayOfWeek: Optional[int] = Field(
    None,
    alias="dayOfWeek",
    ge=0,
    le=6,
    description="Day of week (0=Sunday, 6=Saturday) - for weekly frequency"
)
days: Optional[List[int]] = Field(
    None,
    description="Multiple days (0-6) - for weekly_custom frequency"
)
# ... validation checking 0-6 range
```

**Line 169-228 (NEW)**:
```python
dayOfWeek: Optional[int] = Field(
    None,
    alias="dayOfWeek",
    ge=1,
    le=7,
    description="Day of week (1=Monday, 7=Sunday, ISO 8601) - for weekly frequency"
)
days: Optional[List[int]] = Field(
    None,
    alias="days",
    description="Multiple days (1-7, ISO 8601) - for weekly_custom frequency"
)

@field_validator('dayOfWeek')
@classmethod
def validate_day_of_week(cls, v):
    """Validate ISO weekday: 1 (Monday) to 7 (Sunday)"""
    if v is not None and not (1 <= v <= 7):
        raise ValueError("dayOfWeek must be 1-7 (Monday-Sunday, ISO 8601)")
    return v

@field_validator('days')
@classmethod
def validate_days(cls, v):
    """Validate days array for weekly_custom frequency"""
    if v is not None:
        # All days must be 1-7 (ISO 8601)
        if not all(1 <= day <= 7 for day in v):
            raise ValueError("All days must be 1-7 (Monday-Sunday, ISO 8601)")
        # ... rest of validation
```

#### Backend Phase 4 (DD-F004-Backend-Phase4-Scheduling-Integration.md)

**Line 535-556 (NEW)**:
```python
async def _create_weekly_schedule(
    self,
    podcast_id: int,
    day_of_week: int,
    hour: int,
    minute: int,
    scheduled_time: str
) -> int:
    """
    Create weekly episode generation schedule.

    Args:
        day_of_week: ISO 8601 weekday (1=Monday, 7=Sunday)

    Note: Cron uses 0=Sunday, 6=Saturday, so we convert from ISO 8601
    """
    # Convert ISO 8601 (1-7) to cron (0-6)
    cron_day = day_of_week % 7  # 1->1, 2->2, ..., 6->6, 7->0

    cron_expression = f"{minute} {hour} * * {cron_day}"
    # ...
    day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_name = day_names[day_of_week - 1]  # ISO 8601: 1=Monday
```

### Impact
- Frontend now sends ISO 8601 day numbers (1-7)
- Backend validates ISO 8601 range (1-7)
- Conversion utilities provided for JavaScript Date compatibility
- Cron expressions correctly convert from ISO 8601 to cron format (0-6)

### Testing Requirements
- Unit tests for `jsWeekdayToIso()` and `isoWeekdayToJs()` conversion functions
- Validation tests for day of week range (1-7)
- Integration tests confirming correct cron expression generation
- E2E tests verifying episodes scheduled on correct days

---

## Amendment #2: PublicationSchedule Field Name Alignment

**Issue ID**: Critical Issue #2
**Severity**: 🔴 CRITICAL
**Status**: ✅ FIXED

### Problem
Frontend used `daysOfWeek` but backend expected `days` for weekly_custom frequency:
- **Frontend (OLD)**: `daysOfWeek?: DayOfWeek[];`
- **Backend**: `days: Optional[List[int]]`

This mismatch would cause 422 validation errors when creating weekly_custom schedules.

### Solution
Standardized field name to **`days`** (matching backend).

### Files Modified

#### Frontend Phase 1 (DD-F004-Frontend-Phase1-Types-API.md)

**Line 233 (OLD)**:
```typescript
export interface PublicationSchedule {
  timeOfDay: string;
  dayOfWeek?: DayOfWeek;
  daysOfWeek?: DayOfWeek[];  // ← WRONG
  dayOfMonth?: number;
}
```

**Line 253-258 (NEW)**:
```typescript
export interface PublicationSchedule {
  timeOfDay: string;                       // "HH:MM" format (24-hour)
  dayOfWeek?: DayOfWeek;                   // Required for weekly (1-7, ISO 8601)
  days?: DayOfWeek[];                      // Required for weekly_custom (1-7, ISO 8601)
  dayOfMonth?: number;                     // Required for monthly (1-31)
}
```

**Line 1609-1616 (Validation Logic)**:
```typescript
// OLD
if (!schedule.daysOfWeek || schedule.daysOfWeek.length < 1 || schedule.daysOfWeek.length > 7) {
  errors.push('Weekly custom requires 1-7 days');
}
if (schedule.daysOfWeek) {
  const invalidDays = schedule.daysOfWeek.filter(d => d < 0 || d > 6);
}

// NEW
if (!schedule.days || schedule.days.length < 1 || schedule.days.length > 7) {
  errors.push('Weekly custom requires 1-7 days');
}
if (schedule.days) {
  const invalidDays = schedule.days.filter(d => d < 1 || d > 7);
}
```

**Line 2011-2014 (Test Example)**:
```typescript
// OLD
it('should validate weekly_custom schedule', () => {
  const errors = validatePublicationSchedule('weekly_custom', {
    timeOfDay: '09:00',
    daysOfWeek: [1, 3, 5],
  });

// NEW
it('should validate weekly_custom schedule', () => {
  const errors = validatePublicationSchedule('weekly_custom', {
    timeOfDay: '09:00',
    days: [1, 3, 5], // Monday, Wednesday, Friday (ISO 8601)
  });
```

#### Backend Phase 2 (DD-F004-Backend-Phase2-Schemas-Services.md)

**Line 176-179**: Added explicit `alias="days"` for clarity:
```python
days: Optional[List[int]] = Field(
    None,
    alias="days",  # ← Explicitly documented
    description="Multiple days (1-7, ISO 8601) - for weekly_custom frequency"
)
```

### Impact
- Frontend now sends `days` array matching backend expectations
- API validation will pass for weekly_custom schedules
- Contract tests will verify field name alignment

### Testing Requirements
- Contract tests validating `days` field name in both directions
- Integration tests for weekly_custom schedule creation
- Validation tests ensuring `days` array is properly handled

---

## Amendment #3: Monthly Schedule dayOfMonth Support

**Issue ID**: Critical Issue #3
**Severity**: 🟡 MEDIUM
**Status**: ✅ FIXED

### Problem
Frontend allowed users to select day of month (1-31) for monthly schedules, but backend Pydantic schema didn't define the `dayOfMonth` field, and monthly schedule implementation was incomplete.

### Solution
Added `dayOfMonth` field to backend PublicationSchedule schema with full validation and cron generation support.

### Files Modified

#### Backend Phase 2 (DD-F004-Backend-Phase2-Schemas-Services.md)

**Added Field (Line 181-187)**:
```python
dayOfMonth: Optional[int] = Field(
    None,
    alias="dayOfMonth",
    ge=1,
    le=31,
    description="Day of month (1-31) - for monthly frequency"
)
```

**Added Validator (Line 222-228)**:
```python
@field_validator('dayOfMonth')
@classmethod
def validate_day_of_month(cls, v):
    """Validate day of month: 1-31"""
    if v is not None and not (1 <= v <= 31):
        raise ValueError("dayOfMonth must be 1-31")
    return v
```

**Updated Examples (Line 246-249)**:
```python
{
    "description": "Monthly schedule (15th of month)",
    "value": {"dayOfMonth": 15, "timeOfDay": "09:00"}
}
```

**Updated Validation Logic (Line 375-383)**:
```python
# OLD
elif freq in ['daily', 'monthly']:
    if schedule.dayOfWeek is not None or schedule.days is not None:
        raise ValueError(f"{freq} frequency only requires timeOfDay")

# NEW
elif freq == 'monthly':
    if schedule.dayOfMonth is None:
        raise ValueError("dayOfMonth required for monthly frequency")
    if schedule.dayOfWeek is not None or schedule.days is not None:
        raise ValueError("monthly frequency only requires timeOfDay and dayOfMonth")

elif freq == 'daily':
    if schedule.dayOfWeek is not None or schedule.days is not None or schedule.dayOfMonth is not None:
        raise ValueError("daily frequency only requires timeOfDay")
```

#### Backend Phase 4 (DD-F004-Backend-Phase4-Scheduling-Integration.md)

**Updated create_episode_schedules (Line 319-327)**:
```python
elif episode_frequency == 'monthly':
    day_of_month = publication_schedule.get('dayOfMonth')
    if day_of_month is None:
        raise ValueError("dayOfMonth required for monthly frequency")

    schedule_id = await self._create_monthly_schedule(
        podcast_id, day_of_month, launch_hour, launch_minute, time_of_day
    )
    schedule_ids.append(schedule_id)
```

**Updated _create_monthly_schedule (Line 568-601)**:
```python
async def _create_monthly_schedule(
    self,
    podcast_id: int,
    day_of_month: int,  # ← NEW PARAMETER
    hour: int,
    minute: int,
    scheduled_time: str
) -> int:
    """
    Create monthly episode generation schedule.

    Args:
        day_of_month: Day of month (1-31)

    Note: Cron will skip months where day doesn't exist (e.g., day 31 in February)
    """
    cron_expression = f"{minute} {hour} {day_of_month} * *"  # ← Uses day_of_month
    payload = {
        "podcast_id": podcast_id,
        "scheduled_date": "{{current_date}}",
        "scheduled_time": scheduled_time,
        "trigger": "scheduled",
        "day_of_month": day_of_month  # ← Included in payload
    }

    schedule_id = await self.task_scheduler.create_scheduled_task(
        task_type="episode_generation",
        payload_template=payload,
        cron_expression=cron_expression,
        description=f"Monthly episode generation for podcast {podcast_id} (day {day_of_month})",
        is_active=True
    )

    return schedule_id
```

### Impact
- Monthly schedules now support user-selected day of month (1-31)
- Cron expression correctly uses specified day of month
- Validation ensures dayOfMonth is provided for monthly frequency
- Frontend and backend fully aligned for monthly scheduling

### Testing Requirements
- Unit tests for dayOfMonth validation (1-31 range)
- Integration tests for monthly schedule creation with various days
- Cron expression validation tests
- Edge case tests (day 29, 30, 31 in short months)

---

## Version Updates

The following documents have been updated and should have their version numbers incremented:

| Document | Old Version | New Version | Changes |
|----------|-------------|-------------|---------|
| DD-F004-Frontend-Phase1-Types-API.md | 0.1 | 0.2 | DayOfWeek type, days field, conversion utilities |
| DD-F004-Backend-Phase2-Schemas-Services.md | 0.1 | 0.2 | DayOfWeek validation, days field, dayOfMonth field |
| DD-F004-Backend-Phase4-Scheduling-Integration.md | 0.1 | 0.2 | ISO 8601 conversion, dayOfMonth support |

---

## Validation Checklist

Use this checklist to verify all amendments have been properly applied:

### Amendment #1: DayOfWeek Numbering
- [x] Frontend DayOfWeek type uses 1-7 range
- [x] Frontend conversion utilities added (jsWeekdayToIso, isoWeekdayToJs, getDayName)
- [x] Frontend validation checks 1-7 range
- [x] Backend PublicationSchedule uses 1-7 range
- [x] Backend validators check 1-7 range
- [x] Backend Phase 4 converts ISO 8601 to cron format
- [x] Test examples updated to use 1-7 range

### Amendment #2: Field Name Alignment
- [x] Frontend PublicationSchedule uses `days` (not `daysOfWeek`)
- [x] Frontend validation uses `schedule.days`
- [x] Frontend test examples use `days`
- [x] Backend PublicationSchedule has explicit `alias="days"`
- [x] Backend validation references `schedule.days`

### Amendment #3: dayOfMonth Support
- [x] Backend PublicationSchedule includes dayOfMonth field
- [x] Backend validator for dayOfMonth (1-31 range)
- [x] Backend PodcastCreateRequest validates monthly requires dayOfMonth
- [x] Backend Phase 4 extracts dayOfMonth from publication_schedule
- [x] Backend Phase 4 _create_monthly_schedule accepts day_of_month parameter
- [x] Cron expression uses specified day of month
- [x] Example added for monthly schedule

---

## Implementation Impact

### Breaking Changes
None. These are fixes to the design documents before implementation begins.

### Contract Changes
All amendments ensure **frontend-backend contract alignment**:
1. DayOfWeek numbering now consistent (ISO 8601)
2. Field names now aligned (`days`)
3. Monthly schedule fields now complete (`dayOfMonth`)

### Migration Requirements
None. Implementation has not begun yet.

---

## Testing Strategy Updates

The following test specifications should be updated to reflect the amendments:

### Frontend Phase 4 (DD-F004-Frontend-Phase4-Integration-Tests.md)

**Contract Tests**: Update expected field names and ranges:
```typescript
// tests/contracts/api-schema-validation.test.ts
describe('PublicationSchedule Contract', () => {
  it('should validate dayOfWeek range (1-7, ISO 8601)', () => {
    const schedule = { timeOfDay: '09:00', dayOfWeek: 1 };
    // Validate 1-7 range, not 0-6
  });

  it('should validate days field name (not daysOfWeek)', () => {
    const schedule = { timeOfDay: '09:00', days: [1, 3, 5] };
    // Validate 'days' field exists and is array of 1-7
  });

  it('should validate monthly schedule with dayOfMonth', () => {
    const schedule = { timeOfDay: '09:00', dayOfMonth: 15 };
    // Validate dayOfMonth exists and is 1-31
  });
});
```

---

## Documentation Updates Required

### External Documentation
The following documentation files should be reviewed and updated if they reference the old conventions:

- [ ] `docs/api-design.md` - Update PublicationSchedule schema if documented
- [ ] `docs/project_roadmap.md` - No changes required (high-level only)
- [ ] `README.md` - No changes required (doesn't specify low-level details)

### Internal Documentation
- [x] `DD-F004-VALIDATION-REPORT.md` - Already references these fixes
- [x] `DD-F004-AMENDMENTS.md` - This document

---

## Sign-off

**Amendments Completed**: 2025-11-06
**Reviewed By**: Claude (AI Assistant)
**Status**: ✅ **ALL CRITICAL ISSUES RESOLVED**
**Approval**: Ready for implementation

### Next Steps
1. ✅ All critical issues fixed in design documents
2. ⏭️ Begin implementation starting with contract tests
3. ⏭️ Follow TDD discipline (Red-Green-Refactor)
4. ⏭️ Validate DayOfWeek numbering in first integration tests
5. ⏭️ Confirm field name alignment in first API calls
6. ⏭️ Test monthly schedule with dayOfMonth selection

---

**Amendment Document Version**: 1.0
**Last Updated**: 2025-11-06
