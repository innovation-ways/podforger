# Design Document: F046-Part1 - Creator Analytics Dashboard: Database Schema & Event Tracking

**Feature ID**: F046-Part1
**Feature Name**: Creator Analytics Dashboard - Database Schema & Event Tracking Infrastructure
**Priority**: HIGH (Pro Tier Feature)
**Effort Estimate**: Medium (3-4 days)
**Dependencies**: None (builds on existing database schema)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning
**Related Features**: F046-Part2 (Backend Services), F046-Part3 (Frontend Dashboard)

---

## 1. Overview

### 1.1 Purpose

Implement the foundational database schema and event tracking infrastructure for the Creator Analytics Dashboard, enabling Pro users to track podcast performance, understand their audience, and optimize content.

### 1.2 Problem Statement

**Current State**:
- PodForger generates podcast episodes but provides ZERO analytics to creators
- No visibility into podcast performance (plays, downloads, completion rates)
- No audience insights (demographics, geography, devices)
- No content optimization data (which topics/casters perform best)
- Creators have no way to measure ROI or improve their podcasts

**Consequences Without Analytics**:
1. **Blind Content Creation**: Creators don't know what resonates with listeners
2. **Missed Optimization Opportunities**: Can't improve based on data
3. **No Competitive Feature**: Other podcast platforms offer comprehensive analytics
4. **Limited Pro Tier Value**: Analytics is a key premium feature
5. **Poor User Retention**: Creators may churn without insights

### 1.3 Goals

**Primary Goals**:
- Design robust analytics database schema for event tracking
- Implement event tracking infrastructure for capturing listener behavior
- Store raw analytics events with minimal performance overhead
- Enable aggregation of analytics data into actionable insights
- Support time-series queries for trend analysis

**Secondary Goals**:
- Privacy-compliant data collection (GDPR, CCPA)
- Efficient storage with automatic data retention policies
- Support for future real-time analytics
- Foundation for A/B testing and experimentation

### 1.4 Non-Goals

- **Analytics visualization** (F046-Part3 - Frontend Dashboard)
- **Analytics API endpoints** (F046-Part2 - Backend Services)
- **Real-time WebSocket updates** (F046-Part3 - optional feature)
- **Third-party analytics integrations** (Spotify, Apple Podcasts - future phase)
- **Podcast discovery algorithm** (separate feature)

### 1.5 Success Criteria

✅ All analytics tables created with proper indexes
✅ Event tracking service captures plays, downloads, listens
✅ Raw events stored with < 10ms latency overhead
✅ Alembic migration runs successfully
✅ `docs/db_datamodel.md` updated with new schema
✅ 85%+ test coverage for models and event tracking
✅ Database constraints prevent invalid data
✅ Privacy compliance: IP addresses hashed, PII minimized
✅ Data retention policy implemented (90 days raw events, 2 years aggregated)
✅ Supports queries for common analytics patterns (time-series, aggregations)

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `analytics_events`

**Description**: Raw event tracking for all listener interactions (plays, downloads, listens)

**Purpose**: Foundation for all analytics - stores every listener interaction for aggregation

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| event_id | BIGINT (PK) | NO | auto | Primary key (BIGSERIAL for high volume) |
| event_type | VARCHAR(50) | NO | - | Event type: 'play', 'download', 'listen_start', 'listen_progress', 'listen_complete' |
| episode_id | INTEGER (FK) | NO | - | Foreign key to episodes |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts (denormalized for query performance) |
| session_id | UUID | YES | NULL | Unique session identifier (track multi-episode sessions) |
| listener_id | UUID | YES | NULL | Anonymous listener identifier (cookie/fingerprint) |
| user_id | INTEGER (FK) | YES | NULL | Authenticated user ID (if logged in) |
| ip_address_hash | VARCHAR(64) | YES | NULL | SHA-256 hash of IP address (privacy) |
| user_agent | TEXT | YES | NULL | Browser/app user agent string |
| device_type | VARCHAR(50) | YES | NULL | Device type: 'desktop', 'mobile', 'tablet', 'smart_speaker' |
| platform | VARCHAR(50) | YES | NULL | Platform: 'web', 'ios', 'android', 'spotify', 'apple_podcasts' |
| country_code | CHAR(2) | YES | NULL | ISO 3166-1 alpha-2 country code (from IP geolocation) |
| region | VARCHAR(100) | YES | NULL | State/province/region name |
| city | VARCHAR(100) | YES | NULL | City name |
| referrer_url | TEXT | YES | NULL | HTTP referrer (where listener came from) |
| playback_position_seconds | INTEGER | YES | NULL | Current playback position (for listen_progress events) |
| playback_duration_seconds | INTEGER | YES | NULL | Total time listened in this session |
| completion_percentage | INTEGER | YES | 0 | Percentage of episode completed (0-100) |
| listen_quality | VARCHAR(20) | YES | NULL | Quality: 'low', 'medium', 'high' (for skipping detection) |
| event_timestamp | TIMESTAMP WITH TIME ZONE | NO | now() | When event occurred (ISO 8601) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | When event was recorded in DB |

