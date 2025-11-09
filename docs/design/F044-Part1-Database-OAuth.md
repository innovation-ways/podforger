# F044-Part1 - YouTube Integration: Database Schema & OAuth Foundation

**Feature ID**: F044-Part1
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Technical Writer
**Reviewer**: Pending

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

Part 1 establishes the foundational data layer and OAuth authentication system for YouTube integration. This includes creating database tables to store YouTube channel connections with encrypted tokens, implementing YouTube OAuth 2.0 flow for channel authorization, and providing API endpoints for users to connect/disconnect their YouTube channels. This is the critical first step that enables Parts 2 and 3 to upload videos and provide UI functionality.

**Key Capabilities**:
- Store YouTube channel credentials securely (encrypted access/refresh tokens)
- OAuth 2.0 flow for YouTube channel authorization
- Token refresh automation (handle expired access tokens)
- API endpoints for channel connection management
- Track episode YouTube upload status in database

### Feature ID
- **ID**: F044-Part1
- **Phase**: Phase 3.5 - Distribution
- **Priority**: MEDIUM
- **Effort Estimate**: Medium (1.5 days)

### Dependencies
- **Depends On**:
  - F025: Publishing Control - Need episode public/private status before YouTube publishing
  - Database infrastructure (PostgreSQL, Alembic)
  - YouTube Data API v3 credentials configured
- **Blocks**:
  - F044-Part2: Video Upload Service - Cannot upload without OAuth tokens
  - F044-Part3: Frontend Integration - Cannot show UI without backend API

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase3_overview.md` (F044 section)
- **API Design**: `docs/api-design.md` (will update)
- **Database Schema**: `docs/db_datamodel.md` (will update)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1400_f044_part1_add_youtube_integration.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
This migration creates the `youtube_channels` table to store user YouTube channel connections with encrypted OAuth tokens, and adds YouTube-related columns to the `episodes` table to track upload status.

#### Migration SQL (upgrade)
```sql
-- Create youtube_channels table
CREATE TABLE youtube_channels (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    channel_id VARCHAR(255) NOT NULL,
    channel_title VARCHAR(255),
    access_token TEXT NOT NULL,  -- Encrypted
    refresh_token TEXT NOT NULL,  -- Encrypted
    token_expires_at TIMESTAMP NOT NULL,
    connected_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id)  -- One YouTube channel per user
);

-- Create indexes
CREATE INDEX idx_youtube_channels_user_id ON youtube_channels(user_id);
CREATE INDEX idx_youtube_channels_channel_id ON youtube_channels(channel_id);

-- Add YouTube columns to episodes table
ALTER TABLE episodes ADD COLUMN youtube_video_id VARCHAR(50);
ALTER TABLE episodes ADD COLUMN youtube_url TEXT;
ALTER TABLE episodes ADD COLUMN youtube_uploaded_at TIMESTAMP;

-- Create index for YouTube video lookups
CREATE INDEX idx_episodes_youtube_video_id ON episodes(youtube_video_id) WHERE youtube_video_id IS NOT NULL;
```

#### Migration SQL (downgrade)
```sql
-- Drop indexes
DROP INDEX IF EXISTS idx_episodes_youtube_video_id;
DROP INDEX IF EXISTS idx_youtube_channels_channel_id;
DROP INDEX IF EXISTS idx_youtube_channels_user_id;

-- Remove YouTube columns from episodes
ALTER TABLE episodes DROP COLUMN IF EXISTS youtube_uploaded_at;
ALTER TABLE episodes DROP COLUMN IF EXISTS youtube_url;
ALTER TABLE episodes DROP COLUMN IF EXISTS youtube_video_id;

-- Drop youtube_channels table
DROP TABLE IF EXISTS youtube_channels;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Tables Modified/Created

**Table Name**: `youtube_channels`

**Action**: [x] New Table  [ ] Modified Existing

