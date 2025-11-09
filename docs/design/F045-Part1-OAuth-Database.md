# Design Document: F045-Part1 - Spotify Integration: OAuth & Database Foundation

**Feature ID**: F045-Part1
**Feature Name**: Spotify Integration - OAuth & Database Foundation
**Priority**: HIGH
**Effort Estimate**: Large (3-4 days)
**Dependencies**: None (foundational)
**Phase**: 3 - Distribution & Advanced Features
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Establish the foundational infrastructure for Spotify for Podcasters integration by implementing OAuth 2.0 authentication, database schema for connection tracking, and secure token management.

### 1.2 Problem Statement

**Current State**:
- PodForger generates podcast episodes but has no distribution channels
- Users must manually upload episodes to Spotify (time-consuming)
- No automated podcast distribution infrastructure
- Spotify is the world's largest podcast platform (574M+ users) but not integrated

**Consequences Without Spotify Integration**:
1. **Manual Effort**: Users must manually upload each episode to Spotify
2. **Delayed Publishing**: Episodes not available on Spotify when generated
3. **Limited Reach**: Missing 30%+ of podcast listeners who use Spotify exclusively
4. **Competitive Disadvantage**: Competitors with Spotify integration have better UX
5. **Revenue Impact**: Premium feature (Spotify distribution) cannot be monetized

### 1.3 Goals

**Primary Goals**:
- Implement OAuth 2.0 flow for Spotify for Podcasters API authentication
- Create database schema to store Spotify connection credentials securely
- Build automatic token refresh mechanism (access tokens expire every hour)
- Provide authenticated API client for subsequent parts (RSS, distribution)
- Enforce subscription tier restrictions (only paid users can connect Spotify)

**Secondary Goals**:
- Support multiple Spotify accounts per user (future-proofing)
- Audit trail for OAuth events (security)
- Graceful error handling for OAuth failures
- Admin dashboard view of Spotify connections

### 1.4 Non-Goals

- **RSS feed generation** (Part 2)
- **Episode distribution** (Part 3)
- **Frontend UI** (Part 4)
- **Spotify for Artists integration** (different API, not podcasts)
- **Apple Podcasts integration** (different feature)

### 1.5 Success Criteria

✅ Users can initiate OAuth flow from frontend
✅ OAuth callback correctly exchanges code for access/refresh tokens
✅ Access tokens stored encrypted in database
✅ Refresh tokens automatically renewed before expiration
✅ Subscription tier enforced (free users blocked from connecting Spotify)
✅ Authenticated API client available for Parts 2-3
✅ Users can disconnect Spotify (revoke access)
✅ Connection status queryable via API
✅ OAuth errors logged and returned to user with actionable messages
✅ 85%+ test coverage for all OAuth and token management code

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `spotify_connections`

Stores OAuth credentials and connection metadata for Spotify for Podcasters.

```sql
CREATE TABLE spotify_connections (
    id SERIAL PRIMARY KEY,

    -- Ownership
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(id) ON DELETE CASCADE,

    -- OAuth Credentials (encrypted at rest)
    spotify_show_id VARCHAR(255) NOT NULL,  -- Spotify's internal show ID
    access_token TEXT NOT NULL,             -- Encrypted, expires in 1 hour
    refresh_token TEXT NOT NULL,            -- Encrypted, used to renew access token
    token_expires_at TIMESTAMPTZ NOT NULL,  -- When access token expires

    -- Connection Metadata
    status VARCHAR(50) NOT NULL DEFAULT 'active',  -- active, disconnected, expired, error
    scopes TEXT[] NOT NULL,                        -- OAuth scopes granted (e.g., ['podcast:write'])
    spotify_user_email VARCHAR(255),               -- Email of Spotify account owner

    -- Auto-Publishing Settings
    auto_publish BOOLEAN NOT NULL DEFAULT true,    -- Automatically publish new episodes

    -- Timestamps
    connected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_refreshed_at TIMESTAMPTZ,
    disconnected_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT unique_podcast_spotify UNIQUE(podcast_id),  -- One Spotify connection per podcast
    CONSTRAINT valid_status CHECK (status IN ('active', 'disconnected', 'expired', 'error'))
);

CREATE INDEX idx_spotify_connections_user_id ON spotify_connections(user_id);
CREATE INDEX idx_spotify_connections_podcast_id ON spotify_connections(podcast_id);
CREATE INDEX idx_spotify_connections_status ON spotify_connections(status);
CREATE INDEX idx_spotify_connections_token_expiry ON spotify_connections(token_expires_at)
    WHERE status = 'active';  -- For finding tokens needing refresh
```

**Encryption Note**: `access_token` and `refresh_token` columns will be encrypted using Fernet (symmetric encryption) before storage. Encryption key stored in environment variable `SPOTIFY_TOKEN_ENCRYPTION_KEY`.