**Indexes**:
- PRIMARY KEY: `pk_analytics_events` on (event_id)
- INDEX: `idx_analytics_events_episode` on (episode_id, event_timestamp DESC) - Episode performance queries
- INDEX: `idx_analytics_events_podcast` on (podcast_id, event_timestamp DESC) - Podcast performance queries
- INDEX: `idx_analytics_events_session` on (session_id, event_timestamp) - Session tracking
- INDEX: `idx_analytics_events_type_timestamp` on (event_type, event_timestamp DESC) - Event type analysis
- INDEX: `idx_analytics_events_listener` on (listener_id, event_timestamp DESC) - Listener behavior tracking
- PARTIAL INDEX: `idx_analytics_events_recent` on (event_timestamp DESC) WHERE event_timestamp > NOW() - INTERVAL '7 days' - Recent events optimization

**Constraints**:
- CHECK: `ck_analytics_events_event_type` - event_type IN ('play', 'download', 'listen_start', 'listen_progress', 'listen_complete', 'skip', 'seek')
- CHECK: `ck_analytics_events_device_type` - device_type IN ('desktop', 'mobile', 'tablet', 'smart_speaker', 'unknown') OR device_type IS NULL
- CHECK: `ck_analytics_events_platform` - platform IN ('web', 'ios', 'android', 'spotify', 'apple_podcasts', 'rss', 'unknown') OR platform IS NULL
- CHECK: `ck_analytics_events_completion_percentage` - completion_percentage >= 0 AND completion_percentage <= 100

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- user_id → users(user_id) ON DELETE SET NULL

**Partitioning Strategy** (future optimization):
- Partition by event_timestamp (monthly partitions)
- Enables efficient data retention and archival

**Data Retention**:
- Raw events: 90 days (then aggregate and delete)
- Aggregated metrics: 2 years
- Background job: Daily cleanup of events older than 90 days

---

#### Table: `listener_sessions`

**Description**: Session-level aggregation of listener behavior