**Schema Definition**:
```sql
CREATE TABLE youtube_channels (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    channel_id VARCHAR(255) NOT NULL,
    channel_title VARCHAR(255),
    access_token TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    token_expires_at TIMESTAMP NOT NULL,
    connected_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id)
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users table (one channel per user) |
| channel_id | VARCHAR(255) | NO | - | YouTube channel ID (from YouTube API) |
| channel_title | VARCHAR(255) | YES | NULL | YouTube channel title (display name) |
| access_token | TEXT | NO | - | Encrypted OAuth 2.0 access token |
| refresh_token | TEXT | NO | - | Encrypted OAuth 2.0 refresh token |
| token_expires_at | TIMESTAMP | NO | - | When access token expires (for refresh logic) |
| connected_at | TIMESTAMP | NO | NOW() | When user first connected YouTube channel |
| updated_at | TIMESTAMP | NO | NOW() | When tokens were last updated |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_youtube_channels_user_id | user_id | BTREE | Lookup channel by user (frequent query) |
| idx_youtube_channels_channel_id | channel_id | BTREE | Lookup by YouTube channel ID |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| youtube_channels_user_id_key | UNIQUE | UNIQUE(user_id) - One channel per user |

---

**Table Name**: `episodes`

**Action**: [ ] New Table  [x] Modified Existing

**Schema Definition** (new columns only):
```sql
ALTER TABLE episodes ADD COLUMN youtube_video_id VARCHAR(50);
ALTER TABLE episodes ADD COLUMN youtube_url TEXT;
ALTER TABLE episodes ADD COLUMN youtube_uploaded_at TIMESTAMP;
```

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| youtube_video_id | VARCHAR(50) | YES | NULL | YouTube video ID (e.g., "dQw4w9WgXcQ") |
| youtube_url | TEXT | YES | NULL | Full YouTube video URL |
| youtube_uploaded_at | TIMESTAMP | YES | NULL | When episode was uploaded to YouTube |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_episodes_youtube_video_id | youtube_video_id | BTREE PARTIAL | Lookup episode by YouTube video ID (WHERE youtube_video_id IS NOT NULL) |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (add 1 new table: youtube_channels)
- [x] New table section (youtube_channels)
- [x] Modified table section (episodes - add 3 new columns)
- [x] Indexes section (add 3 new indexes)
- [x] Foreign keys section (youtube_channels.user_id → users.id)
- [x] "Referenced By" section (users table now referenced by youtube_channels)

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
### X.X youtube_channels

Stores YouTube channel connections for users with OAuth 2.0 credentials. Each user can connect one YouTube channel for automatic episode publishing.

**Fields:**
- id (SERIAL, PRIMARY KEY)
- user_id (INTEGER, NOT NULL, UNIQUE) - User who owns this connection (one channel per user)
- channel_id (VARCHAR(255), NOT NULL) - YouTube channel ID from API
- channel_title (VARCHAR(255), NULLABLE) - YouTube channel display name
- access_token (TEXT, NOT NULL) - Encrypted OAuth access token
- refresh_token (TEXT, NOT NULL) - Encrypted OAuth refresh token
- token_expires_at (TIMESTAMP, NOT NULL) - Access token expiration time
- connected_at (TIMESTAMP, DEFAULT NOW()) - When channel was first connected
- updated_at (TIMESTAMP, DEFAULT NOW()) - When tokens were last refreshed

**Indexes:**
- idx_youtube_channels_user_id (user_id)
- idx_youtube_channels_channel_id (channel_id)

**Foreign Keys:**
- user_id → users.id (ON DELETE CASCADE)

**Referenced By:**
- None

**Security Notes:**
- access_token and refresh_token are encrypted at rest using Fernet encryption
- Tokens are decrypted only when needed for YouTube API calls
- Token refresh happens automatically when access_token expires

---

### X.X episodes (YouTube columns added)

**New Fields:**
- youtube_video_id (VARCHAR(50), NULLABLE) - YouTube video ID if uploaded
- youtube_url (TEXT, NULLABLE) - Full YouTube video URL
- youtube_uploaded_at (TIMESTAMP, NULLABLE) - Upload timestamp

**New Indexes:**
- idx_episodes_youtube_video_id (youtube_video_id WHERE youtube_video_id IS NOT NULL)

**Usage:**
- youtube_video_id is NULL if episode not uploaded to YouTube
- Set by background upload job (F044-Part2)
- Used to display YouTube link in UI (F044-Part3)
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include `youtube_channels` table
- [x] Test data factories created for YouTube connections
- [x] Database session fixtures compatible with new schema
- [x] Add fixture for creating test YouTube tokens (non-functional, for testing only)

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Foreign key constraints work in tests (CASCADE on user deletion)

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)

---

### 3.1 Endpoints Added/Modified

**Endpoint 1**: Connect YouTube Channel (OAuth Initiate)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/youtube/connect` |
| **Frontend URL** | `/api/v1/youtube/connect` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User (Pro tier recommended) |

**Request Schema**:
No request body (GET request). Query parameters optional for OAuth state.

**Response Schema (Success - 200 OK)**:
```json
{
  "authUrl": "https://accounts.google.com/o/oauth2/v2/auth?client_id=...&redirect_uri=...&scope=...",
  "state": "random_state_token_for_csrf_protection"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "YouTube integration not configured. Contact administrator."
}
```

**Status Codes**:
- `200 OK` - OAuth URL generated successfully
- `400 Bad Request` - YouTube credentials not configured
- `401 Unauthorized` - Not authenticated
- `409 Conflict` - User already has a connected YouTube channel

**Business Logic**:
1. Check if user already has connected YouTube channel (return 409 if yes)
2. Generate OAuth 2.0 authorization URL with scopes:
   - `https://www.googleapis.com/auth/youtube.upload`
   - `https://www.googleapis.com/auth/youtube.readonly`
3. Include state parameter for CSRF protection
4. Include redirect URI (backend callback endpoint)
5. Return auth URL for frontend to redirect user

---

**Endpoint 2**: OAuth Callback (Receive Authorization Code)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/youtube/callback` |
| **Frontend URL** | N/A (OAuth redirect, not called by frontend directly) |
| **Authentication** | Optional (state token used for user identification) |
| **Authorization** | Public (OAuth flow) |

**Request Schema**:
Query parameters from Google OAuth:
- `code` - Authorization code
- `state` - CSRF protection token (contains user_id)
- `error` (optional) - Error if user denied

**Response Schema (Success - 302 Redirect)**:
Redirects to: `https://podforger.com/dashboard/settings/youtube?status=connected`