#### Table: `spotify_distribution_jobs`

Tracks episode publishing jobs to Spotify (used in Part 3, created now for schema completeness).

```sql
CREATE TABLE spotify_distribution_jobs (
    id SERIAL PRIMARY KEY,

    -- References
    episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    spotify_connection_id INTEGER NOT NULL REFERENCES spotify_connections(id) ON DELETE CASCADE,

    -- Job Status
    status VARCHAR(50) NOT NULL DEFAULT 'pending',  -- pending, processing, published, failed
    attempt_count INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,

    -- Timestamps
    scheduled_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    failed_at TIMESTAMPTZ,

    -- Error Tracking
    error_message TEXT,
    error_code VARCHAR(100),

    -- Spotify Metadata
    spotify_episode_id VARCHAR(255),  -- Spotify's internal episode ID (after publishing)

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT valid_status CHECK (status IN ('pending', 'processing', 'published', 'failed')),
    CONSTRAINT unique_episode_distribution UNIQUE(episode_id, spotify_connection_id)
);

CREATE INDEX idx_spotify_distribution_episode_id ON spotify_distribution_jobs(episode_id);
CREATE INDEX idx_spotify_distribution_connection_id ON spotify_distribution_jobs(spotify_connection_id);
CREATE INDEX idx_spotify_distribution_status ON spotify_distribution_jobs(status);
```

#### Table: `spotify_webhook_events`

Stores webhook payloads from Spotify for auditing and replay (used in Part 3, created now for schema completeness).

```sql
CREATE TABLE spotify_webhook_events (
    id SERIAL PRIMARY KEY,

    -- Webhook Metadata
    event_type VARCHAR(100) NOT NULL,  -- e.g., 'episode.published', 'episode.failed'
    event_id VARCHAR(255) NOT NULL UNIQUE,  -- Spotify's unique event ID (idempotency)

    -- Payload
    payload JSONB NOT NULL,  -- Full webhook payload

    -- Security
    signature VARCHAR(500),  -- HMAC signature for verification
    verified BOOLEAN NOT NULL DEFAULT false,

    -- Processing
    processed BOOLEAN NOT NULL DEFAULT false,
    processed_at TIMESTAMPTZ,

    -- Timestamps
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Indexes
    CONSTRAINT unique_event_id UNIQUE(event_id)
);

CREATE INDEX idx_spotify_webhook_events_event_type ON spotify_webhook_events(event_type);
CREATE INDEX idx_spotify_webhook_events_processed ON spotify_webhook_events(processed) WHERE NOT processed;
CREATE INDEX idx_spotify_webhook_events_received_at ON spotify_webhook_events(received_at);
```

### 2.2 Modified Tables

**No existing table modifications required.**

All new tables with foreign keys to existing `users`, `podcasts`, and `episodes` tables.

### 2.3 Seed Data

**No seed data required** (OAuth credentials generated dynamically per user).

### 2.4 Migration Required

**Yes** - Alembic migration required.

**Migration Name**: `2025_11_09_spotify_integration_part1_schema.py`