**Purpose**: Track multi-episode listening sessions, session duration, and engagement

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| session_id | UUID (PK) | NO | - | Unique session identifier |
| listener_id | UUID | YES | NULL | Anonymous listener identifier |
| user_id | INTEGER (FK) | YES | NULL | Authenticated user ID (if logged in) |
| podcast_id | INTEGER (FK) | YES | NULL | Primary podcast listened to in session |
| session_start | TIMESTAMP WITH TIME ZONE | NO | - | Session start timestamp |
| session_end | TIMESTAMP WITH TIME ZONE | YES | NULL | Session end timestamp (NULL if ongoing) |
| session_duration_seconds | INTEGER | YES | 0 | Total session duration |
| episodes_played | INTEGER | NO | 0 | Number of episodes played in session |
| total_listen_time_seconds | INTEGER | NO | 0 | Total time spent listening (excluding pauses) |
| device_type | VARCHAR(50) | YES | NULL | Primary device type for session |
| platform | VARCHAR(50) | YES | NULL | Primary platform for session |
| country_code | CHAR(2) | YES | NULL | ISO 3166-1 alpha-2 country code |
| ip_address_hash | VARCHAR(64) | YES | NULL | SHA-256 hash of IP address |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_listener_sessions` on (session_id)
- INDEX: `idx_listener_sessions_listener` on (listener_id, session_start DESC)
- INDEX: `idx_listener_sessions_podcast` on (podcast_id, session_start DESC)
- INDEX: `idx_listener_sessions_start` on (session_start DESC)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE SET NULL
- podcast_id → podcasts(podcast_id) ON DELETE SET NULL

**Triggers**:
- `update_listener_sessions_updated_at` - Auto-update updated_at on UPDATE

---

#### Table: `podcast_analytics_daily`

**Description**: Daily aggregated podcast-level analytics metrics

**Purpose**: Pre-computed daily metrics for fast dashboard queries

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| id | BIGINT (PK) | NO | auto | Primary key |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts |
| date | DATE | NO | - | Analytics date (UTC) |
| total_plays | INTEGER | NO | 0 | Total play events |
| total_downloads | INTEGER | NO | 0 | Total download events |
| total_listen_time_seconds | BIGINT | NO | 0 | Total listen time across all episodes |
| unique_listeners | INTEGER | NO | 0 | Count of distinct listener_ids |
| new_listeners | INTEGER | NO | 0 | First-time listeners on this date |
| returning_listeners | INTEGER | NO | 0 | Listeners who listened before |
| average_completion_rate | DECIMAL(5,2) | YES | NULL | Average completion percentage |
| average_listen_duration_seconds | INTEGER | YES | NULL | Average listen duration per session |
| total_sessions | INTEGER | NO | 0 | Total listening sessions |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_podcast_analytics_daily` on (id)
- UNIQUE: `uq_podcast_analytics_daily_podcast_date` on (podcast_id, date)
- INDEX: `idx_podcast_analytics_daily_date` on (date DESC)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

**Aggregation**:
- Populated by scheduled background job (runs hourly for current day, daily for historical)

---

#### Table: `episode_analytics_daily`

**Description**: Daily aggregated episode-level analytics metrics

**Purpose**: Pre-computed daily metrics per episode for performance analysis

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| id | BIGINT (PK) | NO | auto | Primary key |
| episode_id | INTEGER (FK) | NO | - | Foreign key to episodes |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts (denormalized) |
| date | DATE | NO | - | Analytics date (UTC) |
| total_plays | INTEGER | NO | 0 | Total play events |
| total_downloads | INTEGER | NO | 0 | Total download events |
| total_listen_time_seconds | BIGINT | NO | 0 | Total listen time |
| unique_listeners | INTEGER | NO | 0 | Count of distinct listener_ids |
| average_completion_rate | DECIMAL(5,2) | YES | NULL | Average completion percentage (0-100) |
| completion_rate_0_25 | INTEGER | NO | 0 | Listeners who completed 0-25% |
| completion_rate_25_50 | INTEGER | NO | 0 | Listeners who completed 25-50% |
| completion_rate_50_75 | INTEGER | NO | 0 | Listeners who completed 50-75% |
| completion_rate_75_100 | INTEGER | NO | 0 | Listeners who completed 75-100% |
| drop_off_points_json | JSONB | YES | NULL | Drop-off analysis (positions where listeners stopped) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_episode_analytics_daily` on (id)
- UNIQUE: `uq_episode_analytics_daily_episode_date` on (episode_id, date)
- INDEX: `idx_episode_analytics_daily_podcast` on (podcast_id, date DESC)
- INDEX: `idx_episode_analytics_daily_date` on (date DESC)

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

---

#### Table: `listener_demographics`

**Description**: Aggregated listener demographic data

**Purpose**: Store demographic breakdowns for podcasts (geography, device, platform)

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| id | BIGINT (PK) | NO | auto | Primary key |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts |
| date | DATE | NO | - | Analytics date (UTC) |
| country_code | CHAR(2) | YES | NULL | ISO 3166-1 alpha-2 country code |
| region | VARCHAR(100) | YES | NULL | State/province/region |
| city | VARCHAR(100) | YES | NULL | City name |
| device_type | VARCHAR(50) | YES | NULL | Device type |
| platform | VARCHAR(50) | YES | NULL | Platform |
| listener_count | INTEGER | NO | 0 | Number of unique listeners |
| listen_time_seconds | BIGINT | NO | 0 | Total listen time for this demographic |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |

**Indexes**:
- PRIMARY KEY: `pk_listener_demographics` on (id)
- INDEX: `idx_listener_demographics_podcast_date` on (podcast_id, date DESC)
- INDEX: `idx_listener_demographics_country` on (podcast_id, country_code, date DESC)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

---

#### Table: `engagement_metrics`

**Description**: Listener engagement and retention analysis

**Purpose**: Track listener retention, repeat listens, and loyalty metrics

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| id | BIGINT (PK) | NO | auto | Primary key |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts |
| listener_id | UUID | NO | - | Anonymous listener identifier |
| first_listen_date | DATE | NO | - | Date of first listen |
| last_listen_date | DATE | NO | - | Date of most recent listen |
| total_episodes_listened | INTEGER | NO | 0 | Total episodes listened to |
| total_listen_time_seconds | BIGINT | NO | 0 | Total listen time across all episodes |
| average_completion_rate | DECIMAL(5,2) | YES | NULL | Average completion rate |
| days_active | INTEGER | NO | 0 | Number of distinct days with listening activity |
| listener_status | VARCHAR(20) | NO | 'new' | Status: 'new', 'active', 'at_risk', 'churned' |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_engagement_metrics` on (id)
- UNIQUE: `uq_engagement_metrics_podcast_listener` on (podcast_id, listener_id)
- INDEX: `idx_engagement_metrics_status` on (podcast_id, listener_status)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