**Response Schema (Error - 302 Redirect)**:
Redirects to: `https://podforger.com/dashboard/settings/youtube?status=error&message=...`

**Status Codes**:
- `302 Found` - Redirect to frontend (success or error)
- `400 Bad Request` - Invalid callback parameters

**Business Logic**:
1. Validate state parameter (CSRF check)
2. Exchange authorization code for access_token + refresh_token
3. Call YouTube API to get channel info (channel_id, channel_title)
4. Encrypt access_token and refresh_token using Fernet
5. Store in `youtube_channels` table (INSERT or UPDATE)
6. Calculate token_expires_at (typically now + 3600 seconds)
7. Redirect user to frontend with success status

---

**Endpoint 3**: Get Connected YouTube Channel

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/youtube/channel` |
| **Frontend URL** | `/api/v1/youtube/channel` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Request Schema**:
No request body (GET request).

**Response Schema (Success - 200 OK)**:
```json
{
  "channelId": "UC_x5XG1OV2P6uZZ5FSM9Ttw",
  "channelTitle": "My Awesome Channel",
  "connectedAt": "2025-11-09T14:30:00Z",
  "isConnected": true
}
```

**Response Schema (Not Connected - 404 Not Found)**:
```json
{
  "detail": "No YouTube channel connected",
  "isConnected": false
}
```

**Status Codes**:
- `200 OK` - Channel connected, details returned
- `404 Not Found` - No channel connected for this user
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Query `youtube_channels` table by user_id
2. If found: Return channel info (do NOT return tokens)
3. If not found: Return 404

---

**Endpoint 4**: Disconnect YouTube Channel

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/youtube/channel` |
| **Frontend URL** | `/api/v1/youtube/channel` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Request Schema**:
No request body (DELETE request).

**Response Schema (Success - 200 OK)**:
```json
{
  "message": "YouTube channel disconnected successfully"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "No YouTube channel connected"
}
```

**Status Codes**:
- `200 OK` - Channel disconnected
- `404 Not Found` - No channel was connected
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Query `youtube_channels` table by user_id
2. If found: DELETE row
3. If not found: Return 404
4. Also clear youtube_video_id, youtube_url from user's episodes (optional cleanup)

---

**Endpoint 5**: Refresh YouTube Access Token (Internal Helper)

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/youtube/refresh-token` (Internal only, not exposed to frontend) |
| **Frontend URL** | N/A |
| **Authentication** | Internal service call |
| **Authorization** | Service-to-service |

**Request Schema**:
```json
{
  "userId": 123
}
```

**Response Schema (Success - 200 OK)**:
```json
{
  "accessToken": "new_encrypted_access_token",
  "expiresAt": "2025-11-09T15:30:00Z"
}
```

**Status Codes**:
- `200 OK` - Token refreshed
- `400 Bad Request` - Refresh failed (user must re-authorize)
- `404 Not Found` - No channel connected

**Business Logic**:
1. Get user's youtube_channels row
2. Decrypt refresh_token
3. Call Google OAuth token refresh endpoint
4. Encrypt new access_token
5. Update youtube_channels row with new token and expires_at
6. Return new token (for immediate use by caller)

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent
- [x] Query parameters documented
- [x] Request/response schemas match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/youtube/connect | /api/v1/youtube/connect | ✅ |
| /api/v1/youtube/callback | N/A (OAuth redirect) | ✅ |
| /api/v1/youtube/channel | /api/v1/youtube/channel | ✅ |
| DELETE /api/v1/youtube/channel | DELETE /api/v1/youtube/channel | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add 4 new YouTube endpoints)
- [x] Endpoint documentation (full details)
- [x] Request/response examples
- [x] Error response documentation
- [x] Authentication/authorization requirements

**Documentation Snippet** (copy this into api-design.md):
```markdown
### YouTube Integration Endpoints

#### GET /api/v1/youtube/connect

**Description**: Initiate YouTube OAuth 2.0 flow to connect user's YouTube channel.

**Authentication**: Required (JWT token)

**Authorization**: Any authenticated user (Pro tier recommended)

**Response (200 OK)**:
```json
{
  "authUrl": "https://accounts.google.com/o/oauth2/v2/auth?...",
  "state": "csrf_protection_token"
}
```

**Errors**:
- 401: Not authenticated
- 409: User already has connected YouTube channel

---

#### GET /api/v1/youtube/callback

**Description**: OAuth callback endpoint (redirected from Google after user authorizes).

**Authentication**: Not required (uses state token)

**Authorization**: Public

**Query Parameters**:
- `code` (string, required): Authorization code from Google
- `state` (string, required): CSRF token
- `error` (string, optional): Error if user denied

**Response**: 302 Redirect to frontend with status parameter

---

#### GET /api/v1/youtube/channel

**Description**: Get connected YouTube channel info for current user.

**Authentication**: Required (JWT token)