**Migration Content**:
```python
"""Add Spotify integration tables (Part 1: OAuth & Database)

Revision ID: spotify_part1_v1
Revises: <previous_migration>
Create Date: 2025-11-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    # Create spotify_connections table
    op.create_table(
        'spotify_connections',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('spotify_show_id', sa.String(255), nullable=False),
        sa.Column('access_token', sa.Text(), nullable=False),
        sa.Column('refresh_token', sa.Text(), nullable=False),
        sa.Column('token_expires_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='active'),
        sa.Column('scopes', postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column('spotify_user_email', sa.String(255), nullable=True),
        sa.Column('auto_publish', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('connected_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('last_refreshed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('disconnected_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('podcast_id', name='unique_podcast_spotify'),
        sa.CheckConstraint("status IN ('active', 'disconnected', 'expired', 'error')", name='valid_status')
    )

    # Indexes for spotify_connections
    op.create_index('idx_spotify_connections_user_id', 'spotify_connections', ['user_id'])
    op.create_index('idx_spotify_connections_podcast_id', 'spotify_connections', ['podcast_id'])
    op.create_index('idx_spotify_connections_status', 'spotify_connections', ['status'])
    op.create_index(
        'idx_spotify_connections_token_expiry',
        'spotify_connections',
        ['token_expires_at'],
        postgresql_where=sa.text("status = 'active'")
    )

    # Create spotify_distribution_jobs table
    op.create_table(
        'spotify_distribution_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('episode_id', sa.Integer(), nullable=False),
        sa.Column('spotify_connection_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('attempt_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_attempts', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('scheduled_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('failed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_code', sa.String(100), nullable=True),
        sa.Column('spotify_episode_id', sa.String(255), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['episode_id'], ['episodes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['spotify_connection_id'], ['spotify_connections.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('episode_id', 'spotify_connection_id', name='unique_episode_distribution'),
        sa.CheckConstraint("status IN ('pending', 'processing', 'published', 'failed')", name='valid_status')
    )

    # Indexes for spotify_distribution_jobs
    op.create_index('idx_spotify_distribution_episode_id', 'spotify_distribution_jobs', ['episode_id'])
    op.create_index('idx_spotify_distribution_connection_id', 'spotify_distribution_jobs', ['spotify_connection_id'])
    op.create_index('idx_spotify_distribution_status', 'spotify_distribution_jobs', ['status'])

    # Create spotify_webhook_events table
    op.create_table(
        'spotify_webhook_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('event_id', sa.String(255), nullable=False),
        sa.Column('payload', postgresql.JSONB(), nullable=False),
        sa.Column('signature', sa.String(500), nullable=True),
        sa.Column('verified', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('processed', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('processed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('received_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('event_id', name='unique_event_id')
    )

    # Indexes for spotify_webhook_events
    op.create_index('idx_spotify_webhook_events_event_type', 'spotify_webhook_events', ['event_type'])
    op.create_index(
        'idx_spotify_webhook_events_processed',
        'spotify_webhook_events',
        ['processed'],
        postgresql_where=sa.text("processed = false")
    )
    op.create_index('idx_spotify_webhook_events_received_at', 'spotify_webhook_events', ['received_at'])

def downgrade():
    op.drop_index('idx_spotify_webhook_events_received_at', table_name='spotify_webhook_events')
    op.drop_index('idx_spotify_webhook_events_processed', table_name='spotify_webhook_events')
    op.drop_index('idx_spotify_webhook_events_event_type', table_name='spotify_webhook_events')
    op.drop_table('spotify_webhook_events')

    op.drop_index('idx_spotify_distribution_status', table_name='spotify_distribution_jobs')
    op.drop_index('idx_spotify_distribution_connection_id', table_name='spotify_distribution_jobs')
    op.drop_index('idx_spotify_distribution_episode_id', table_name='spotify_distribution_jobs')
    op.drop_table('spotify_distribution_jobs')

    op.drop_index('idx_spotify_connections_token_expiry', table_name='spotify_connections')
    op.drop_index('idx_spotify_connections_status', table_name='spotify_connections')
    op.drop_index('idx_spotify_connections_podcast_id', table_name='spotify_connections')
    op.drop_index('idx_spotify_connections_user_id', table_name='spotify_connections')
    op.drop_table('spotify_connections')
```

---

## 3. API Changes

### 3.1 New Endpoints

#### 3.1.1 Initiate OAuth Flow

**Endpoint**: `GET /api/v1/integrations/spotify/connect`

**Authentication**: Required (JWT)

**Query Parameters**:
- `podcast_id` (integer, required): Podcast ID to connect to Spotify

**Behavior**:
1. Verify user owns the podcast
2. Check user subscription tier (must be paid customer)
3. Check podcast doesn't already have Spotify connection
4. Generate OAuth state parameter (CSRF protection)
5. Store state in Redis (expires in 10 minutes)
6. Build Spotify OAuth authorization URL
7. Redirect user to Spotify authorization page

**Response** (302 Redirect):
```
Location: https://accounts.spotify.com/authorize?
  client_id=<client_id>&
  response_type=code&
  redirect_uri=https://podforger.example.com/api/v1/integrations/spotify/callback&
  scope=podcast:write&
  state=<csrf_state_token>
```

**Error Responses**:

**403 Forbidden** (User doesn't own podcast):
```json
{
  "detail": "You do not have permission to connect this podcast to Spotify",
  "type": "permission_denied"
}
```

**403 Forbidden** (Free tier user):
```json
{
  "detail": "Spotify distribution is only available for paid subscriptions. Please upgrade your account.",
  "type": "subscription_required",
  "upgrade_url": "/settings/billing"
}
```

**409 Conflict** (Podcast already connected):
```json
{
  "detail": "This podcast is already connected to Spotify",
  "type": "already_connected",
  "connection_id": 123
}
```

---

#### 3.1.2 OAuth Callback Handler

**Endpoint**: `GET /api/v1/integrations/spotify/callback`

**Authentication**: Not required (public callback URL)

**Query Parameters**:
- `code` (string, required): Authorization code from Spotify
- `state` (string, required): CSRF state token

**Behavior**:
1. Validate state parameter (match Redis stored state)
2. Exchange authorization code for access/refresh tokens
3. Call Spotify API to get user info and show ID
4. Encrypt access_token and refresh_token (Fernet encryption)
5. Store connection in `spotify_connections` table
6. Delete state from Redis
7. Redirect to frontend success page

**Response** (302 Redirect on success):
```
Location: https://podforger.example.com/podcasts/<podcast_id>/settings?spotify_connected=true
```

**Response** (302 Redirect on error):
```
Location: https://podforger.example.com/podcasts/<podcast_id>/settings?spotify_error=<error_code>
```

**Error Codes**:
- `invalid_state`: CSRF validation failed
- `code_exchange_failed`: Spotify rejected authorization code
- `access_denied`: User denied access on Spotify's consent screen
- `network_error`: Network issue communicating with Spotify

---

#### 3.1.3 Get Connection Status

**Endpoint**: `GET /api/v1/integrations/spotify/{podcast_id}/status`

**Authentication**: Required (JWT)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Response** (200 OK):
```json
{
  "connected": true,
  "connection_id": 123,
  "spotify_show_id": "1hPX5WJY6E0RZ0JNqtq2xq",
  "status": "active",
  "spotify_user_email": "user@example.com",
  "auto_publish": true,
  "connected_at": "2025-11-01T10:30:00Z",
  "last_refreshed_at": "2025-11-09T08:15:00Z",
  "token_expires_at": "2025-11-09T09:15:00Z"
}
```

**Response** (200 OK - Not Connected):
```json
{
  "connected": false,
  "can_connect": true,
  "subscription_tier": "pro"
}
```

**Response** (200 OK - Free Tier):
```json
{
  "connected": false,
  "can_connect": false,
  "subscription_tier": "free",
  "upgrade_required": true,
  "upgrade_url": "/settings/billing"
}
```

**Error Responses**:

**404 Not Found** (Podcast doesn't exist):
```json
{
  "detail": "Podcast not found",
  "type": "not_found"
}
```

**403 Forbidden** (User doesn't own podcast):
```json
{
  "detail": "You do not have permission to view this podcast's Spotify status",
  "type": "permission_denied"
}
```

---

#### 3.1.4 Disconnect Spotify

**Endpoint**: `POST /api/v1/integrations/spotify/{podcast_id}/disconnect`

**Authentication**: Required (JWT)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Behavior**:
1. Verify user owns podcast
2. Find active Spotify connection
3. Revoke access token via Spotify API (best effort)
4. Update connection status to 'disconnected'
5. Set `disconnected_at` timestamp
6. Return success response

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Spotify connection disconnected successfully",
  "disconnected_at": "2025-11-09T10:30:00Z"
}
```

**Error Responses**:

**404 Not Found** (No active connection):
```json
{
  "detail": "No active Spotify connection found for this podcast",
  "type": "not_found"
}
```

**403 Forbidden** (User doesn't own podcast):
```json
{
  "detail": "You do not have permission to disconnect this podcast from Spotify",
  "type": "permission_denied"
}
```

---

#### 3.1.5 Refresh Access Token (Background Task Endpoint)

**Endpoint**: `POST /api/v1/integrations/spotify/refresh-tokens` (Internal/Admin only)

**Authentication**: Admin only or background task

**Behavior**:
1. Find all connections with `token_expires_at` < 5 minutes from now
2. For each connection:
   - Use refresh_token to get new access_token
   - Encrypt new access_token
   - Update `access_token` and `token_expires_at` in database
   - Update `last_refreshed_at` timestamp
3. Return summary of refreshed tokens

**Response** (200 OK):
```json
{
  "success": true,
  "refreshed_count": 15,
  "failed_count": 2,
  "errors": [
    {
      "connection_id": 42,
      "error": "Refresh token expired",
      "podcast_id": 123
    }
  ]
}
```

---

### 3.2 Modified Endpoints

**No existing endpoints modified in Part 1.**

---

## 4. Seed Data Requirements

**Not applicable** (OAuth credentials dynamically generated, no static seed data).

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all OAuth, token management, and database models.

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_spotify_oauth_service.py`

**Test Cases** (25+ tests):

1. **OAuth Flow Initiation**:
   - `test_initiate_oauth_generates_state_token`
   - `test_initiate_oauth_stores_state_in_redis`
   - `test_initiate_oauth_builds_correct_authorization_url`
   - `test_initiate_oauth_blocks_free_tier_users`
   - `test_initiate_oauth_blocks_non_podcast_owners`
   - `test_initiate_oauth_blocks_already_connected_podcasts`

2. **OAuth Callback Handling**:
   - `test_oauth_callback_validates_state_token`
   - `test_oauth_callback_exchanges_code_for_tokens`
   - `test_oauth_callback_stores_encrypted_tokens`
   - `test_oauth_callback_creates_connection_record`
   - `test_oauth_callback_rejects_invalid_state`
   - `test_oauth_callback_handles_code_exchange_failure`
   - `test_oauth_callback_handles_user_denied_access`

3. **Token Encryption**:
   - `test_access_token_encrypted_before_storage`
   - `test_refresh_token_encrypted_before_storage`
   - `test_encrypted_tokens_decryptable`
   - `test_encryption_uses_fernet_symmetric_key`

4. **Token Refresh**:
   - `test_refresh_token_gets_new_access_token`
   - `test_refresh_token_updates_expiry_time`
   - `test_refresh_token_updates_last_refreshed_at`
   - `test_refresh_token_handles_expired_refresh_token`
   - `test_refresh_token_marks_connection_expired_on_failure`

5. **Connection Management**:
   - `test_disconnect_updates_status_to_disconnected`
   - `test_disconnect_revokes_token_with_spotify`
   - `test_get_connection_status_returns_active_connection`
   - `test_get_connection_status_returns_not_connected_for_free_tier`

---

**File**: `backend/tests/unit/models/test_spotify_connection.py`

**Test Cases** (10+ tests):

1. `test_spotify_connection_creation`
2. `test_unique_podcast_constraint_enforced`
3. `test_cascade_delete_on_podcast_deletion`
4. `test_cascade_delete_on_user_deletion`
5. `test_status_constraint_valid_values`
6. `test_token_expiry_index_for_active_connections`
7. `test_default_auto_publish_true`
8. `test_timestamps_auto_populated`
9. `test_scopes_array_storage`
10. `test_connection_status_query_by_status`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_spotify_oauth_flow.py`

**Test Cases** (15+ tests):

1. **End-to-End OAuth Flow**:
   - `test_oauth_flow_complete_for_paid_user`
   - `test_oauth_flow_blocked_for_free_user`
   - `test_oauth_flow_state_validation_prevents_csrf`
   - `test_oauth_callback_creates_database_record`
   - `test_oauth_callback_stores_encrypted_credentials`

2. **Token Refresh Integration**:
   - `test_background_task_refreshes_expiring_tokens`
   - `test_token_refresh_updates_database`
   - `test_expired_refresh_token_marks_connection_expired`

3. **Connection Management**:
   - `test_disconnect_endpoint_revokes_and_updates_status`
   - `test_get_status_returns_accurate_connection_info`
   - `test_reconnect_after_disconnect_creates_new_connection`

4. **Error Scenarios**:
   - `test_spotify_api_timeout_handled_gracefully`
   - `test_invalid_authorization_code_returns_error`
   - `test_duplicate_connection_attempt_blocked`

5. **Security**:
   - `test_tokens_never_logged_in_plaintext`
   - `test_csrf_state_expires_after_10_minutes`

---

### 5.4 Security Tests

**File**: `backend/tests/security/test_spotify_oauth_security.py`

**Test Cases** (10+ tests):

1. `test_tokens_encrypted_with_fernet`
2. `test_encryption_key_loaded_from_environment`
3. `test_state_parameter_prevents_csrf_attacks`
4. `test_redirect_uri_validated_matches_registered_uri`
5. `test_tokens_not_exposed_in_api_responses`
6. `test_tokens_not_logged_to_structlog`
7. `test_refresh_token_rotation_on_refresh`
8. `test_connection_tied_to_specific_user_and_podcast`
9. `test_unauthorized_user_cannot_access_connection`
10. `test_sql_injection_prevented_in_queries`

---

## 6. Security Considerations

### 6.1 OAuth 2.0 Security

**CSRF Protection**:
- Generate random state parameter (256-bit secure random)
- Store state in Redis with 10-minute TTL
- Validate state on callback (must match Redis)
- Delete state after successful validation

**Token Security**:
- **Encryption at rest**: Access and refresh tokens encrypted with Fernet (symmetric encryption)
- **Encryption key**: 32-byte key stored in `SPOTIFY_TOKEN_ENCRYPTION_KEY` environment variable
- **Key rotation**: Support key rotation via versioned encryption (future enhancement)
- **Never log tokens**: Tokens NEVER logged to structlog or error messages

**Redirect URI Validation**:
- Spotify requires exact redirect URI match
- Registered URI: `https://podforger.example.com/api/v1/integrations/spotify/callback`
- No wildcard URIs allowed
- Validate redirect_uri parameter matches registered URI

**Token Refresh Security**:
- Refresh tokens rotated on each refresh (Spotify best practice)
- Old refresh tokens invalidated immediately
- Failed refresh attempts logged for security monitoring

### 6.2 Subscription Tier Enforcement

**Paid Customer Requirement**:
```python
# Example enforcement logic
async def can_connect_spotify(user: User) -> bool:
    """Check if user's subscription tier allows Spotify connection"""
    if user.subscription_tier in ['free', 'trial']:
        return False
    return user.subscription_tier in ['pro', 'premium', 'enterprise']
```

**Enforcement Points**:
1. `/api/v1/integrations/spotify/connect` (before OAuth redirect)
2. `/api/v1/integrations/spotify/callback` (double-check on callback)
3. Background distribution tasks (Part 3)

**Error Handling**:
- Clear error message: "Spotify distribution requires a paid subscription"
- Provide upgrade link: `/settings/billing`
- Log subscription tier enforcement events

### 6.3 Database Security

**SQL Injection Prevention**:
- Use SQLAlchemy ORM for all queries (parameterized queries)
- No raw SQL with user input
- No string concatenation in queries

**Cascade Deletes**:
- If user deleted → cascade delete `spotify_connections`
- If podcast deleted → cascade delete `spotify_connections`
- Prevent orphaned connections

**Unique Constraints**:
- One Spotify connection per podcast (prevent duplicate connections)
- Event ID uniqueness (webhook deduplication)

### 6.4 Privacy Considerations

**Data Minimization**:
- Only store necessary OAuth data
- `spotify_user_email` optional (for display purposes)
- No unnecessary user data collected

**Data Retention**:
- Disconnected connections: Keep for 90 days (audit trail)
- After 90 days: Hard delete disconnected connections (GDPR compliance)
- Webhook events: Retain for 30 days max

**GDPR Compliance**:
- User can disconnect at any time
- Disconnection revokes Spotify access immediately
- User data export includes Spotify connection data
- User data deletion includes Spotify connection deletion

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **OAuth initiation latency** | < 200ms | Time to generate state and redirect |
| **OAuth callback latency** | < 1.5s | Time to exchange code and store tokens |
| **Token refresh latency** | < 500ms | Per connection refresh |
| **Encryption overhead** | < 10ms | Per token encryption/decryption |
| **Database query time** | < 50ms | P95 for connection status queries |

### 7.2 Optimization Strategies

**1. Redis for State Storage**:
```python
# Fast state storage with auto-expiration
await redis_client.setex(
    f"spotify_oauth_state:{state}",
    600,  # 10 minutes TTL
    json.dumps({"podcast_id": podcast_id, "user_id": user_id})
)
```

**2. Connection Pooling**:
- Database connection pool: 20 connections
- Redis connection pool: 10 connections
- HTTP connection pool for Spotify API: 10 connections

**3. Batch Token Refresh**:
- Background task runs every 5 minutes
- Refreshes all tokens expiring in next 10 minutes
- Batch database updates (single transaction)

**4. Caching Connection Status**:
- Cache connection status in Redis (5-minute TTL)
- Invalidate cache on disconnect or token refresh
- Reduce database queries for status checks

**5. Async Spotify API Calls**:
```python
# Use httpx async client for non-blocking I/O
async with httpx.AsyncClient() as client:
    response = await client.post(
        "https://accounts.spotify.com/api/token",
        data=token_data,
        timeout=5.0
    )
```

### 7.3 Scalability

**Multi-Worker Support**:
- OAuth state stored in Redis (shared across workers)
- Database connections support multiple workers
- Token refresh task runs on single worker (APScheduler with lock)

**Horizontal Scaling**:
- Stateless API endpoints (scale horizontally)
- Redis single instance sufficient for MVP (10K+ users)
- Database can scale with read replicas if needed

---

## 8. Implementation Plan

### 8.1 Phase 1: Database & Models (Day 1, 4-5 hours)

**Tasks**:
1. Create Alembic migration for 3 new tables
2. Implement SQLAlchemy models (`SpotifyConnection`, `SpotifyDistributionJob`, `SpotifyWebhookEvent`)
3. Add database indexes
4. Test migration (upgrade/downgrade)
5. Write model unit tests (85%+ coverage)

**Deliverables**:
- `alembic/versions/2025_11_09_spotify_integration_part1_schema.py`
- `backend/app/models/spotify_connection.py`
- `backend/app/models/spotify_distribution_job.py`
- `backend/app/models/spotify_webhook_event.py`
- `backend/tests/unit/models/test_spotify_*.py`

---

### 8.2 Phase 2: Token Encryption & OAuth Service (Day 2, 6-8 hours)

**Tasks**:
1. Implement Fernet token encryption/decryption
2. Create `SpotifyOAuthService` with OAuth flow methods
3. Implement state generation and validation
4. Implement code exchange for tokens
5. Implement token refresh logic
6. Add subscription tier enforcement
7. Write service unit tests (85%+ coverage)

**Deliverables**:
- `backend/app/services/spotify_oauth_service.py`
- `backend/app/core/spotify_encryption.py`
- `backend/tests/unit/services/test_spotify_oauth_service.py`
- `backend/tests/unit/core/test_spotify_encryption.py`

---

### 8.3 Phase 3: API Endpoints (Day 3, 6-8 hours)

**Tasks**:
1. Implement `/connect` endpoint (OAuth initiation)
2. Implement `/callback` endpoint (OAuth callback)
3. Implement `/status` endpoint (connection status)
4. Implement `/disconnect` endpoint (revoke access)
5. Implement `/refresh-tokens` endpoint (background task)
6. Add Pydantic schemas for requests/responses
7. Write integration tests (85%+ coverage)

**Deliverables**:
- `backend/app/api/v1/integrations/spotify.py`
- `backend/app/schemas/spotify.py`
- `backend/tests/integration/test_spotify_oauth_flow.py`

---

### 8.4 Phase 4: Background Tasks & Security Testing (Day 4, 4-5 hours)

**Tasks**:
1. Implement token refresh background task (APScheduler)
2. Add structlog logging for OAuth events
3. Security testing (token encryption, CSRF, etc.)
4. Performance testing (latency targets)
5. Update documentation
6. Create implementation report

**Deliverables**:
- `backend/app/tasks/spotify_token_refresh.py`
- `backend/tests/security/test_spotify_oauth_security.py`
- `backend/tests/performance/test_spotify_oauth_performance.py`
- Implementation report

---

## 9. Dependencies

### 9.1 External Dependencies

**Required**:
- **Spotify for Podcasters Account**: Free account (https://podcasters.spotify.com)
- **Spotify API Credentials**: Client ID and Client Secret (from Spotify Developer Dashboard)
- **cryptography**: Python library for Fernet encryption
- **httpx**: Async HTTP client for Spotify API calls

**Installation**:
```bash
pip install cryptography httpx
```

**Spotify Developer Dashboard Setup**:
1. Create app at https://developer.spotify.com/dashboard
2. Get Client ID and Client Secret
3. Register redirect URI: `https://podforger.example.com/api/v1/integrations/spotify/callback`
4. Request `podcast:write` scope access (requires Spotify approval)

### 9.2 Configuration Requirements

**Environment Variables** (add to `.env`):
```bash
# Spotify OAuth Configuration
SPOTIFY_CLIENT_ID=<your_client_id>
SPOTIFY_CLIENT_SECRET=<your_client_secret>
SPOTIFY_REDIRECT_URI=https://podforger.example.com/api/v1/integrations/spotify/callback
SPOTIFY_OAUTH_SCOPES=podcast:write

# Token Encryption
SPOTIFY_TOKEN_ENCRYPTION_KEY=<32-byte-fernet-key>  # Generate with: Fernet.generate_key()

# Spotify API URLs
SPOTIFY_AUTH_URL=https://accounts.spotify.com/authorize
SPOTIFY_TOKEN_URL=https://accounts.spotify.com/api/token
SPOTIFY_API_BASE_URL=https://api.spotify.com/v1
```

**Generate Encryption Key**:
```python
from cryptography.fernet import Fernet
key = Fernet.generate_key()
print(key.decode())  # Add to .env as SPOTIFY_TOKEN_ENCRYPTION_KEY
```

### 9.3 Code Dependencies

**Depends On**:
- User authentication system (JWT)
- Subscription tier tracking (user.subscription_tier field)
- Existing `users` and `podcasts` tables
- Redis (for OAuth state storage)
- APScheduler (for background token refresh)

**Blocks**:
- Part 2: RSS Feed Generation (needs authenticated API client from Part 1)
- Part 3: Distribution & Webhooks (needs OAuth credentials from Part 1)
- Part 4: Frontend UI (needs backend API endpoints from Part 1)

---

## 10. Rollback Plan

### 10.1 Rollback Triggers

**When to rollback**:
- Spotify OAuth flow consistently failing (> 20% failure rate)
- Token encryption/decryption errors causing data corruption
- Database migration causes data loss or integrity issues
- Performance degradation (OAuth latency > 3 seconds P95)
- Security vulnerability discovered in OAuth implementation

### 10.2 Rollback Procedure

**Quick Rollback** (Disable Feature):
```bash
# Environment variable to disable Spotify integration
SPOTIFY_INTEGRATION_ENABLED=false
```

**Full Rollback** (Database):
```bash
# Revert Alembic migration
alembic downgrade -1

# This drops all 3 tables:
# - spotify_connections
# - spotify_distribution_jobs
# - spotify_webhook_events
```

**Partial Rollback** (Keep Data):
- Disable OAuth endpoints in API router
- Keep database tables (preserve connection data)
- Users cannot connect new accounts, but existing connections preserved

### 10.3 Rollback Testing

**Test Scenarios**:
1. Disable feature flag → verify no OAuth endpoints accessible
2. Revert migration → verify tables dropped cleanly
3. Partial rollback → verify existing data preserved

---

## 11. Acceptance Criteria

### 11.1 Functional Acceptance

- [ ] Users can initiate OAuth flow from API endpoint
- [ ] OAuth flow redirects to Spotify authorization page
- [ ] OAuth callback correctly exchanges code for tokens
- [ ] Access and refresh tokens stored encrypted in database
- [ ] Connection status queryable via API
- [ ] Users can disconnect Spotify (revoke access)
- [ ] Background task automatically refreshes expiring tokens
- [ ] Free tier users blocked from connecting Spotify
- [ ] Paid users can connect Spotify
- [ ] State parameter prevents CSRF attacks

### 11.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff, mypy clean)
- [ ] No security issues (bandit clean)
- [ ] Alembic migration runs without errors
- [ ] Migration reversible (downgrade works)
- [ ] Tokens encrypted with Fernet
- [ ] Encryption key loaded from environment
- [ ] OAuth state stored in Redis with TTL
- [ ] docs/db_datamodel.md updated with new tables

### 11.3 Security Acceptance

- [ ] Tokens never logged in plaintext
- [ ] Tokens never returned in API responses
- [ ] CSRF protection via state parameter
- [ ] Redirect URI validation
- [ ] Subscription tier enforced at multiple points
- [ ] SQL injection prevented (parameterized queries)
- [ ] Cascade deletes prevent orphaned data
- [ ] Token refresh rotates refresh tokens

### 11.4 Performance Acceptance

- [ ] OAuth initiation < 200ms (P95)
- [ ] OAuth callback < 1.5s (P95)
- [ ] Token refresh < 500ms per connection (P95)
- [ ] Connection status query < 50ms (P95)
- [ ] Encryption overhead < 10ms (P95)

---

## 12. Definition of Done

**Feature F045-Part1 is considered DONE when**:

✅ **Implementation Complete**:
- 3 database tables created via Alembic migration
- OAuth 2.0 flow fully implemented
- Token encryption with Fernet working
- 5 API endpoints implemented and tested
- Background token refresh task working
- Subscription tier enforcement in place

✅ **Tests Passing**:
- Unit tests written and passing (85%+ coverage)
- Integration tests written and passing
- Security tests written and passing
- All linting clean (ruff, mypy)
- Security scan clean (bandit)

✅ **Documentation Updated**:
- docs/db_datamodel.md includes 3 new tables
- .env.example updated with Spotify configuration
- API endpoints documented in docs/api-design.md
- Implementation report written

✅ **Production Ready**:
- Spotify Developer app created and configured
- Client ID and Secret configured
- Encryption key generated and stored securely
- Redis available for state storage
- Background task scheduled

✅ **Code Review PASSED**:
- Code review report generated
- Zero CRITICAL issues
- Zero HIGH issues
- Security validated
- Performance validated

---

## 13. References

- **Spotify for Podcasters API**: https://developer.spotify.com/documentation/web-api/reference/get-a-show
- **OAuth 2.0 RFC**: https://datatracker.ietf.org/doc/html/rfc6749
- **Fernet Encryption**: https://cryptography.io/en/latest/fernet/
- **OWASP OAuth Security**: https://cheatsheetseries.owasp.org/cheatsheets/OAuth2_Cheat_Sheet.html
- **docs/db_datamodel.md**: Database schema reference
- **docs/architecture.md**: System architecture
- **CLAUDE.md**: Project conventions and TDD requirements
- **F045-Part2**: RSS Feed Generation (next part)

---

## 14. Open Questions

**Questions to resolve before implementation**:

1. ❓ **Encryption key rotation**: How to handle encryption key rotation for existing tokens?
   - **Recommendation**: Version encryption keys (v1, v2) with migration path (Phase 2 enhancement)

2. ❓ **Token refresh failure**: What to do if refresh token expires?
   - **Recommendation**: Mark connection as 'expired', notify user via email, require re-authentication

3. ❓ **Multiple Spotify accounts**: Should a podcast support multiple Spotify distributions?
   - **Recommendation**: No for MVP (unique constraint), allow in future if needed

4. ❓ **OAuth timeout**: How long should we wait for Spotify API responses?
   - **Recommendation**: 5 seconds timeout for OAuth calls, 10 seconds for token refresh

5. ❓ **Webhook secret**: Do we need to register a webhook secret with Spotify?
   - **Recommendation**: Yes (Part 3), Spotify provides webhook secret for HMAC verification

**Resolution Timeline**: Resolve during implementation (flexible based on Spotify API documentation).

---

**Document End**