**Listener Status Rules**:
- `new`: First listen within last 7 days, < 3 episodes
- `active`: Listened within last 14 days
- `at_risk`: Last listen 14-30 days ago
- `churned`: Last listen > 30 days ago

---

#### Table: `content_performance`

**Description**: Performance analysis for topics and casters

**Purpose**: Identify which topics/casters drive engagement

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| id | BIGINT (PK) | NO | auto | Primary key |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts |
| analysis_type | VARCHAR(20) | NO | - | Type: 'topic' or 'caster' |
| topic_id | INTEGER (FK) | YES | NULL | Foreign key to topics (if type='topic') |
| caster_id | INTEGER (FK) | YES | NULL | Foreign key to casters (if type='caster') |
| topic_title | VARCHAR(300) | YES | NULL | Topic title (denormalized for deleted topics) |
| caster_name | VARCHAR(200) | YES | NULL | Caster name (denormalized) |
| episodes_count | INTEGER | NO | 0 | Number of episodes featuring this topic/caster |
| total_plays | INTEGER | NO | 0 | Total plays across all episodes |
| total_listen_time_seconds | BIGINT | NO | 0 | Total listen time |
| average_completion_rate | DECIMAL(5,2) | YES | NULL | Average completion rate |
| unique_listeners | INTEGER | NO | 0 | Total unique listeners |
| performance_score | DECIMAL(5,2) | YES | NULL | Performance score (0-100, weighted metric) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_content_performance` on (id)
- INDEX: `idx_content_performance_podcast_type` on (podcast_id, analysis_type)
- INDEX: `idx_content_performance_topic` on (topic_id) WHERE topic_id IS NOT NULL
- INDEX: `idx_content_performance_caster` on (caster_id) WHERE caster_id IS NOT NULL

**Constraints**:
- CHECK: `ck_content_performance_analysis_type` - analysis_type IN ('topic', 'caster')
- CHECK: `ck_content_performance_topic_xor_caster` - (topic_id IS NOT NULL AND caster_id IS NULL) OR (topic_id IS NULL AND caster_id IS NOT NULL)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- topic_id → topics(topic_id) ON DELETE SET NULL
- caster_id → casters(caster_id) ON DELETE SET NULL

**Performance Score Calculation**:
```sql
performance_score = (
    0.3 * normalized_completion_rate +
    0.3 * normalized_listen_time +
    0.2 * normalized_unique_listeners +
    0.2 * normalized_plays
) * 100
```

---

### 2.2 Modified Tables

**No existing table modifications required.**

All analytics data stored in new dedicated tables to avoid schema pollution.

---

### 2.3 Seed Data

**No seed data required** for analytics tables.

Analytics tables are populated by:
1. Real-time event tracking (analytics_events)
2. Scheduled aggregation jobs (daily metrics)

---

### 2.4 Migration Required

**Alembic Migration**: `backend/alembic/versions/2025_11_09_HHMM_f046_part1_analytics_schema.py`

**Migration Tasks**:
1. Create all 7 analytics tables
2. Create all indexes (including partial indexes)
3. Create all foreign keys with ON DELETE constraints
4. Create update triggers for listener_sessions
5. Verify migration with `alembic upgrade head`
6. Verify rollback with `alembic downgrade -1`

**Rollback Safety**:
- All analytics tables are independent (no FK dependencies from existing tables)
- Safe to drop without impacting core functionality
- Migration is fully reversible

---

## 3. Event Tracking Service

### 3.1 Event Tracking Architecture

**Service**: `backend/app/services/analytics_event_tracker.py`

**Purpose**: Capture listener events with minimal latency overhead

**Key Methods**:
```python
class AnalyticsEventTracker:
    async def track_play_event(
        self,
        episode_id: int,
        request: Request,
        listener_id: Optional[UUID] = None
    ) -> None:
        """Track episode play event"""

    async def track_download_event(
        self,
        episode_id: int,
        request: Request,
        listener_id: Optional[UUID] = None
    ) -> None:
        """Track episode download event"""

    async def track_listen_progress(
        self,
        episode_id: int,
        session_id: UUID,
        position_seconds: int,
        listener_id: Optional[UUID] = None
    ) -> None:
        """Track playback progress (sent every 30 seconds)"""

    async def track_listen_complete(
        self,
        episode_id: int,
        session_id: UUID,
        completion_percentage: int,
        total_listen_time_seconds: int,
        listener_id: Optional[UUID] = None
    ) -> None:
        """Track episode completion"""