**Response (200 OK)**:
```json
{
  "channelId": "UC_x5XG1OV2P6uZZ5FSM9Ttw",
  "channelTitle": "My Channel",
  "connectedAt": "2025-11-09T14:30:00Z",
  "isConnected": true
}
```

**Errors**:
- 401: Not authenticated
- 404: No channel connected

---

#### DELETE /api/v1/youtube/channel

**Description**: Disconnect YouTube channel for current user.

**Authentication**: Required (JWT token)

**Response (200 OK)**:
```json
{
  "message": "YouTube channel disconnected successfully"
}
```

**Errors**:
- 401: Not authenticated
- 404: No channel connected
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Configuration data needed (complete sections below)

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `F044_part1_youtube_config_seed.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F044-Part1: YouTube Integration Configuration Seed Data
-- Description: Add YouTube API configuration to podforger_config table
-- Idempotent: Can be run multiple times safely

-- YouTube OAuth configuration
INSERT INTO podforger_config (config_key, config_value, description)
VALUES
  ('youtube_oauth_enabled', 'false', 'Enable YouTube OAuth integration (set to true when credentials configured)'),
  ('youtube_client_id', '', 'YouTube OAuth client ID (set in environment variables)'),
  ('youtube_client_secret', '', 'YouTube OAuth client secret (set in environment variables)'),
  ('youtube_redirect_uri', 'http://localhost:8000/api/v1/youtube/callback', 'OAuth redirect URI (update for production)'),
  ('youtube_upload_quota_limit', '10000', 'Daily YouTube API quota limit (default: 10000 units)'),
  ('youtube_max_video_size_mb', '256', 'Maximum video file size in MB (YouTube limit: 256GB, we use 256MB for safety)')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      description = EXCLUDED.description;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually: `psql -d podforger < database/seed/F044_part1_youtube_config_seed.sql`
- [ ] Seed file can be run multiple times without errors
- [ ] Seed data appears correctly in podforger_config table

#### Rollback Seed Data (if needed)
```sql
-- Rollback seed data if deployment fails
DELETE FROM podforger_config WHERE config_key IN (
  'youtube_oauth_enabled',
  'youtube_client_id',
  'youtube_client_secret',
  'youtube_redirect_uri',
  'youtube_upload_quota_limit',
  'youtube_max_video_size_mb'
);
```

---

### 4.2 Environment Variables

**New Environment Variables**:

| Variable Name | Required | Default | Description |
|---------------|----------|---------|-------------|
| YOUTUBE_CLIENT_ID | Yes | - | YouTube OAuth client ID from Google Cloud Console |
| YOUTUBE_CLIENT_SECRET | Yes | - | YouTube OAuth client secret |
| YOUTUBE_REDIRECT_URI | Yes | http://localhost:8000/api/v1/youtube/callback | OAuth redirect URI (must match Google Console) |
| ENCRYPTION_KEY | Yes | - | Fernet encryption key for tokens (32 bytes base64) |

**Configuration Documentation**:
- [x] Add to `.env.example`
- [x] Document in `CONTRIBUTING.md` or `INSTALL.md`
- [x] Validate in application startup

**.env.example snippet**:
```bash
# YouTube Integration (F044)
YOUTUBE_CLIENT_ID=your_client_id.apps.googleusercontent.com
YOUTUBE_CLIENT_SECRET=your_client_secret
YOUTUBE_REDIRECT_URI=http://localhost:8000/api/v1/youtube/callback
ENCRYPTION_KEY=your_32_byte_base64_fernet_key
```

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_youtube_oauth_service.py`

**Test Cases Required** (30+ tests):

#### OAuth Flow Tests
```python
def test_generate_oauth_url_includes_required_scopes():
    """Test that OAuth URL includes YouTube upload and readonly scopes"""
    # Arrange
    service = YouTubeOAuthService()
    user_id = 123

    # Act
    result = service.generate_oauth_url(user_id)

    # Assert
    assert "youtube.upload" in result["authUrl"]
    assert "youtube.readonly" in result["authUrl"]
    assert "state" in result
```

**Additional OAuth Test Cases**:
- [ ] Test OAuth URL includes client_id
- [ ] Test OAuth URL includes redirect_uri
- [ ] Test state parameter is cryptographically random
- [ ] Test state parameter encodes user_id
- [ ] Test OAuth URL validation

#### Token Exchange Tests
```python
@pytest.mark.asyncio
async def test_exchange_code_for_tokens_success():
    """Test successful exchange of authorization code for tokens"""
    # Arrange
    service = YouTubeOAuthService()
    mock_google_response = {
        "access_token": "ya29.access_token",
        "refresh_token": "1//refresh_token",
        "expires_in": 3600
    }

    # Act
    result = await service.exchange_code_for_tokens("auth_code_123")

    # Assert
    assert result["access_token"] is not None
    assert result["refresh_token"] is not None
    assert result["expires_in"] == 3600
```

**Additional Token Exchange Test Cases**:
- [ ] Test exchange with invalid code returns error
- [ ] Test exchange with expired code returns error
- [ ] Test token encryption after exchange
- [ ] Test token expiration calculation