```

**Event Capture Flow**:
```
User Action → Frontend Event → API Endpoint → Event Tracker → analytics_events table
```

**Privacy Implementation**:
- IP addresses hashed with SHA-256 before storage
- Listener IDs are anonymous UUIDs (cookie-based, no PII)
- User agent strings stored but not linked to PII
- GDPR-compliant: Users can request data deletion

**Performance Optimization**:
- Async insert (non-blocking)
- Batch inserts for high-volume events (optional)
- Minimal validation (defer to database constraints)
- Target: < 10ms overhead per event

---

## 4. Seed Data Requirements

**Not applicable** - Analytics tables populated by real events and aggregation jobs.

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for:
- SQLAlchemy models
- Event tracking service
- Database constraints

### 5.2 Unit Tests

**File**: `backend/tests/unit/models/test_analytics_models.py`

**Test Cases** (40+ tests):

#### Analytics Event Model Tests (15 tests):
1. `test_analytics_event_create_with_required_fields`
2. `test_analytics_event_event_type_constraint_valid`
3. `test_analytics_event_event_type_constraint_invalid_raises`
4. `test_analytics_event_device_type_constraint_valid`
5. `test_analytics_event_platform_constraint_valid`
6. `test_analytics_event_completion_percentage_range_0_to_100`
7. `test_analytics_event_completion_percentage_negative_raises`
8. `test_analytics_event_completion_percentage_over_100_raises`
9. `test_analytics_event_foreign_key_episode_cascade_delete`
10. `test_analytics_event_foreign_key_podcast_cascade_delete`
11. `test_analytics_event_foreign_key_user_set_null_delete`
12. `test_analytics_event_timestamp_defaults_to_now`
13. `test_analytics_event_session_id_nullable`
14. `test_analytics_event_ip_hash_64_char_sha256`
15. `test_analytics_event_country_code_2_char_iso`

#### Listener Session Model Tests (10 tests):
1. `test_listener_session_create_with_uuid_pk`
2. `test_listener_session_duration_calculated_from_start_end`
3. `test_listener_session_updated_at_trigger_fires`
4. `test_listener_session_foreign_key_user_set_null`
5. `test_listener_session_foreign_key_podcast_set_null`
6. `test_listener_session_episodes_played_defaults_zero`
7. `test_listener_session_listen_time_defaults_zero`
8. `test_listener_session_end_nullable_for_ongoing`
9. `test_listener_session_device_type_nullable`
10. `test_listener_session_country_code_2_char`

#### Aggregated Analytics Model Tests (15 tests):
1. `test_podcast_analytics_daily_unique_constraint_podcast_date`
2. `test_podcast_analytics_daily_default_zeros`
3. `test_podcast_analytics_daily_completion_rate_decimal_5_2`
4. `test_podcast_analytics_daily_foreign_key_cascade`
5. `test_episode_analytics_daily_unique_constraint_episode_date`
6. `test_episode_analytics_daily_completion_buckets_integers`
7. `test_episode_analytics_daily_drop_off_points_jsonb`
8. `test_listener_demographics_country_code_nullable`
9. `test_listener_demographics_listener_count_not_null`
10. `test_engagement_metrics_unique_podcast_listener`
11. `test_engagement_metrics_status_constraint_valid`
12. `test_engagement_metrics_status_default_new`
13. `test_content_performance_analysis_type_constraint`
14. `test_content_performance_topic_xor_caster_constraint_valid`
15. `test_content_performance_topic_xor_caster_constraint_invalid_raises`

---

**File**: `backend/tests/unit/services/test_analytics_event_tracker.py`

**Test Cases** (30+ tests):

#### Event Tracking Tests (20 tests):
1. `test_track_play_event_inserts_analytics_event`
2. `test_track_play_event_with_authenticated_user`
3. `test_track_play_event_with_anonymous_listener`
4. `test_track_play_event_extracts_ip_from_request`
5. `test_track_play_event_hashes_ip_address_sha256`
6. `test_track_play_event_extracts_user_agent`
7. `test_track_play_event_parses_device_type_from_user_agent`
8. `test_track_play_event_parses_platform_from_user_agent`
9. `test_track_download_event_inserts_with_download_type`
10. `test_track_listen_progress_records_position`
11. `test_track_listen_progress_updates_session`
12. `test_track_listen_complete_records_completion_percentage`
13. `test_track_listen_complete_calculates_percentage_correctly`
14. `test_track_event_with_invalid_episode_id_raises`
15. `test_track_event_async_non_blocking`
16. `test_track_event_performance_under_10ms`
17. `test_track_event_denormalizes_podcast_id`
18. `test_track_event_geolocation_from_ip`
19. `test_track_event_referrer_url_from_request`
20. `test_track_event_session_id_generated_if_missing`

#### Privacy Tests (5 tests):
1. `test_ip_address_never_stored_plaintext`
2. `test_ip_hash_consistent_for_same_ip`
3. `test_listener_id_anonymous_uuid`
4. `test_no_pii_in_event_data`
5. `test_user_agent_sanitized_no_email_phone`

#### Error Handling Tests (5 tests):
1. `test_track_event_database_error_logged_not_raised`
2. `test_track_event_invalid_data_raises_validation_error`
3. `test_track_event_missing_required_fields_raises`
4. `test_track_event_network_timeout_handled_gracefully`
5. `test_track_event_rollback_on_constraint_violation`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_analytics_tracking_e2e.py`

**Test Cases** (15+ tests):

1. `test_play_event_creates_analytics_event_in_db`
2. `test_multiple_play_events_same_episode_tracked_separately`
3. `test_listen_session_created_on_first_event`
4. `test_listen_session_updated_on_subsequent_events`
5. `test_listen_complete_calculates_completion_percentage`
6. `test_analytics_events_queryable_by_episode`
7. `test_analytics_events_queryable_by_podcast`
8. `test_analytics_events_queryable_by_date_range`
9. `test_analytics_events_foreign_key_cascade_on_episode_delete`
10. `test_analytics_events_user_null_on_user_delete`
11. `test_listener_session_tracks_multi_episode_listening`
12. `test_geolocation_stored_from_ip_lookup`
13. `test_device_type_parsed_from_user_agent`
14. `test_event_tracking_high_volume_no_data_loss` (100 events/second)
15. `test_migration_upgrade_and_downgrade_successful`

---

### 5.4 Performance Tests

**File**: `backend/tests/performance/test_analytics_event_performance.py`

**Test Cases** (5+ tests):

1. `test_track_event_latency_under_10ms`
2. `test_bulk_event_insert_1000_events_under_1_second`
3. `test_query_recent_events_partial_index_fast`
4. `test_query_episode_analytics_aggregated_fast`
5. `test_concurrent_event_tracking_no_deadlocks`

---

## 6. Security Considerations