#### Token Storage Tests
```python
@pytest.mark.asyncio
async def test_store_youtube_channel_encrypts_tokens():
    """Test that tokens are encrypted before storing in database"""
    # Arrange
    service = YouTubeOAuthService()
    user_id = 123
    channel_data = {
        "channel_id": "UC_test",
        "channel_title": "Test Channel",
        "access_token": "plaintext_access",
        "refresh_token": "plaintext_refresh"
    }

    # Act
    await service.store_youtube_channel(user_id, channel_data)

    # Assert
    stored = await db.get_youtube_channel(user_id)
    assert stored.access_token != "plaintext_access"  # Encrypted
    assert stored.refresh_token != "plaintext_refresh"  # Encrypted
```

**Additional Storage Test Cases**:
- [ ] Test storing channel replaces existing (UNIQUE constraint)
- [ ] Test storing channel creates new if none exists
- [ ] Test token decryption retrieves original value
- [ ] Test CASCADE delete when user deleted

#### Token Refresh Tests
```python
@pytest.mark.asyncio
async def test_refresh_access_token_when_expired():
    """Test automatic token refresh when access_token expired"""
    # Arrange
    service = YouTubeOAuthService()
    user_id = 123
    # Create expired token
    await create_expired_youtube_token(user_id)

    # Act
    new_token = await service.get_valid_access_token(user_id)

    # Assert
    assert new_token is not None
    stored = await db.get_youtube_channel(user_id)
    assert stored.token_expires_at > datetime.now()  # Updated
```

**Additional Refresh Test Cases**:
- [ ] Test refresh with valid refresh_token succeeds
- [ ] Test refresh with invalid refresh_token fails
- [ ] Test refresh updates expires_at in database
- [ ] Test refresh encrypts new access_token
- [ ] Test get_valid_access_token returns cached if not expired

#### Channel Info Tests
```python
@pytest.mark.asyncio
async def test_get_channel_info_from_youtube_api():
    """Test fetching channel info from YouTube API"""
    # Arrange
    service = YouTubeOAuthService()
    access_token = "valid_token"
    mock_youtube_response = {
        "items": [{
            "id": "UC_channel_id",
            "snippet": {"title": "Channel Title"}
        }]
    }

    # Act
    result = await service.get_channel_info(access_token)

    # Assert
    assert result["channel_id"] == "UC_channel_id"
    assert result["channel_title"] == "Channel Title"
```

**Additional Channel Info Test Cases**:
- [ ] Test channel info with no channel returns error
- [ ] Test channel info with API error handled gracefully
- [ ] Test channel info with rate limit handled

#### Disconnect Tests
```python
@pytest.mark.asyncio
async def test_disconnect_youtube_channel_deletes_record():
    """Test disconnecting channel removes database record"""
    # Arrange
    service = YouTubeOAuthService()
    user_id = 123
    await create_youtube_channel(user_id)

    # Act
    await service.disconnect_youtube_channel(user_id)

    # Assert
    channel = await db.get_youtube_channel(user_id)
    assert channel is None
```

**Additional Disconnect Test Cases**:
- [ ] Test disconnect when no channel connected returns error
- [ ] Test disconnect clears episode YouTube data (optional)

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_youtube_oauth_flow.py`

**Test Cases Required** (15+ tests):

1. `test_oauth_flow_end_to_end_creates_youtube_channel`
2. `test_connect_endpoint_returns_oauth_url`
3. `test_callback_endpoint_stores_tokens_and_redirects`
4. `test_get_channel_endpoint_returns_connected_channel`
5. `test_get_channel_endpoint_404_when_not_connected`
6. `test_disconnect_endpoint_removes_channel`
7. `test_oauth_state_csrf_protection_rejects_invalid_state`
8. `test_token_refresh_happens_automatically_on_expiration`
9. `test_one_channel_per_user_constraint_enforced`
10. `test_channel_deleted_when_user_deleted_cascade`
11. `test_encryption_roundtrip_for_tokens`
12. `test_youtube_api_quota_tracking` (if implemented)
13. `test_concurrent_token_refresh_handled_safely`
14. `test_invalid_oauth_code_returns_error`
15. `test_user_denied_oauth_redirects_with_error`

---

### 5.3 Frontend Tests (if applicable)

**Not applicable for Part 1** (backend only). Frontend tests will be in Part 3.

---

### 5.4 E2E Tests (if applicable)

**Not applicable for Part 1** (no UI). E2E tests will be in Part 3.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (all endpoints except OAuth callback)
- [x] **Authorization Required**: User can only manage their own YouTube channel
- [x] **Input Validation**: OAuth codes, state tokens validated
- [x] **Output Sanitization**: Never expose tokens in API responses

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| OAuth state token | Base64 encoded, contains valid user_id, not expired |
| OAuth authorization code | Non-empty string, max 512 chars |
| Access token (internal) | Non-empty, encrypted before storage |
| Refresh token (internal) | Non-empty, encrypted before storage |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator

class OAuthCallbackRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=512)
    state: str = Field(..., min_length=1)

    @validator('state')
    def validate_state_format(cls, v):
        # Decode state token, verify signature, extract user_id
        try:
            decoded = decode_state_token(v)
            if decoded['expires_at'] < datetime.now():
                raise ValueError("State token expired")
            return v
        except Exception:
            raise ValueError("Invalid state token")
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM (parameterized)
- [x] **XSS Prevention**: No user-generated HTML (API only)
- [x] **CSRF Prevention**: OAuth state token for CSRF protection
- [x] **Authentication**: JWT tokens validated on protected endpoints
- [x] **Authorization**: User can only access their own channel data
- [x] **Secrets Management**:
  - YouTube client secret in environment variables
  - Access/refresh tokens encrypted at rest (Fernet)
  - Encryption key in environment variables
- [x] **Rate Limiting**: OAuth endpoints rate-limited (3 requests/hour per user)
- [x] **HTTPS Only**: OAuth redirect URI must use HTTPS in production

**Token Encryption**:
```python
from cryptography.fernet import Fernet
import base64