### 6.1 Privacy Compliance

**GDPR Compliance**:
- ✅ **Data Minimization**: Only collect necessary analytics data
- ✅ **Anonymization**: IP addresses hashed, listener IDs anonymous
- ✅ **Right to Erasure**: Support DELETE analytics_events WHERE listener_id = ?
- ✅ **Data Retention**: Automatic 90-day cleanup of raw events
- ✅ **Transparency**: Privacy policy documents analytics collection

**CCPA Compliance**:
- ✅ **Do Not Track**: Respect DNT header (no tracking if set)
- ✅ **Opt-Out**: Users can opt out of analytics via settings
- ✅ **Data Disclosure**: Users can export their analytics data

### 6.2 Security Best Practices

**Data Protection**:
- ✅ IP addresses hashed with SHA-256 before storage
- ✅ No PII stored in analytics_events table
- ✅ User agent strings sanitized (remove email, phone patterns)
- ✅ Listener IDs are anonymous UUIDs (not linked to users table)

**Access Control**:
- ✅ Analytics data only accessible to podcast owner (user_id check)
- ✅ No public API for analytics (Pro tier gated)
- ✅ Admin analytics access logged in audit_logs

**SQL Injection Prevention**:
- ✅ All queries use parameterized SQLAlchemy ORM
- ✅ No raw SQL string concatenation
- ✅ Input validation on all event fields

### 6.3 Threat Mitigation

| Threat | Mitigation |
|--------|------------|
| **Analytics spam** | Rate limiting on event endpoints (100 events/min per IP) |
| **Bot inflation** | User agent filtering, CAPTCHA on public episodes |
| **Data scraping** | No public analytics API, owner-only access |
| **PII exposure** | Hash IPs, anonymize listener IDs, no email/phone in events |

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Event insert latency** | < 10ms | P95 |
| **Bulk insert throughput** | > 1000 events/sec | Sustained |
| **Query performance (recent events)** | < 100ms | Partial index optimization |
| **Aggregation job duration** | < 5 minutes | Daily aggregation |
| **Storage growth** | ~500MB/month per 10K listeners | Estimate |

### 7.2 Optimization Strategies

**1. Partial Indexes for Recent Events**:
```sql
CREATE INDEX idx_analytics_events_recent
ON analytics_events(event_timestamp DESC)
WHERE event_timestamp > NOW() - INTERVAL '7 days';
```

**2. Denormalized podcast_id**:
- Store podcast_id in analytics_events (alongside episode_id)
- Enables podcast-level queries without JOIN
- Trade: slight storage increase for 10x query speed

**3. BIGINT for High-Volume Primary Keys**:
- analytics_events uses BIGSERIAL (BIGINT auto-increment)
- Supports > 9 quintillion events (future-proof)

**4. Async Event Tracking**:
- Event tracking is async (non-blocking)
- No impact on episode playback latency
- Failed events logged but don't break user experience

**5. Batch Aggregation**:
- Daily aggregation runs in background (scheduled task)
- Pre-compute metrics for fast dashboard queries
- Raw events queried only for detailed drill-downs

**6. Data Archival**:
- Raw events deleted after 90 days
- Aggregated metrics retained for 2 years
- Optional: Archive to S3 for long-term storage

---

## 8. Implementation Notes

### 8.1 Migration Checklist

**Pre-Migration**:
- [ ] Review all table definitions
- [ ] Verify index strategy for query patterns
- [ ] Test migration in development environment
- [ ] Backup production database (if applicable)

**Migration Execution**:
- [ ] Run `alembic upgrade head`
- [ ] Verify all tables created: `\dt analytics_*` in psql
- [ ] Verify all indexes created: `\di analytics_*`
- [ ] Test foreign key constraints
- [ ] Test check constraints

**Post-Migration**:
- [ ] Update `docs/db_datamodel.md` (table count, analytics section)
- [ ] Update `CLAUDE.md` (reference F046-Part1 completion)
- [ ] Run full test suite: `pytest backend/tests/unit/models/test_analytics_models.py`
- [ ] Verify migration rollback: `alembic downgrade -1`

### 8.2 Event Tracking Implementation Order

**Phase 1: Core Event Tracking** (Days 1-2):
1. Create analytics_events table migration
2. Implement AnalyticsEventTracker service
3. Add track_play_event and track_download_event methods
4. Test event insertion with unit tests

**Phase 2: Session Tracking** (Day 2):
1. Create listener_sessions table migration
2. Implement session creation and update logic
3. Add track_listen_progress and track_listen_complete
4. Test session tracking with integration tests

**Phase 3: Aggregated Metrics** (Day 3):
1. Create daily analytics tables (podcast_analytics_daily, episode_analytics_daily)
2. Create demographic and engagement tables
3. Test aggregation table structure
4. Prepare for background aggregation job (Part 2)

**Phase 4: Testing & Documentation** (Day 4):
1. Complete all unit tests (40+ tests)
2. Complete integration tests (15+ tests)
3. Performance testing (event insert benchmarks)
4. Update db_datamodel.md documentation

### 8.3 Privacy Implementation Checklist

- [ ] IP hashing implemented (SHA-256)
- [ ] Listener ID anonymization (UUID)
- [ ] User agent sanitization (remove PII patterns)
- [ ] Data retention policy implemented (90-day cleanup)
- [ ] GDPR data export endpoint (future: Part 2)
- [ ] GDPR data deletion endpoint (future: Part 2)
- [ ] Privacy policy updated with analytics disclosure

### 8.4 Performance Testing Checklist

- [ ] Event insert latency < 10ms (P95)
- [ ] Bulk insert 1000 events/sec
- [ ] Query recent events < 100ms
- [ ] Partial index verified working
- [ ] Concurrent event tracking (no deadlocks)
- [ ] Database connection pool not exhausted

---

## 9. Dependencies

### 9.1 Python Libraries

**New Dependencies**:
```toml
# pyproject.toml additions
[tool.poetry.dependencies]
user-agents = "^2.2.0"  # User agent parsing
geoip2 = "^4.7.0"       # IP geolocation (optional, for city/region)
```

**Existing Dependencies** (already in project):
- SQLAlchemy 2.0+
- Alembic
- asyncpg
- FastAPI
- Pydantic

### 9.2 External Services

**GeoIP Database** (optional):
- MaxMind GeoLite2 City Database (free)
- For IP → Country/Region/City lookup
- Alternative: Use Cloudflare headers (CF-IPCountry)

---

## 10. Future Enhancements (Out of Scope for Part 1)

**These will be implemented in Part 2 or later**:

- Real-time analytics aggregation (current: daily batch)
- WebSocket live metrics (current: polling)
- Listener cohort analysis (retention curves)
- A/B testing framework (title/description variants)
- Predictive analytics (episode performance forecasting)
- Third-party integrations (Spotify, Apple Podcasts analytics)
- Custom dashboard widgets (user-configurable)

---

## 11. Acceptance Criteria Summary

### Database Schema ✅
- [ ] 7 analytics tables created via Alembic migration
- [ ] All indexes created (including partial indexes)
- [ ] All foreign keys with proper ON DELETE constraints
- [ ] All check constraints enforced
- [ ] Migration tested (upgrade and downgrade)

### Event Tracking ✅
- [ ] AnalyticsEventTracker service implemented
- [ ] track_play_event method working
- [ ] track_download_event method working
- [ ] track_listen_progress method working
- [ ] track_listen_complete method working
- [ ] IP address hashing implemented (SHA-256)
- [ ] Event insert latency < 10ms

### Testing ✅
- [ ] 40+ unit tests for models
- [ ] 30+ unit tests for event tracker service
- [ ] 15+ integration tests
- [ ] 5+ performance tests
- [ ] 85%+ test coverage achieved

### Documentation ✅
- [ ] `docs/db_datamodel.md` updated with analytics schema
- [ ] Table count incremented (42 → 49 tables)
- [ ] All tables documented with fields, indexes, constraints
- [ ] `CLAUDE.md` updated with F046-Part1 reference

---

**Document Control**:
- Version: 1.0
- Created: 2025-11-09
- Status: Planning
- Next Review: After implementation completion
- Related Documents:
  - F046-Part2-Backend-Services-API.md (depends on Part 1)
  - F046-Part3-Frontend-Dashboard.md (depends on Part 2)
  - docs/db_datamodel.md (update required)

**Document End**