class TokenEncryption:
    def __init__(self, encryption_key: str):
        self.fernet = Fernet(encryption_key.encode())

    def encrypt_token(self, token: str) -> str:
        """Encrypt token for database storage"""
        encrypted = self.fernet.encrypt(token.encode())
        return base64.b64encode(encrypted).decode()

    def decrypt_token(self, encrypted_token: str) -> str:
        """Decrypt token from database"""
        encrypted = base64.b64decode(encrypted_token.encode())
        return self.fernet.decrypt(encrypted).decode()
```

---

### 6.3 Security Scanning

**Tools to Run**:
- [ ] `bandit -r backend/app/` (Python security scanner)
- [ ] Manual review of token encryption logic
- [ ] Manual review of OAuth state validation

**Expected Result**: No HIGH or CRITICAL severity issues

**Specific Vulnerabilities to Check**:
- Hardcoded secrets (client_id, client_secret) → Must be in env vars
- Tokens stored in plaintext → Must be encrypted
- OAuth CSRF (missing state validation) → State required
- Token exposure in logs → Never log tokens
- Token exposure in API responses → Never return in JSON

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| OAuth URL generation | < 50ms | API monitoring |
| Token exchange | < 2s | Depends on Google API |
| Token refresh | < 1s | Depends on Google API |
| Get channel info | < 100ms | Database query |
| Disconnect channel | < 100ms | Database delete |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Index on `youtube_channels.user_id` (frequent lookup)
- [x] Index on `youtube_channels.channel_id` (YouTube API correlation)
- [x] Index on `episodes.youtube_video_id` (partial index, only non-NULL)
- [x] UNIQUE constraint on `user_id` prevents duplicate channels

**Example Optimized Query**:
```sql
-- GOOD: Uses index on user_id
SELECT * FROM youtube_channels WHERE user_id = 123;

-- GOOD: Uses partial index on youtube_video_id
SELECT * FROM episodes WHERE youtube_video_id = 'dQw4w9WgXcQ';
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Access tokens | In-memory | Until expires_at | On token refresh |
| Channel info | Redis | 1 hour | On disconnect |

**Token Caching**:
```python
from functools import lru_cache
from datetime import datetime

class YouTubeOAuthService:
    _token_cache = {}  # user_id -> (access_token, expires_at)

    async def get_valid_access_token(self, user_id: int) -> str:
        """Get valid access token, refresh if expired, cache result"""
        # Check cache
        if user_id in self._token_cache:
            token, expires_at = self._token_cache[user_id]
            if expires_at > datetime.now():
                return token  # Cache hit

        # Cache miss or expired - fetch from DB
        channel = await db.get_youtube_channel(user_id)

        # Decrypt token
        access_token = self.decrypt_token(channel.access_token)

        # Check if expired
        if channel.token_expires_at <= datetime.now():
            # Refresh token
            access_token = await self.refresh_access_token(user_id)

        # Update cache
        self._token_cache[user_id] = (access_token, channel.token_expires_at)

        return access_token
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/models/youtube_channel.py` - YouTubeChannel SQLAlchemy model
- `backend/app/schemas/youtube.py` - Pydantic schemas for YouTube OAuth
- `backend/app/services/youtube_oauth_service.py` - OAuth business logic
- `backend/app/services/token_encryption_service.py` - Fernet encryption helper
- `backend/app/api/v1/youtube.py` - YouTube API endpoints
- `backend/app/core/config.py` - Add YouTube config settings

**Key Functions/Classes**:

#### YouTubeChannel Model
```python
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime

class YouTubeChannel(Base):
    """YouTube channel OAuth connection for a user"""
    __tablename__ = "youtube_channels"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    channel_id = Column(String(255), nullable=False, index=True)
    channel_title = Column(String(255), nullable=True)
    access_token = Column(Text, nullable=False)  # Encrypted
    refresh_token = Column(Text, nullable=False)  # Encrypted
    token_expires_at = Column(DateTime, nullable=False)
    connected_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relationship
    user = relationship("User", back_populates="youtube_channel")
```

#### YouTubeOAuthService
```python
from typing import Dict, Optional
import httpx
from datetime import datetime, timedelta
from app.services.token_encryption_service import TokenEncryptionService

class YouTubeOAuthService:
    """Handle YouTube OAuth 2.0 flow and token management"""

    def __init__(self, db_session, encryption_service: TokenEncryptionService):
        self.db = db_session
        self.encryption = encryption_service
        self.client_id = settings.YOUTUBE_CLIENT_ID
        self.client_secret = settings.YOUTUBE_CLIENT_SECRET
        self.redirect_uri = settings.YOUTUBE_REDIRECT_URI

    def generate_oauth_url(self, user_id: int) -> Dict[str, str]:
        """
        Generate YouTube OAuth authorization URL

        Args:
            user_id: User ID for state token

        Returns:
            Dict with authUrl and state token
        """
        # Generate CSRF state token
        state = self._generate_state_token(user_id)

        # Build OAuth URL
        scopes = [
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly"
        ]

        auth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth?"
            f"client_id={self.client_id}&"
            f"redirect_uri={self.redirect_uri}&"
            f"response_type=code&"
            f"scope={' '.join(scopes)}&"
            f"state={state}&"
            f"access_type=offline&"
            f"prompt=consent"
        )

        return {"authUrl": auth_url, "state": state}

    async def exchange_code_for_tokens(self, code: str) -> Dict[str, any]:
        """
        Exchange authorization code for access/refresh tokens

        Args:
            code: Authorization code from OAuth callback

        Returns:
            Dict with access_token, refresh_token, expires_in

        Raises:
            HTTPException: If token exchange fails
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "redirect_uri": self.redirect_uri,
                    "grant_type": "authorization_code"
                }
            )

            if response.status_code != 200:
                raise HTTPException(status_code=400, detail="Token exchange failed")

            return response.json()

    async def get_channel_info(self, access_token: str) -> Dict[str, str]:
        """
        Get YouTube channel info using access token

        Args:
            access_token: Valid YouTube access token

        Returns:
            Dict with channel_id and channel_title
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={"part": "snippet", "mine": "true"},
                headers={"Authorization": f"Bearer {access_token}"}
            )

            data = response.json()
            if "items" not in data or len(data["items"]) == 0:
                raise HTTPException(status_code=400, detail="No YouTube channel found")

            channel = data["items"][0]
            return {
                "channel_id": channel["id"],
                "channel_title": channel["snippet"]["title"]
            }

    async def store_youtube_channel(
        self,
        user_id: int,
        channel_id: str,
        channel_title: str,
        access_token: str,
        refresh_token: str,
        expires_in: int
    ) -> None:
        """
        Store YouTube channel connection with encrypted tokens

        Args:
            user_id: User ID
            channel_id: YouTube channel ID
            channel_title: YouTube channel title
            access_token: Access token (will be encrypted)
            refresh_token: Refresh token (will be encrypted)
            expires_in: Seconds until access token expires
        """
        # Encrypt tokens
        encrypted_access = self.encryption.encrypt_token(access_token)
        encrypted_refresh = self.encryption.encrypt_token(refresh_token)

        # Calculate expiration
        expires_at = datetime.now() + timedelta(seconds=expires_in)

        # Upsert (INSERT or UPDATE)
        existing = await self.db.execute(
            select(YouTubeChannel).where(YouTubeChannel.user_id == user_id)
        )
        channel_record = existing.scalar_one_or_none()

        if channel_record:
            # Update existing
            channel_record.channel_id = channel_id
            channel_record.channel_title = channel_title
            channel_record.access_token = encrypted_access
            channel_record.refresh_token = encrypted_refresh
            channel_record.token_expires_at = expires_at
            channel_record.updated_at = datetime.now()
        else:
            # Insert new
            channel_record = YouTubeChannel(
                user_id=user_id,
                channel_id=channel_id,
                channel_title=channel_title,
                access_token=encrypted_access,
                refresh_token=encrypted_refresh,
                token_expires_at=expires_at
            )
            self.db.add(channel_record)

        await self.db.commit()

    async def refresh_access_token(self, user_id: int) -> str:
        """
        Refresh expired access token using refresh token

        Args:
            user_id: User ID

        Returns:
            New access token (decrypted)

        Raises:
            HTTPException: If refresh fails
        """
        # Get channel record
        result = await self.db.execute(
            select(YouTubeChannel).where(YouTubeChannel.user_id == user_id)
        )
        channel = result.scalar_one_or_none()

        if not channel:
            raise HTTPException(status_code=404, detail="No YouTube channel connected")

        # Decrypt refresh token
        refresh_token = self.encryption.decrypt_token(channel.refresh_token)

        # Call Google token refresh endpoint
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token"
                }
            )

            if response.status_code != 200:
                # Refresh failed - user must re-authorize
                raise HTTPException(
                    status_code=400,
                    detail="Token refresh failed. Please reconnect your YouTube channel."
                )

            data = response.json()
            new_access_token = data["access_token"]
            expires_in = data.get("expires_in", 3600)

        # Encrypt and store new access token
        encrypted_access = self.encryption.encrypt_token(new_access_token)
        channel.access_token = encrypted_access
        channel.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
        channel.updated_at = datetime.now()

        await self.db.commit()

        return new_access_token

    async def get_valid_access_token(self, user_id: int) -> str:
        """
        Get valid access token, refreshing if expired

        Args:
            user_id: User ID

        Returns:
            Valid access token (decrypted)
        """
        result = await self.db.execute(
            select(YouTubeChannel).where(YouTubeChannel.user_id == user_id)
        )
        channel = result.scalar_one_or_none()

        if not channel:
            raise HTTPException(status_code=404, detail="No YouTube channel connected")

        # Check if expired
        if channel.token_expires_at <= datetime.now():
            # Refresh token
            return await self.refresh_access_token(user_id)

        # Decrypt and return
        return self.encryption.decrypt_token(channel.access_token)
```

---

### 8.2 Frontend Implementation

**Not applicable for Part 1** (backend only). Frontend will be implemented in Part 3.

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
@pytest.mark.asyncio
async def test_generate_oauth_url_includes_required_scopes():
    """Test OAuth URL generation"""
    service = YouTubeOAuthService(db, encryption_service)
    result = service.generate_oauth_url(user_id=123)

    assert "youtube.upload" in result["authUrl"]
    assert "state" in result
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
def generate_oauth_url(self, user_id: int) -> Dict[str, str]:
    state = "test_state"
    auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?scope=youtube.upload&state={state}"
    return {"authUrl": auth_url, "state": state}
```

**Step 3: REFACTOR (Full Implementation)**
```python
def generate_oauth_url(self, user_id: int) -> Dict[str, str]:
    """Full implementation with all scopes, CSRF protection, etc."""
    # See full implementation above
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Database migration fails in production
- [ ] OAuth flow broken (users cannot connect channels)
- [ ] Token encryption/decryption errors
- [ ] Google API quota exceeded
- [ ] Security vulnerability discovered

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
# Rollback migration
cd backend
alembic downgrade -1

# Verify rollback successful
alembic current
```

**Step 3: Remove Seed Data**
```bash
# Run rollback seed SQL
psql -d podforger < database/seed/F044_part1_youtube_config_seed_rollback.sql
```

**Step 4: Clear Environment Variables**
```bash
# Remove from production .env
unset YOUTUBE_CLIENT_ID
unset YOUTUBE_CLIENT_SECRET
unset YOUTUBE_REDIRECT_URI
```

**Step 5: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/
```

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Database rollback script created
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for Part 1 to be considered complete:

### Functional Criteria
- [ ] User can initiate YouTube OAuth flow (GET /api/v1/youtube/connect)
- [ ] User is redirected to Google OAuth consent screen
- [ ] User can authorize PodForger to access their YouTube channel
- [ ] OAuth callback stores encrypted tokens in database
- [ ] User can view their connected YouTube channel (GET /api/v1/youtube/channel)
- [ ] User can disconnect their YouTube channel (DELETE /api/v1/youtube/channel)
- [ ] Access tokens automatically refresh when expired
- [ ] Only one YouTube channel per user (UNIQUE constraint enforced)

### Technical Criteria
- [ ] `youtube_channels` table created with correct schema
- [ ] `episodes` table has YouTube columns added
- [ ] All indexes created correctly
- [ ] Alembic migration works (upgrade + downgrade)
- [ ] docs/db_datamodel.md updated with new schema
- [ ] docs/api-design.md updated with YouTube endpoints
- [ ] Seed data loads correctly
- [ ] Environment variables validated at startup

### Security Criteria
- [ ] OAuth state token provides CSRF protection
- [ ] Access tokens encrypted at rest (Fernet)
- [ ] Refresh tokens encrypted at rest (Fernet)
- [ ] Tokens never exposed in API responses
- [ ] Tokens never logged
- [ ] YouTube client secret in environment variables (not hardcoded)
- [ ] Encryption key in environment variables (not hardcoded)

### Testing Criteria
- [ ] All unit tests pass (100%)
- [ ] All integration tests pass (100%)
- [ ] Test coverage ≥ 85%
- [ ] No security vulnerabilities (bandit scan clean)
- [ ] No linting errors (ruff, mypy clean)

---

## 11. Definition of Done

All items must be checked before Part 1 is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] Design document complete (this document)
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Code comments added for OAuth flow
- [ ] Docstrings added for all public functions
- [ ] Environment variables documented in `.env.example`

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated
- [ ] Seed data created and tested

### API Alignment ✅
- [ ] `docs/api-design.md` documents all YouTube endpoints
- [ ] Request/response schemas documented
- [ ] OAuth flow documented
- [ ] Error responses documented

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] YouTube OAuth tested end-to-end
- [ ] Token encryption tested
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F044-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F044-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F044-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F044-Part1-implementation-report.md` (created during implementation)
- **Code Review Report**: `docs/reports/F044-Part1-code-review-report.md` (created during review)

### Related Features
- **Depends On**: F025 (Publishing Control)
- **Blocks**: F044-Part2 (Video Upload Service), F044-Part3 (Frontend Integration)
- **Related**: YouTube Data API v3 documentation

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F044-part1-youtube-oauth`
- **Git Commits**: TBD

---

**Document End**
