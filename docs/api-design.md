# PodForger API Design Specification

**Last Updated**: 2025-11-17
**Status**: ✅ Implementation Complete - Phase 1 (100% + EXCEEDS EXPECTATIONS)
**Implemented Endpoints**: 217 (201 + 11 F058 + 2 Audio Streaming + 2 F084 Minute Packages + 1 F091 Landing Page)
**Phase**: Phase 1 Complete - Backend Implementation
**API Version**: v1

**Implementation Summary**:
- 🎯 **212 API Endpoints** across 38 service classes
- ✅ All core CRUD operations implemented
- ✅ Advanced features: Async TTS (DD-16), Multi-LLM, Analytics
- ✅ Admin endpoints with filtering, pagination, analytics
- ✅ Podcast Creation Wizard (DD-F004) - 13 endpoints
- ✅ Enhanced Podcast View (F058) - 11 endpoints
- ✅ User and Admin dashboards fully supported
- 📚 Live API docs available at `/docs` (OpenAPI/Swagger UI)

---

## Table of Contents

1. [API Overview](#api-overview)
   - [Implemented Endpoint Summary](#implemented-endpoint-summary) - 197 endpoints across 15+ categories
2. [Authentication](#authentication)
3. [API Endpoints](#api-endpoints) - Detailed specifications for core endpoints
4. [Data Models](#data-models)
5. [Error Handling](#error-handling)
6. [Rate Limiting](#rate-limiting)
7. [Pagination](#pagination)
8. [Webhooks](#webhooks)
9. [API Versioning](#api-versioning)

---

## API Overview

### Base URL

- **Development**: `http://localhost:8000/api/v1`
- **Production**: `https://api.podforger.com/api/v1`

### API Characteristics

- **Protocol**: REST over HTTPS
- **Data Format**: JSON
- **Authentication**: JWT Bearer tokens
- **Rate Limiting**: 100 requests/minute for authenticated users
- **Pagination**: Cursor-based for large collections
- **Async Operations**: Long-running tasks return 202 Accepted with status polling

### HTTP Methods

| Method | Usage                               |
|--------|-------------------------------------|
| GET    | Retrieve resources                  |
| POST   | Create resources or trigger actions |
| PUT    | Full update of resource             |
| PATCH  | Partial update of resource          |
| DELETE | Remove resource                     |

### Standard Response Codes

| Code | Meaning               | Usage                                      |
|------|-----------------------|--------------------------------------------|
| 200  | OK                    | Successful GET, PUT, PATCH, DELETE         |
| 201  | Created               | Successful POST creating new resource      |
| 202  | Accepted              | Async operation queued                     |
| 204  | No Content            | Successful DELETE with no body             |
| 400  | Bad Request           | Invalid request data                       |
| 401  | Unauthorized          | Missing or invalid authentication          |
| 403  | Forbidden             | Authenticated but insufficient permissions |
| 404  | Not Found             | Resource doesn't exist                     |
| 409  | Conflict              | Resource already exists or state conflict  |
| 422  | Unprocessable Entity  | Validation error                           |
| 429  | Too Many Requests     | Rate limit exceeded                        |
| 500  | Internal Server Error | Server error                               |
| 503  | Service Unavailable   | Temporary unavailability                   |

### Implemented Endpoint Summary

**Total**: 216 endpoints across 17+ resource categories

| Category | Endpoints | Description | Status |
|----------|-----------|-------------|--------|
| **Authentication** | 8 | Registration, login, logout, password reset, email verification | ✅ Complete |
| **User Management** | 12 | User CRUD, profile, preferences, roles, permissions | ✅ Complete |
| **Podcasts** | 28 | CRUD, wizard (DD-F004), scheduling, publishing, analytics | ✅ Complete |
| **F058: Enhanced Podcast View** | 11 | Enhanced detail, cover upload, voice samples, episode metadata, sharing, soft delete | ✅ Complete |
| **Episodes** | 26 | CRUD, generation, status tracking, audio streaming with range requests | ✅ Complete |
| **Casters** | 18 | CRUD, references, avatars, voice samples, personality traits | ✅ Complete |
| **RSS Sources** | 16 | CRUD, feed fetching, article extraction, classification | ✅ Complete |
| **Topics** | 12 | Discovery, classification, assignment to episodes | ✅ Complete |
| **Content Areas** | 8 | CRUD, topic keywords, RSS source mapping | ✅ Complete |
| **LLM Configurations** | 14 | Multi-provider support (Ollama, OpenAI, Anthropic), usage tracking | ✅ Complete |
| **Scheduled Tasks** | 10 | Cron management, task execution, status tracking | ✅ Complete |
| **Audio/TTS** | 16 | Async TTS jobs (DD-16), audio generation, file streaming | ✅ Complete |
| **Admin Dashboard** | 18 | Advanced analytics, system health, user management (DD-F005) | ✅ Complete |
| **Observability** | 8 | Logs, metrics, health checks, Langfuse integration | ✅ Complete |
| **Analytics** | 5 | Usage stats, cost tracking, performance metrics | ✅ Complete |
| **F084: Minute Packages** | 2 | A la carte minute package listing, Stripe Checkout integration | ✅ Complete |

**Advanced Features Implemented**:
- ✅ **DD-16**: Async TTS Job Architecture (non-blocking audio generation)
- ✅ **DD-F004**: 5-Step Podcast Creation Wizard (13 dedicated endpoints)
- ✅ **DD-F005**: Advanced Admin Dashboard (18 analytics endpoints)
- ✅ **F084**: A La Carte Minute Packages (2 endpoints, Stripe Checkout webhook)
- ✅ Multi-LLM provider support (Ollama, OpenAI, Anthropic)
- ✅ Comprehensive filtering, pagination, sorting on all list endpoints
- ✅ Real-time observability with Langfuse, Prometheus, Structlog

**Interactive API Documentation**:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

**Note**: This document provides detailed specifications for core endpoints. For a complete list of all 197 endpoints with request/response schemas, please refer to the interactive API documentation at `/docs`.

---

## Authentication

### Registration

**POST** `/auth/register`

Register a new user account.

**Request**:
```json
{
  "email": "user@example.com",
  "password": "securePassword123!",
  "first_name": "John",
  "last_name": "Doe"
}
```

**Response** (201):
```json
{
  "user_id": 123,
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "is_verified": false,
  "created_at": "2025-10-25T10:00:00Z"
}
```

**Validation Rules**:
- Email: Valid email format, unique
- Password: Min 8 chars, must include uppercase, lowercase, number, special char
- First name: Optional, max 100 chars
- Last name: Optional, max 100 chars

**Note**: User model updated in migration `0208a9ac0c9a` to split `full_name` into `first_name` and `last_name`.

### Email Verification

**POST** `/auth/verify-email`

Verify email address with token sent via email.

**Request**:
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response** (200):
```json
{
  "message": "Email verified successfully",
  "is_verified": true
}
```

### Login

**POST** `/auth/login`

Authenticate and receive JWT token.

**Request**:
```json
{
  "email": "user@example.com",
  "password": "securePassword123!"
}
```

**Response** (200):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "user_id": 123,
    "email": "user@example.com",
    "full_name": "John Doe",
    "role": "user"
  }
}
```

**Error Response** (401):
```json
{
  "detail": "Incorrect email or password"
}
```

### Password Reset Request

**POST** `/auth/forgot-password`

Request password reset email.

**Request**:
```json
{
  "email": "user@example.com"
}
```

**Response** (200):
```json
{
  "message": "Password reset email sent if account exists"
}
```

### Password Reset Confirmation

**POST** `/auth/reset-password`

Reset password with token.

**Request**:
```json
{
  "token": "reset_token_here",
  "new_password": "newSecurePassword123!"
}
```

**Response** (200):
```json
{
  "message": "Password reset successfully"
}
```

### Logout

**POST** `/auth/logout`

Invalidate current token (optional, client-side token removal is sufficient).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "message": "Logged out successfully"
}
```

### Token Refresh

**POST** `/auth/refresh`

Refresh access token before expiration.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "access_token": "new_token_here",
  "token_type": "bearer",
  "expires_in": 3600
}
```

---

## API Endpoints

### API Endpoints Overview

The following table provides a comprehensive overview of all API endpoints, their authentication requirements, and access control.

| Method | URL                                       | Description                                | User Profile          |
|--------|-------------------------------------------|--------------------------------------------|-----------------------|
| **Authentication**                                                                                                      |
| POST   | `/auth/register`                          | Register a new user account                | Public                |
| POST   | `/auth/verify-email`                      | Verify email address with token            | Public                |
| POST   | `/auth/login`                             | Authenticate and receive JWT token         | Public                |
| POST   | `/auth/forgot-password`                   | Request password reset email               | Public                |
| POST   | `/auth/reset-password`                    | Reset password with token                  | Public                |
| POST   | `/auth/logout`                            | Invalidate current access token            | Authenticated         |
| POST   | `/auth/refresh`                           | Refresh access token before expiration     | Authenticated         |
| **Podcasts**                                                                                                            |
| GET    | `/podcasts`                               | List user's podcasts with filters          | Authenticated (Owner) |
| GET    | `/podcasts/{podcast_id}`                  | Get detailed podcast information           | Authenticated (Owner) |
| POST   | `/podcasts`                               | Create a new podcast                       | Authenticated (Owner) |
| PUT    | `/podcasts/{podcast_id}`                  | Full update of podcast                     | Authenticated (Owner) |
| PATCH  | `/podcasts/{podcast_id}`                  | Partial update of podcast                  | Authenticated (Owner) |
| DELETE | `/podcasts/{podcast_id}`                  | Soft delete a podcast                      | Authenticated (Owner) |
| **Episodes**                                                                                                            |
| GET    | `/podcasts/{podcast_id}/episodes`         | List episodes for a podcast                | Authenticated (Owner) |
| GET    | `/episodes/{episode_id}`                  | Get detailed episode information           | Authenticated (Owner) |
| POST   | `/episodes/generate`                      | Trigger episode generation (async)         | Authenticated (Owner) |
| POST   | `/episodes/{episode_id}/regenerate`       | Regenerate existing episode                | Authenticated (Owner) |
| DELETE | `/episodes/{episode_id}`                  | Delete episode and audio files             | Authenticated (Owner) |
| **RSS Sources**                                                                                                         |
| GET    | `/podcasts/{podcast_id}/rss-sources`      | List RSS sources for a podcast             | Authenticated (Owner) |
| POST   | `/podcasts/{podcast_id}/rss-sources`      | Add new RSS source to podcast              | Authenticated (Owner) |
| PATCH  | `/rss-sources/{source_id}`                | Update RSS source configuration            | Authenticated (Owner) |
| DELETE | `/rss-sources/{source_id}`                | Remove RSS source from podcast             | Authenticated (Owner) |
| **Articles**                                                                                                            |
| GET    | `/podcasts/{podcast_id}/articles`         | List fetched articles for a podcast        | Authenticated (Owner) |
| GET    | `/articles/{article_id}`                  | Get full article details including content | Authenticated (Owner) |
| POST   | `/podcasts/{podcast_id}/classify`         | Trigger article classification (async)     | Authenticated (Owner) |
| **Casters**                                                                                                             |
| GET    | `/podcasts/{podcast_id}/casters`          | List podcast casters                       | Authenticated (Owner) |
| POST   | `/podcasts/{podcast_id}/casters`          | Add new caster to podcast                  | Authenticated (Owner) |
| PATCH  | `/casters/{caster_id}`                    | Update caster details                      | Authenticated (Owner) |
| DELETE | `/casters/{caster_id}`                    | Remove caster from podcast                 | Authenticated (Owner) |
| **LLM Configurations**                                                                                                  |
| GET    | `/admin/llm-configs`                      | List available LLM configurations          | Admin                 |
| POST   | `/admin/llm-configs`                      | Add new LLM configuration                  | Admin                 |
| **User Account**                                                                                                        |
| GET    | `/users/me`                               | Get current authenticated user details     | Authenticated         |
| PATCH  | `/users/me`                               | Update current user profile                | Authenticated         |
| POST   | `/users/me/change-password`               | Change current user password               | Authenticated         |
| **Subscriptions**                                                                                                       |
| GET    | `/users/me/subscription`                  | Get current subscription details           | Authenticated         |
| POST   | `/subscriptions`                          | Create new subscription (Stripe)           | Authenticated         |
| POST   | `/subscriptions/{subscription_id}/cancel` | Cancel subscription at period end          | Authenticated (Owner) |
| **Billing Packages (F084)**                                                                                             |
| GET    | `/billing/packages`                       | List active minute packages for purchase   | Public                |
| POST   | `/billing/packages/{package_id}/checkout` | Create Stripe Checkout session for package | Authenticated         |
| **Admin Endpoints**                                                                                                     |
| GET    | `/admin/users`                            | List all users with filters                | Admin                 |
| GET    | `/admin/dashboard`                        | Get admin dashboard metrics                | Admin                 |
| **TTS Job Management**                                                                                                  |
| POST   | `/tts/jobs`                               | Submit TTS job (async, returns job_id)     | Internal Service      |
| GET    | `/tts/jobs/{job_id}`                      | Get TTS job status and audio file path     | Internal Service      |
| POST   | `/tts/jobs/{job_id}/retry`                | Retry failed TTS job                       | Internal Service      |
| **Podcast Management**                                                                                                  |
| GET    | `/api/v1/public/podcasts`                 | Retrieve paginated list of public podcasts | Public                |
| GET    | `/api/v1/public/podcasts/{podcast_id}`    | Get detailed info for single public podcast| Public                |
| GET    | `/api/v1/public/podcasts/landing-page`    | Get landing page featured podcasts (F091)  | Public                |
| GET    | `/api/v1/podcasts`                        | List Users Podcasta                        | Authenticated (Owner) |
| GET    | `/api/v1/podcasts/{podcast_id}`           | Details for User Podcasts                  | Authenticated (Owner) |
| POST   | `/api/v1/podcasts/{podcast_id}/privacy`   | Update podcast public/private status       | Authenticated (Owner) |
| **User Management**                                                                                                     |
| GET    | `/api/v1/users/dashboard`                 | Retreive User specific Statistics          | Authenticated (Owner) |
| GET    | `/api/v1/casters/reference`               | Get default Casters                        | Authenticated         |
| GET    | `/api/v1/casters/reference/{caster_ref_id}`| Get default Casters Details               | Authenticated         |
| GET    | `/api/v1/users/profile`                   | Retrieve authenticated user's profile      | Authenticated (Owner) |
| POST   |  `/api/v1/users/profile`                  | Update authenticated user's profile fields | Authenticated (Owner) |
| GET    | `/api/v1/users/profile/activity`          | Retrieve user's podcast activity statistics| Authenticated (Owner) |


**User Profile Definitions**:
- **Public**: No authentication required
- **Authenticated**: Valid JWT bearer token required
- **Authenticated (Owner)**: Valid JWT token + resource must belong to authenticated user
- **Admin**: Valid JWT token + user role must be "admin"
- **Internal Service**: Service-to-service communication (no user authentication required)

---

### Podcasts

#### List Podcasts

**GET** `/podcasts`

List user's podcasts.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Query Parameters**:
- `limit` (integer, optional): Results per page (default: 20, max: 100)
- `cursor` (string, optional): Pagination cursor
- `status` (string, optional): Filter by status (`active`, `inactive`)

**Response** (200):
```json
{
  "data": [
    {
      "podcast_id": 1,
      "title": "Tech News Daily",
      "description": "Daily technology news podcast",
      "language": "en",
      "status": "active",
      "episode_count": 45,
      "episodeStats": {
        "total": 45,
        "published": 42,
        "draft": 2,
        "generating": 1,
        "lastGeneratedDate": "2025-10-25T08:30:00Z"
      },
      "created_at": "2025-01-15T10:00:00Z",
      "updated_at": "2025-10-25T08:30:00Z"
    }
  ],
  "pagination": {
    "next_cursor": "eyJpZCI6IDJ9",
    "has_more": false
  }
}
```

#### Get Podcast

**GET** `/podcasts/{podcast_id}`

Get detailed podcast information.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily technology news podcast",
  "language": "en",
  "status": "active",
  "topic_keywords": ["technology", "AI", "software"],
  "casters": [
    {
      "caster_id": 1,
      "name": "Alex",
      "voice_id": "voice_alex_001",
      "personality_traits": ["enthusiastic", "knowledgeable"]
    },
    {
      "caster_id": 2,
      "name": "Sam",
      "voice_id": "voice_sam_002",
      "personality_traits": ["analytical", "humorous"]
    }
  ],
  "rss_sources": [
    {
      "source_id": 1,
      "name": "TechCrunch",
      "url": "https://techcrunch.com/feed/",
      "fetch_frequency": "hourly",
      "is_active": true
    }
  ],
  "episode_count": 45,
  "episodeStats": {
    "total": 45,
    "published": 42,
    "draft": 2,
    "generating": 1,
    "lastGeneratedDate": "2025-10-25T08:30:00Z"
  },
  "total_duration_minutes": 2250,
  "created_at": "2025-01-15T10:00:00Z",
  "updated_at": "2025-10-25T08:30:00Z"
}
```

#### Create Podcast

**POST** `/podcasts`

Create a new podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "title": "Tech News Daily",
  "description": "Daily technology news podcast",
  "language": "en",
  "topic_keywords": ["technology", "AI", "software"],
  "casters": [
    {
      "name": "Alex",
      "voice_id": "voice_alex_001",
      "personality_traits": ["enthusiastic", "knowledgeable"],
      "bio": "Tech enthusiast with 10 years in software development"
    },
    {
      "name": "Sam",
      "voice_id": "voice_sam_002",
      "personality_traits": ["analytical", "humorous"],
      "bio": "AI researcher and tech commentator"
    }
  ],
  "rss_sources": [
    {
      "name": "TechCrunch",
      "url": "https://techcrunch.com/feed/",
      "fetch_frequency": "hourly"
    }
  ]
}
```

**Response** (201):
```json
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily technology news podcast",
  "language": "en",
  "status": "active",
  "created_at": "2025-10-25T10:00:00Z"
}
```

**Validation Rules**:
- Title: Required, 3-200 chars, unique per user
- Description: Optional, max 1000 chars
- Language: Required, ISO 639-1 code (en, es, fr, etc.)
- Topic keywords: Required, 1-20 keywords, each 2-50 chars
- Casters: Required, 1-4 casters
- RSS sources: Required, 1-10 sources

#### Update Podcast

**PUT** `/podcasts/{podcast_id}`

Full update of podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**: Same as Create Podcast

**Response** (200):
```json
{
  "podcast_id": 1,
  "title": "Tech News Daily - Updated",
  "description": "Updated description",
  "updated_at": "2025-10-25T11:00:00Z"
}
```

#### Patch Podcast

**PATCH** `/podcasts/{podcast_id}`

Partial update of podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request** (example - update only title):
```json
{
  "title": "Tech News Daily - New Title"
}
```

**Response** (200):
```json
{
  "podcast_id": 1,
  "title": "Tech News Daily - New Title",
  "updated_at": "2025-10-25T11:15:00Z"
}
```

#### Delete Podcast

**DELETE** `/podcasts/{podcast_id}`

Soft delete a podcast (sets status to inactive).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (204): No content

---

### F058: Enhanced Podcast View

**Feature**: F058 Backend - Enhanced Podcast View API
**Status**: ✅ Implemented (2025-11-12)
**Endpoints**: 11 endpoints for enhanced podcast management, episode metadata, sharing, and media streaming

#### Enhanced Podcast Detail

**GET** `/podcasts/{podcast_id}` (Enhanced version)

Get podcast with all relationships loaded (casters, content areas, schedule, episode stats).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "podcast_id": 123,
  "title": "Tech News Daily",
  "description": "Daily technology news and analysis",
  "language_code": "en",
  "cover_image_url": "/api/v1/podcasts/123/cover",
  "is_active": true,
  "schedule": {
    "frequency": "weekly",
    "day_of_week": 0,
    "time_of_day": "09:00"
  },
  "casters": [
    {
      "caster_id": 1,
      "caster_name": "Alex Johnson",
      "caster_bio": "Tech enthusiast",
      "personality_traits": ["enthusiastic", "knowledgeable"],
      "expertise_areas": ["AI", "Software Development"],
      "voice_sample_url": "/api/v1/casters/1/voice-sample"
    }
  ],
  "content_areas": [
    {
      "content_area_id": 1,
      "name": "Technology",
      "slug": "technology",
      "icon_name": "🔬"
    }
  ],
  "episode_stats": {
    "total": 42,
    "completed": 40,
    "failed": 2
  }
}
```

#### Update Podcast (Enhanced)

**PUT** `/podcasts/{podcast_id}` (Enhanced version)

Update podcast configuration including schedule and content areas.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request Body**:
```json
{
  "title": "Tech News Daily - Updated",
  "description": "Updated description",
  "schedule": {
    "frequency": "daily",
    "time_of_day": "08:00"
  },
  "caster_ids": [1, 2, 3],
  "content_area_ids": [1, 3, 5]
}
```

**Validation**:
- Max 5 content areas
- Schedule validation by frequency type
- All caster/content area IDs must exist

**Response** (200):
```json
{
  "podcast_id": 123,
  "title": "Tech News Daily - Updated",
  "updated_date": "2025-11-12T10:30:00Z",
  "message": "Podcast updated successfully"
}
```

#### Upload Cover Image

**POST** `/podcasts/{podcast_id}/cover`

Upload and optionally crop podcast cover image.

**Headers**:
```
Authorization: Bearer <access_token>
Content-Type: multipart/form-data
```

**Request Body** (multipart/form-data):
- `file`: Image file (JPEG, PNG, WebP)
- `crop_x`: Crop X coordinate (optional)
- `crop_y`: Crop Y coordinate (optional)
- `crop_width`: Crop width (optional)
- `crop_height`: Crop height (optional)

**Validation**:
- File types: image/jpeg, image/png, image/webp
- Max size: 4MB
- Min dimensions: 400x400
- Crop bounds must be within image

**Response** (201):
```json
{
  "podcast_id": 123,
  "cover_image_url": "/api/v1/podcasts/123/cover?v=1731321000",
  "message": "Cover image uploaded successfully"
}
```

#### Get Cover Image

**GET** `/podcasts/{podcast_id}/cover`

Stream podcast cover image.

**Response** (200):
- Content-Type: image/jpeg, image/png, or image/webp
- Cache-Control: public, max-age=86400 (24 hours)
- Binary image data

**Response** (404): Podcast or cover image not found

#### Get Caster Voice Sample

**GET** `/casters/{caster_id}/voice-sample`

Stream caster voice sample with fallback to caster_ref.

**Fallback Logic**:
1. Check caster.caster_ref_id
2. Load caster_ref.voice_sample (BYTEA)
3. Stream with appropriate content-type

**Response** (200):
- Content-Type: audio/wav, audio/mpeg, etc.
- Content-Disposition: inline
- Cache-Control: public, max-age=3600 (1 hour)
- Binary audio data

**Response** (404): Caster not found or no voice sample available

#### Get Episode Segments

**GET** `/episodes/{episode_id}/segments`

Get all segments for an episode with audio paths.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
[
  {
    "segment_id": 1001,
    "segment_order": 1,
    "segment_type": "intro",
    "script_text": "Welcome to Tech News Daily...",
    "audio_file_path": "/output/episodes/456/segment_1001.wav",
    "audio_duration_seconds": 30
  },
  {
    "segment_id": 1002,
    "segment_order": 2,
    "segment_type": "topic",
    "script_text": "Today's first story...",
    "audio_file_path": "/output/episodes/456/segment_1002.wav",
    "audio_duration_seconds": 210
  }
]
```

#### Stream Segment Audio

**GET** `/segments/{segment_id}/audio`

Stream individual segment audio file.

**Response** (200):
- Content-Type: audio/mpeg, audio/wav, etc. (from file extension)
- Content-Disposition: inline
- Accept-Ranges: bytes
- Cache-Control: public, max-age=3600 (1 hour)
- Binary audio data

**Response** (404): Segment or audio file not found

#### Update Episode Metadata

**PATCH** `/episodes/{episode_id}/metadata`

Update episode title and/or description.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request Body**:
```json
{
  "title": "New Episode Title",
  "description": "Updated description"
}
```

**Validation**:
- Either field optional (partial update)
- Title max length: 200 characters

**Response** (200):
```json
{
  "episode_id": 456,
  "title": "New Episode Title",
  "description": "Updated description",
  "updated_date": "2025-11-12T10:45:00Z",
  "message": "Episode metadata updated successfully"
}
```

#### Generate Episode Share Token

**POST** `/episodes/{episode_id}/share`

Generate JWT token for episode sharing.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Query Parameters**:
- `expires_hours` (integer, optional): Token expiry in hours (default: 72)

**Response** (200):
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expires_hours": 72
}
```

**JWT Payload**:
```json
{
  "episode_id": 123,
  "type": "episode_share",
  "exp": 1731446400
}
```

#### Archive Podcast (Soft Delete)

**DELETE** `/podcasts/{podcast_id}`

Soft delete (archive) a podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Behavior**:
- Sets `is_active = false`
- Preserves all data (episodes, audio files)
- Can be restored by setting `is_active = true`

**Response** (204): No Content

**Response** (404): Podcast not found

#### Archive Episode (Soft Delete)

**DELETE** `/episodes/{episode_id}`

Soft delete (archive) an episode.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Behavior**:
- Sets `is_active = false`
- Sets `archived_at = now()`
- Preserves audio files and segments

**Response** (204): No Content

**Response** (404): Episode not found

---

### Episodes

#### List Episodes

**GET** `/podcasts/{podcast_id}/episodes`

List episodes for a podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Query Parameters**:
- `limit` (integer, optional): Results per page (default: 20, max: 100)
- `cursor` (string, optional): Pagination cursor
- `status` (string, optional): Filter by status (pending, completed, failed, etc.)
- `date_from` (string, optional): Filter episodes from date (YYYY-MM-DD)
- `date_to` (string, optional): Filter episodes until date (YYYY-MM-DD)

**Response** (200):
```json
{
  "data": [
    {
      "episode_id": 101,
      "podcast_id": 1,
      "title": "Tech News - October 25, 2025",
      "description": "Today's top technology stories",
      "status": "completed",
      "duration_seconds": 1800,
      "audio_url": "https://cdn.podforger.com/audio/ep101.mp3",
      "date": "2025-10-25",
      "created_at": "2025-10-25T06:00:00Z",
      "completed_at": "2025-10-25T06:15:00Z",
      "is_public": true,
      "published_at": "2025-10-25T06:30:00Z"
    }
  ],
  "pagination": {
    "next_cursor": "eyJpZCI6IDEwMn0",
    "has_more": true
  }
}
```

**Episode Publishing Fields (F025)**:
- `is_public` (boolean): Whether the episode is publicly visible in the library. Default: `false`
- `published_at` (datetime, nullable): Timestamp when the episode was made public. `null` if never published

#### Get Episode

**GET** `/episodes/{episode_id}`

Get detailed episode information.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "episode_id": 101,
  "podcast_id": 1,
  "title": "Tech News - October 25, 2025",
  "description": "Today's top technology stories",
  "status": "completed",
  "date": "2025-10-25",
  "duration_seconds": 1800,
  "audio_url": "https://cdn.podforger.com/audio/ep101.mp3",
  "topics": [
    {
      "topic_id": 501,
      "title": "AI Breakthrough in Healthcare",
      "description": "New AI model predicts diseases with 95% accuracy",
      "article_count": 5
    },
    {
      "topic_id": 502,
      "title": "Quantum Computing Milestone",
      "description": "Google achieves quantum supremacy in new benchmark",
      "article_count": 3
    }
  ],
  "segments": [
    {
      "segment_id": 1001,
      "segment_type": "intro",
      "script": "Welcome to Tech News Daily...",
      "duration_seconds": 30,
      "audio_url": "https://cdn.podforger.com/audio/ep101_intro.mp3"
    },
    {
      "segment_id": 1002,
      "segment_type": "topic",
      "script": "Our first story today...",
      "duration_seconds": 300,
      "audio_url": "https://cdn.podforger.com/audio/ep101_topic1.mp3"
    }
  ],
  "generation_stats": {
    "articles_processed": 25,
    "topics_generated": 2,
    "llm_cost_usd": 0.12,
    "tts_minutes": 30,
    "total_generation_time_minutes": 12
  },
  "created_at": "2025-10-25T06:00:00Z",
  "completed_at": "2025-10-25T06:15:00Z",
  "is_public": true,
  "published_at": "2025-10-25T06:30:00Z"
}
```

**Note**: Episode detail also includes `is_public` and `published_at` fields for F025 publishing feature.

#### Generate Episode

**POST** `/episodes/generate`

Trigger episode generation (async operation).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "podcast_id": 1,
  "date": "2025-10-25"
}
```

**Response** (202):
```json
{
  "episode_id": 101,
  "podcast_id": 1,
  "status": "pending",
  "date": "2025-10-25",
  "message": "Episode generation queued",
  "estimated_completion": "2025-10-25T06:15:00Z",
  "status_url": "/api/v1/episodes/101"
}
```

**Polling for Status**:
```bash
# Client polls GET /episodes/101 every 30 seconds
# Until status changes to "completed" or "failed"
```

**Validation Rules**:
- Podcast ID: Must exist and belong to authenticated user
- Date: Must be in YYYY-MM-DD format, not more than 7 days in future
- One episode per podcast per date (409 Conflict if duplicate)

#### Regenerate Episode

**POST** `/episodes/{episode_id}/regenerate`

Regenerate existing episode.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request** (optional parameters):
```json
{
  "regenerate_topics": true,
  "regenerate_scripts": true,
  "regenerate_audio": true
}
```

**Response** (202):
```json
{
  "episode_id": 101,
  "status": "pending",
  "message": "Episode regeneration queued",
  "estimated_completion": "2025-10-25T07:00:00Z"
}
```

#### Delete Episode

**DELETE** `/episodes/{episode_id}`

Delete an episode and associated audio files.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (204): No content

#### Stream Episode Audio

**GET** `/api/v1/episodes/{episode_id}/audio`

Stream episode audio file with HTTP range request support for seeking.

**Headers**:
```
Authorization: Bearer <access_token>
Range: bytes=0-1023 (optional, for partial content)
```

**Response** (200 - Full Content):
- Content-Type: audio/mpeg
- Content-Length: {file_size}
- Accept-Ranges: bytes
- Cache-Control: public, max-age=3600
- Binary audio data

**Response** (206 - Partial Content):
- Content-Type: audio/mpeg
- Content-Range: bytes 0-1023/{total_size}
- Content-Length: 1024
- Accept-Ranges: bytes
- Binary audio data (requested range)

**Response** (403): Forbidden (private podcast, user not owner)
**Response** (404): Episode or audio file not found
**Response** (416): Range Not Satisfiable (invalid byte range)

**Access Control**:
- Public podcasts (`is_public=true`): Any authenticated user can stream
- Private podcasts (`is_public=false`): Only podcast owner can stream

#### Stream Segment Audio

**GET** `/api/v1/episodes/{episode_id}/segments/{segment_id}/audio`

Stream individual segment audio file with HTTP range request support.

**Headers**:
```
Authorization: Bearer <access_token>
Range: bytes=0-1023 (optional, for partial content)
```

**Response** (200 - Full Content):
- Content-Type: audio/mpeg
- Content-Length: {file_size}
- Accept-Ranges: bytes
- Cache-Control: public, max-age=3600
- Binary audio data

**Response** (206 - Partial Content):
- Content-Type: audio/mpeg
- Content-Range: bytes 0-1023/{total_size}
- Content-Length: 1024
- Binary audio data (requested range)

**Response** (403): Forbidden (private podcast, user not owner)
**Response** (404): Segment or audio file not found
**Response** (416): Range Not Satisfiable (invalid byte range)

**Use Case**: Play individual segments in episode detail page, support audio seeking

---

### F056: Recent Episodes Module

The following endpoints support the Recent Episodes feature, enabling users to view and filter their episode history across all podcasts.

#### Get Recent Episodes

**GET** `/api/v1/episodes/recent`

Get recent episodes for authenticated user across all their podcasts.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Query Parameters**:
- `limit` (integer, optional): Number of episodes to return (default: 5, min: 1, max: 100)

**Response** (200):
```json
{
  "total": 42,
  "items": [
    {
      "episode_id": 156,
      "podcast_id": 3,
      "podcast_title": "Daily Tech Digest",
      "podcast_cover_url": "/api/v1/podcasts/3/cover",
      "episode_number": 42,
      "title": "Episode 42: AI Breakthroughs",
      "description": "Latest developments in AI",
      "status": "completed",
      "display_status": "Completed",
      "status_icon": "CheckCircle",
      "status_color": "#10B981",
      "audio_file_path": "episodes/episode_156.mp3",
      "audio_duration_seconds": 900,
      "total_cost_usd": 2.50,
      "created_date": "2025-11-10T08:00:00Z",
      "completed_date": "2025-11-10T08:15:00Z",
      "published_date": "2025-11-10T09:00:00Z"
    }
  ]
}
```

**Notes**:
- Returns episodes ordered by `created_date` DESC (newest first)
- Includes episodes from all user's podcasts
- Status mapping provides user-friendly labels, icons, and colors

---

#### Get All Episodes (Filtered)

**GET** `/api/v1/episodes`

Get all episodes for authenticated user with filtering and pagination.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Query Parameters**:
- `page` (integer, optional): Page number (default: 1, min: 1)
- `per_page` (integer, optional): Results per page (default: 20, min: 1, max: 100)
- `podcast_id` (integer, optional): Filter by specific podcast ID
- `status` (string, optional): Filter by episode status (pending, completed, failed, etc.)
- `date_from` (string, optional): Filter from date (YYYY-MM-DD format)
- `date_to` (string, optional): Filter to date (YYYY-MM-DD format)

**Response** (200):
```json
{
  "total": 87,
  "page": 1,
  "per_page": 20,
  "items": [
    {
      "episode_id": 156,
      "podcast_id": 3,
      "podcast_title": "Daily Tech Digest",
      "podcast_cover_url": "/api/v1/podcasts/3/cover",
      "episode_number": 42,
      "title": "Episode 42: AI Breakthroughs",
      "description": "Latest developments in AI",
      "status": "completed",
      "display_status": "Completed",
      "status_icon": "CheckCircle",
      "status_color": "#10B981",
      "audio_file_path": "episodes/episode_156.mp3",
      "audio_duration_seconds": 900,
      "total_cost_usd": 2.50,
      "created_date": "2025-11-10T08:00:00Z",
      "completed_date": "2025-11-10T08:15:00Z",
      "published_date": null
    }
  ]
}
```

**Error Response** (400) - Invalid Filter:
```json
{
  "detail": "Invalid date_from format: 2025-13-45. Use YYYY-MM-DD"
}
```

**Notes**:
- Supports multiple filters combined via AND logic
- Results ordered by `created_date` DESC
- Maximum 100 results per page
- Date filters use ISO 8601 format (YYYY-MM-DD)

---

#### Get Podcast Count

**GET** `/api/v1/podcasts/count`

Get podcast count for authenticated user (for empty state detection).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "count": 5,
  "has_podcasts": true
}
```

**Use Cases**:
- Frontend empty state detection: Display "Create your first podcast" when `has_podcasts: false`
- Dashboard metrics: Show total podcast count
- Quick existence check without fetching full podcast list

---

### Topics

#### Create Manual Topic

**POST** `/api/v1/podcasts/{podcast_id}/topics`

Create a manual topic for a podcast. Manual topics have highest priority in episode generation and override LLM-discovered topics.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request Body**:
```json
{
  "title": "The Future of AI in Healthcare",
  "description": "Exploring recent breakthroughs in AI-powered medical diagnosis and treatment planning"
}
```

**Response** (201):
```json
{
  "topic_id": 123,
  "podcast_id": 1,
  "title": "The Future of AI in Healthcare",
  "description": "Exploring recent breakthroughs in AI-powered medical diagnosis and treatment planning",
  "topic_source": "manual",
  "is_used": false,
  "used_in_episode_id": null,
  "status": "active",
  "relevance_score": 100,
  "source_article_count": 0,
  "created_date": "2025-10-28T10:30:00Z"
}
```

---

#### List Podcast Topics

**GET** `/api/v1/podcasts/{podcast_id}/topics`

List all topics for a podcast with pagination and filtering. Topics are returned in priority order (manual > LLM > search).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Query Parameters**:
- `status` (optional): Filter by status ('active', 'used', 'archived')
- `source` (optional): Filter by source ('manual', 'llm', 'search')
- `page` (optional, default: 1): Page number (>=1)
- `page_size` (optional, default: 20): Items per page (1-100)

**Response** (200):
```json
{
  "topics": [
    {
      "topic_id": 123,
      "podcast_id": 1,
      "title": "AI in Healthcare",
      "description": "Recent breakthroughs in medical AI",
      "topic_source": "manual",
      "is_used": false,
      "used_in_episode_id": null,
      "status": "active",
      "relevance_score": 100,
      "source_article_count": 0,
      "created_date": "2025-10-28T10:30:00Z"
    },
    {
      "topic_id": 122,
      "podcast_id": 1,
      "title": "Climate Change Updates",
      "description": "Latest developments in climate science",
      "topic_source": "llm",
      "is_used": true,
      "used_in_episode_id": 45,
      "status": "used",
      "relevance_score": 85,
      "source_article_count": 5,
      "created_date": "2025-10-27T15:20:00Z"
    }
  ],
  "total": 25,
  "page": 1,
  "page_size": 20
}
```

---

#### Get Topic Details

**GET** `/api/v1/podcasts/{podcast_id}/topics/{topic_id}`

Get detailed information about a specific topic.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "topic_id": 123,
  "podcast_id": 1,
  "title": "AI in Healthcare",
  "description": "Recent breakthroughs in medical AI",
  "topic_source": "manual",
  "is_used": false,
  "used_in_episode_id": null,
  "status": "active",
  "relevance_score": 100,
  "source_article_count": 0,
  "created_date": "2025-10-28T10:30:00Z"
}
```

---

#### Update Topic

**PATCH** `/api/v1/podcasts/{podcast_id}/topics/{topic_id}`

Update topic details or status. Can update title, description, or status (active/archived).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request Body** (all fields optional):
```json
{
  "title": "Updated Topic Title",
  "description": "Updated description",
  "status": "archived"
}
```

**Response** (200):
```json
{
  "topic_id": 123,
  "podcast_id": 1,
  "title": "Updated Topic Title",
  "description": "Updated description",
  "topic_source": "manual",
  "is_used": false,
  "used_in_episode_id": null,
  "status": "archived",
  "relevance_score": 100,
  "source_article_count": 0,
  "created_date": "2025-10-28T10:30:00Z"
}
```

---

#### Delete (Archive) Topic

**DELETE** `/api/v1/podcasts/{podcast_id}/topics/{topic_id}`

Soft-delete a topic by marking it as archived. Topics are not hard-deleted to maintain referential integrity with episodes.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (204): No content

---

### RSS Sources

#### List RSS Sources

**GET** `/podcasts/{podcast_id}/rss-sources`

List RSS sources for a podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "data": [
    {
      "source_id": 1,
      "name": "TechCrunch",
      "url": "https://techcrunch.com/feed/",
      "fetch_frequency": "hourly",
      "is_active": true,
      "last_fetch": "2025-10-25T10:00:00Z",
      "article_count": 1250,
      "created_at": "2025-01-15T10:00:00Z"
    }
  ]
}
```

#### Add RSS Source

**POST** `/podcasts/{podcast_id}/rss-sources`

Add new RSS source to podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "name": "The Verge",
  "url": "https://www.theverge.com/rss/index.xml",
  "fetch_frequency": "hourly"
}
```

**Response** (201):
```json
{
  "source_id": 2,
  "name": "The Verge",
  "url": "https://www.theverge.com/rss/index.xml",
  "fetch_frequency": "hourly",
  "is_active": true,
  "created_at": "2025-10-25T10:30:00Z"
}
```

**Validation Rules**:
- Name: Required, 3-200 chars
- URL: Required, valid RSS feed URL
- Fetch frequency: Required, one of: hourly, daily, weekly

#### Update RSS Source

**PATCH** `/rss-sources/{source_id}`

Update RSS source configuration.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "fetch_frequency": "daily",
  "is_active": false
}
```

**Response** (200):
```json
{
  "source_id": 2,
  "fetch_frequency": "daily",
  "is_active": false,
  "updated_at": "2025-10-25T10:45:00Z"
}
```

#### Delete RSS Source

**DELETE** `/rss-sources/{source_id}`

Remove RSS source from podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (204): No content

---

### Articles

#### List Articles

**GET** `/podcasts/{podcast_id}/articles`

List fetched articles for a podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Query Parameters**:
- `limit` (integer, optional): Results per page (default: 50, max: 200)
- `cursor` (string, optional): Pagination cursor
- `date_from` (string, optional): Filter from date (YYYY-MM-DD)
- `date_to` (string, optional): Filter until date (YYYY-MM-DD)
- `source_id` (integer, optional): Filter by RSS source
- `classified` (boolean, optional): Filter by classification status

**Response** (200):
```json
{
  "data": [
    {
      "article_id": 5001,
      "source_id": 1,
      "title": "AI Breakthrough in Healthcare",
      "url": "https://techcrunch.com/2025/10/25/ai-healthcare/",
      "published_date": "2025-10-25T08:00:00Z",
      "classification": {
        "score": 85,
        "reason": "Highly relevant to AI and technology topics",
        "classified_at": "2025-10-25T08:05:00Z"
      },
      "fetched_at": "2025-10-25T08:00:30Z"
    }
  ],
  "pagination": {
    "next_cursor": "eyJpZCI6IDUwMDJ9",
    "has_more": true
  }
}
```

#### Get Article

**GET** `/articles/{article_id}`

Get full article details including content.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "article_id": 5001,
  "source_id": 1,
  "source_name": "TechCrunch",
  "title": "AI Breakthrough in Healthcare",
  "url": "https://techcrunch.com/2025/10/25/ai-healthcare/",
  "author": "John Smith",
  "published_date": "2025-10-25T08:00:00Z",
  "summary": "A new AI model developed by researchers...",
  "full_content": "Full article text extracted via Trafilatura...",
  "word_count": 1500,
  "classification": {
    "score": 85,
    "reason": "Highly relevant to AI and technology topics",
    "llm_provider": "ollama",
    "llm_model": "llama3.1:8b",
    "classified_at": "2025-10-25T08:05:00Z"
  },
  "fetched_at": "2025-10-25T08:00:30Z"
}
```

#### Classify Articles

**POST** `/podcasts/{podcast_id}/classify`

Trigger classification for unclassified articles (async).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "date_from": "2025-10-25",
  "date_to": "2025-10-25",
  "limit": 100
}
```

**Response** (202):
```json
{
  "job_id": "classify_12345",
  "articles_queued": 50,
  "message": "Classification job queued",
  "status_url": "/api/v1/jobs/classify_12345"
}
```

---

### Casters

#### List Casters

**GET** `/podcasts/{podcast_id}/casters`

List podcast casters.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "data": [
    {
      "caster_id": 1,
      "name": "Alex",
      "voice_id": "voice_alex_001",
      "personality_traits": ["enthusiastic", "knowledgeable"],
      "bio": "Tech enthusiast with 10 years in software development",
      "created_at": "2025-01-15T10:00:00Z"
    },
    {
      "caster_id": 2,
      "name": "Sam",
      "voice_id": "voice_sam_002",
      "personality_traits": ["analytical", "humorous"],
      "bio": "AI researcher and tech commentator",
      "created_at": "2025-01-15T10:00:00Z"
    }
  ]
}
```

#### Add Caster

**POST** `/podcasts/{podcast_id}/casters`

Add new caster to podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "name": "Jordan",
  "voice_id": "voice_jordan_003",
  "personality_traits": ["curious", "engaging"],
  "bio": "Science communicator and tech journalist"
}
```

**Response** (201):
```json
{
  "caster_id": 3,
  "name": "Jordan",
  "voice_id": "voice_jordan_003",
  "personality_traits": ["curious", "engaging"],
  "bio": "Science communicator and tech journalist",
  "created_at": "2025-10-25T11:00:00Z"
}
```

**Validation Rules**:
- Name: Required, 2-100 chars
- Voice ID: Required, must be available in TTS system
- Personality traits: Optional, 0-10 traits, each 3-50 chars
- Bio: Optional, max 500 chars
- Max 4 casters per podcast

#### Update Caster

**PATCH** `/casters/{caster_id}`

Update caster details.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "bio": "Updated bio for Jordan"
}
```

**Response** (200):
```json
{
  "caster_id": 3,
  "bio": "Updated bio for Jordan",
  "updated_at": "2025-10-25T11:15:00Z"
}
```

#### Delete Caster

**DELETE** `/casters/{caster_id}`

Remove caster from podcast.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (204): No content

**Note**: Cannot delete caster if podcast has < 2 casters remaining (400 Bad Request)

---

### LLM Configurations

#### List LLM Configurations

**GET** `/admin/llm-configs`

List available LLM configurations (admin only).

**Headers**:
```
Authorization: Bearer <admin_access_token>
```

**Response** (200):
```json
{
  "data": [
    {
      "config_id": 1,
      "provider": "ollama",
      "model": "llama3.1:8b",
      "usage_context": "topic_generation",
      "temperature": 0.7,
      "max_tokens": 2000,
      "priority": 1,
      "is_active": true,
      "cost_per_1k_input_tokens": 0.0001,
      "cost_per_1k_output_tokens": 0.0001
    }
  ]
}
```

#### Create LLM Configuration

**POST** `/admin/llm-configs`

Add new LLM configuration (admin only).

**Headers**:
```
Authorization: Bearer <admin_access_token>
```

**Request**:
```json
{
  "provider": "openai",
  "model": "gpt-4o-mini",
  "usage_context": "classification",
  "temperature": 0.5,
  "max_tokens": 1000,
  "priority": 2,
  "cost_per_1k_input_tokens": 0.00015,
  "cost_per_1k_output_tokens": 0.0006
}
```

**Response** (201):
```json
{
  "config_id": 2,
  "provider": "openai",
  "model": "gpt-4o-mini",
  "usage_context": "classification",
  "is_active": true,
  "created_at": "2025-10-25T12:00:00Z"
}
```

---

### User Account

#### Get Current User

**GET** `/users/me`

Get current authenticated user details.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "user_id": 123,
  "email": "user@example.com",
  "full_name": "John Doe",
  "role": "user",
  "is_active": true,
  "is_verified": true,
  "subscription": {
    "plan": "pro",
    "status": "active",
    "minutes_quota": 120,
    "minutes_used": 45,
    "renewal_date": "2025-11-25"
  },
  "created_at": "2025-01-15T10:00:00Z"
}
```

#### Update User Profile

**PATCH** `/users/me`

Update current user profile.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "full_name": "John M. Doe"
}
```

**Response** (200):
```json
{
  "user_id": 123,
  "full_name": "John M. Doe",
  "updated_at": "2025-10-25T12:30:00Z"
}
```

#### Change Password

**POST** `/users/me/change-password`

Change current user password.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "current_password": "oldPassword123!",
  "new_password": "newSecurePassword456!"
}
```

**Response** (200):
```json
{
  "message": "Password changed successfully"
}
```

---

### Subscriptions

#### Get Subscription

**GET** `/users/me/subscription`

Get current subscription details.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "subscription_id": 501,
  "plan": "pro",
  "status": "active",
  "minutes_quota": 120,
  "minutes_used": 45,
  "minutes_remaining": 75,
  "stripe_subscription_id": "sub_1234567890",
  "current_period_start": "2025-10-25T00:00:00Z",
  "current_period_end": "2025-11-25T00:00:00Z",
  "cancel_at_period_end": false
}
```

#### Create Subscription

**POST** `/subscriptions`

Create new subscription (redirects to Stripe Checkout).

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request**:
```json
{
  "plan": "pro",
  "payment_method_id": "pm_1234567890"
}
```

**Response** (201):
```json
{
  "subscription_id": 501,
  "plan": "pro",
  "status": "active",
  "stripe_checkout_url": "https://checkout.stripe.com/..."
}
```

#### Cancel Subscription

**POST** `/subscriptions/{subscription_id}/cancel`

Cancel subscription at period end.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200):
```json
{
  "subscription_id": 501,
  "status": "active",
  "cancel_at_period_end": true,
  "cancellation_date": "2025-11-25T00:00:00Z",
  "message": "Subscription will be canceled at the end of the billing period"
}
```

---

### Billing Packages (F084)

A la carte minute packages for users who need additional minutes beyond their subscription allowance.

#### List Packages

**GET** `/billing/packages`

List all active minute packages available for purchase.

**Authentication**: Optional (public pricing, but auth adds user context)

**Response** (200):
```json
{
  "packages": [
    {
      "package_id": 1,
      "name": "starter",
      "display_name": "30 Minutes",
      "description": "Try it out",
      "minutes": 30,
      "price_cents": 1500,
      "price_display": "$15.00",
      "currency": "usd",
      "savings_percent": null,
      "is_popular": false,
      "expires_months": 12,
      "sort_order": 1
    },
    {
      "package_id": 2,
      "name": "standard",
      "display_name": "100 Minutes",
      "description": "Most popular choice",
      "minutes": 100,
      "price_cents": 4000,
      "price_display": "$40.00",
      "currency": "usd",
      "savings_percent": 20,
      "is_popular": true,
      "expires_months": 12,
      "sort_order": 2
    },
    {
      "package_id": 3,
      "name": "bulk",
      "display_name": "250 Minutes",
      "description": "Best value for power users",
      "minutes": 250,
      "price_cents": 8750,
      "price_display": "$87.50",
      "currency": "usd",
      "savings_percent": 30,
      "is_popular": false,
      "expires_months": 12,
      "sort_order": 3
    }
  ]
}
```

#### Create Package Checkout

**POST** `/billing/packages/{package_id}/checkout`

Create Stripe Checkout session for package purchase.

**Headers**:
```
Authorization: Bearer <access_token>
```

**Path Parameters**:
- `package_id` (integer, required): ID of the package to purchase

**Request**:
```json
{
  "success_url": "https://app.podforger.com/dashboard/settings/billing?success=true",
  "cancel_url": "https://app.podforger.com/dashboard/settings/billing?cancelled=true"
}
```

**Response** (200):
```json
{
  "checkout_url": "https://checkout.stripe.com/c/pay/cs_test_xxx...",
  "session_id": "cs_test_xxx..."
}
```

**Error Responses**:
- `400`: Invalid package_id or package not active
- `401`: Unauthorized (missing or invalid token)
- `404`: Package not found

**Notes**:
- After successful payment, Stripe webhook (`checkout.session.completed`) credits minutes to user
- Purchased minutes expire after the package's `expires_months` period
- Payment is one-time (not recurring subscription)

---

### Admin Endpoints

#### List All Users (Admin)

**GET** `/admin/users`

List all users (admin only).

**Headers**:
```
Authorization: Bearer <admin_access_token>
```

**Query Parameters**:
- `limit`, `cursor`: Pagination
- `role` (optional): Filter by role (user, admin)
- `status` (optional): Filter by status (active, inactive)

**Response** (200):
```json
{
  "data": [
    {
      "user_id": 123,
      "email": "user@example.com",
      "full_name": "John Doe",
      "role": "user",
      "is_active": true,
      "is_verified": true,
      "podcast_count": 2,
      "subscription": "pro",
      "created_at": "2025-01-15T10:00:00Z"
    }
  ],
  "pagination": {
    "next_cursor": "eyJpZCI6IDEyNH0",
    "has_more": true
  }
}
```

#### Dashboard Metrics (Admin)

**GET** `/admin/dashboard`

Get admin dashboard metrics.

**Headers**:
```
Authorization: Bearer <admin_access_token>
```

**Response** (200):
```json
{
  "users": {
    "total": 1250,
    "active_7d": 450,
    "new_this_month": 85
  },
  "episodes": {
    "today": 125,
    "last_7_days": 850,
    "failed_7d": 12,
    "failure_rate": 1.41
  },
  "llm": {
    "tokens_7d": 15000000,
    "cost_7d_usd": 15.50
  },
  "queue": {
    "pending_tasks": 15
  },
  "feedbackStats": {
    "new": 5,
    "inReview": 3,
    "total": 42,
    "actionableCount": 8
  }
}
```

**FeedbackStats Fields** (added in F100):
| Field | Type | Description |
|-------|------|-------------|
| `new` | integer | Count of feedback with status "new" |
| `inReview` | integer | Count of feedback with status "in_review" |
| `total` | integer | Total count of all feedback submissions |
| `actionableCount` | integer | Sum of "new" + "inReview" (displayed on dashboard card) |

---

## Data Models

### User

```json
{
  "user_id": 123,
  "email": "user@example.com",
  "full_name": "John Doe",
  "role": "user",
  "is_active": true,
  "is_verified": true,
  "created_at": "2025-01-15T10:00:00Z",
  "updated_at": "2025-10-25T08:00:00Z"
}
```

### Podcast

```json
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily technology news podcast",
  "language": "en",
  "status": "active",
  "topic_keywords": ["technology", "AI", "software"],
  "episode_count": 45,
  "total_duration_minutes": 2250,
  "created_at": "2025-01-15T10:00:00Z",
  "updated_at": "2025-10-25T08:00:00Z"
}
```

### Episode

```json
{
  "episode_id": 101,
  "podcast_id": 1,
  "title": "Tech News - October 25, 2025",
  "description": "Today's top technology stories",
  "status": "completed",
  "date": "2025-10-25",
  "duration_seconds": 1800,
  "audio_url": "https://cdn.podforger.com/audio/ep101.mp3",
  "created_at": "2025-10-25T06:00:00Z",
  "completed_at": "2025-10-25T06:15:00Z"
}
```

**Episode Status Values**:
- `pending` - Queued for generation
- `generating_content` - Fetching articles
- `generating_topics` - LLM topic generation
- `writing_script` - LLM script generation
- `generating_audio` - TTS synthesis
- `processing_audio` - Audio post-processing
- `concatenating_audio` - Final assembly
- `completed` - Ready for distribution
- `failed` - Generation failed

### Article

```json
{
  "article_id": 5001,
  "source_id": 1,
  "title": "AI Breakthrough in Healthcare",
  "url": "https://techcrunch.com/2025/10/25/ai-healthcare/",
  "author": "John Smith",
  "published_date": "2025-10-25T08:00:00Z",
  "summary": "Brief summary...",
  "full_content": "Full article text...",
  "word_count": 1500,
  "classification": {
    "score": 85,
    "reason": "Highly relevant to AI and technology topics"
  },
  "fetched_at": "2025-10-25T08:00:30Z"
}
```

---

## Public Podcast Discovery (DD-17)

### List Public Podcasts

**GET** `/api/v1/public/podcasts`

Retrieve paginated list of public podcasts with optional filtering.

**Authentication**: None required

**Query Parameters**:
- `limit` (integer, optional): Results per page (1-100, default: 20)
- `offset` (integer, optional): Pagination offset (default: 0)
- `search` (string, optional): Search term for title/description
- `language` (string, optional): ISO 639-1 language code filter
- `topic` (string, optional): Topic keyword filter
- `order_by` (string, optional): Sort field (`created_at`, `title`, default: `created_at`)
- `order_direction` (string, optional): Sort direction (`asc`, `desc`, default: `desc`)

**Response** (200):
```json
{
  "podcasts": [
    {
      "podcast_id": 1,
      "title": "Tech News Daily",
      "description": "Daily technology news and analysis",
      "language_code": "en",
      "topic_keywords": ["technology", "AI", "software"],
      "episode_count": 25,
      "created_at": "2025-10-25T10:00:00Z",
      "is_public": true
    }
  ],
  "total": 100
}
```

**Response** (400): Invalid query parameters

**Example**:
```bash
curl "http://localhost:8000/api/v1/public/podcasts?limit=10&language=en&topic=AI"
```

**Security Note**: This endpoint NEVER returns user association data (`owner_username`, `user_id`) per DD-17 security requirements.

---

### Get Public Podcast Detail

**GET** `/api/v1/public/podcasts/{podcast_id}`

Retrieve detailed information about a single public podcast.

**Authentication**: None required

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Response** (200):
```json
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily technology news and analysis",
  "language_code": "en",
  "target_duration_minutes": 15,
  "topic_focus": "technology, AI, software",
  "topic_keywords": ["technology", "AI", "software"],
  "episode_count": 25,
  "created_at": "2025-10-25T10:00:00Z",
  "last_episode_date": "2025-10-30T10:00:00Z",
  "is_public": true
}
```

**Response** (404): Podcast not found or not public

**Security Note**: This endpoint NEVER returns user association data (`owner_username`, `user_id`) per DD-17 security requirements.

---

### Get Landing Page Podcasts (F091)

**GET** `/api/v1/public/podcasts/landing-page`

Retrieve podcasts featured on the landing page with their most recent completed episode. Returns podcasts where `landing_page_eligible = TRUE`, `is_public = TRUE`, and `status = 'active'`.

**Authentication**: None required

**Query Parameters**: None

**Response** (200):
```json
{
  "podcasts": [
    {
      "podcast_id": 123,
      "title": "Tech Daily Digest",
      "description": "Your daily tech news briefing",
      "cover_image_url": "/api/podcasts/123/cover",
      "subscriber_count": 150,
      "total_play_count": 2500,
      "latest_episode": {
        "episode_id": 456,
        "title": "AI Trends in 2025",
        "description": "Exploring the latest AI developments",
        "duration_seconds": 900,
        "audio_url": "/api/episodes/456/audio",
        "published_at": "2025-12-18T08:00:00Z"
      }
    }
  ],
  "total": 5
}
```

**Response Notes**:
- Returns empty `podcasts` array if no eligible podcasts exist
- Maximum 10 podcasts returned
- Ordered by most recently updated
- Only includes podcasts with at least one completed episode

**Example**:
```bash
curl "http://localhost:8000/api/v1/public/podcasts/landing-page"
```

**Security Note**: This endpoint NEVER returns user association data per DD-17 security requirements.

---

## User Podcast Management (DD-17)

### List User's Podcasts

**GET** `/api/v1/podcasts`

Retrieve paginated list of podcasts owned or accessible by authenticated user.

**Authentication**: Required (JWT Bearer token)

**Query Parameters**:
- `limit` (integer, optional): Results per page (1-100, default: 20)
- `offset` (integer, optional): Pagination offset (default: 0)

**Response** (200):
```json
{
  "items": [
    {
      "podcast_id": 1,
      "title": "My Podcast",
      "description": "My personal podcast",
      "language_code": "en",
      "is_public": true,
      "user_role": "owner",
      "episode_count": 25,
      "created_at": "2025-10-25T10:00:00Z"
    }
  ],
  "total": 5
}
```

**Response** (401): Unauthorized (missing/invalid JWT)

---

### Get User Podcast Detail

**GET** `/api/v1/podcasts/{podcast_id}`

Retrieve detailed information about a user's podcast with ownership verification.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Response** (200):
```json
{
  "podcast_id": 1,
  "title": "My Podcast",
  "description": "My personal podcast",
  "language_code": "en",
  "is_public": true,
  "user_role": "owner",
  "episode_count": 25,
  "collaborators": [
    {
      "user_id": 2,
      "username": "editor1",
      "role": "editor"
    }
  ],
  "created_at": "2025-10-25T10:00:00Z"
}
```

**Response** (403): Access denied (not your podcast)
**Response** (404): Podcast not found

---

### Update Podcast Privacy

**PUT** `/api/v1/podcasts/{podcast_id}/privacy`

Update podcast public/private status (owner only).

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Request Body**:
```json
{
  "is_public": true
}
```

**Response** (200):
```json
{
  "podcast_id": 1,
  "is_public": true,
  "updated_at": "2025-10-31T12:00:00Z"
}
```

**Response** (403): Only owner can change privacy
**Response** (404): Podcast not found

---

### Get User Dashboard

**GET** `/api/v1/users/dashboard`

Retrieve summary statistics for user's podcast activity.

**Authentication**: Required (JWT Bearer token)

**Response** (200):
```json
{
  "total_podcasts": 5,
  "total_episodes": 125,
  "public_podcasts": 3,
  "recent_episodes": [
    {
      "episode_id": 150,
      "podcast_id": 1,
      "title": "Episode 150",
      "status": "completed",
      "created_at": "2025-10-30T10:00:00Z"
    }
  ]
}
```

---

## Caster Reference Management (DD-17)

### List Caster References

**GET** `/api/v1/casters/reference`

Retrieve list of available TTS caster references.

**Authentication**: Required (JWT Bearer token)

**Query Parameters**:
- `limit` (integer, optional): Results per page (1-100, default: 50)
- `offset` (integer, optional): Pagination offset (default: 0)
- `language` (string, optional): Filter by language code
- `voice_provider` (string, optional): Filter by provider (`edge-tts`, etc.)
- `gender` (string, optional): Filter by gender (`male`, `female`)
- `accent` (string, optional): Filter by accent
- `active_only` (boolean, optional): Only active casters (default: true)

**Response** (200):
```json
{
  "items": [
    {
      "caster_ref_id": 1,
      "caster_name": "Alex - American Male",
      "voice_id": "alex",
      "voice_provider": "edge-tts",
      "language": "en",
      "gender": "male",
      "accent": "American",
      "description": "Professional American male voice",
      "is_active": true
    }
  ],
  "total": 10
}
```

---

### Get Caster Reference Detail

**GET** `/api/v1/casters/reference/{caster_ref_id}`

Retrieve detailed information about a caster reference.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `caster_ref_id` (integer, required): Caster reference ID

**Response** (200):
```json
{
  "caster_ref_id": 1,
  "caster_name": "Alex - American Male",
  "voice_id": "alex",
  "voice_provider": "edge-tts",
  "language": "en",
  "gender": "male",
  "accent": "American",
  "description": "Professional American male voice",
  "sample_audio_url": "/api/v1/casters/reference/1/sample",
  "is_active": true
}
```

**Response** (404): Caster reference not found

---

## User Profile Management (DD-17)

### Get User Profile

**GET** `/api/v1/users/profile`

Retrieve authenticated user's profile (self-only access).

**Authentication**: Required (JWT Bearer token)

**Response** (200):
```json
{
  "user_id": 1,
  "email": "user@example.com",
  "full_name": "John Doe",
  "role": "user",
  "is_active": true,
  "created_date": "2025-01-15T10:00:00Z"
}
```

**Security Note**: Users can ONLY access their own profile (enforced via JWT).

---

### Update User Profile

**PUT** `/api/v1/users/profile`

Update authenticated user's profile fields.

**Authentication**: Required (JWT Bearer token)

**Request Body**:
```json
{
  "full_name": "John Updated Doe",
  "email": "newemail@example.com"
}
```

**Response** (200):
```json
{
  "user_id": 1,
  "email": "newemail@example.com",
  "full_name": "John Updated Doe",
  "updated_at": "2025-10-31T12:00:00Z"
}
```

---

### Get User Activity Stats

**GET** `/api/v1/users/profile/activity`

Retrieve user's podcast activity statistics.

**Authentication**: Required (JWT Bearer token)

**Response** (200):
```json
{
  "podcasts_created": 5,
  "podcasts_collaborating": 2,
  "total_episodes": 125,
  "total_listening_time_minutes": 1875,
  "last_active_date": "2025-10-30T10:00:00Z"
}
```

---

## User Avatar Management

### Upload Avatar

**POST** `/api/v1/users/me/avatar`

Upload user avatar image. Accepts image files (JPEG, PNG, WebP, GIF) up to 5MB and automatically resizes to 512x512 pixels.

**Authentication**: Required (JWT Bearer token)

**Request**: Multipart form data with file upload

**Request Body**:
- `file` (required): Image file (JPEG, PNG, WebP, GIF)
- Max size: 5MB
- Automatically resized to 512x512 pixels
- Converted to JPEG format for consistency

**Response** (200):
```json
{
  "success": true,
  "message": "Avatar uploaded successfully",
  "has_avatar": true,
  "avatar_updated_date": "2025-11-11T10:30:00Z"
}
```

**Error Responses**:
- `400 Bad Request` - Invalid file type or size
  ```json
  {
    "detail": "File must be an image"
  }
  ```
  ```json
  {
    "detail": "Image must be less than 5MB"
  }
  ```
  ```json
  {
    "detail": "Failed to process image: {error_details}"
  }
  ```
- `401 Unauthorized` - Invalid or missing JWT token

**Validation Rules**:
- File type: Must be an image (image/*)
- File size: Maximum 5MB
- Output format: JPEG, 512x512 pixels, 90% quality

**Processing**:
1. Validates file type and size
2. Opens image with PIL (Pillow)
3. Converts RGBA/LA/P modes to RGB (white background)
4. Resizes to 512x512 using LANCZOS resampling
5. Saves as JPEG with 90% quality and optimization
6. Stores binary data in database `avatar_data` field
7. Updates `avatar_mime_type` and `avatar_updated_date`

---

### Get Avatar

**GET** `/api/v1/users/me/avatar`

Retrieve user's avatar image.

**Authentication**: Required (JWT Bearer token)

**Response** (200): Binary image data (image/jpeg)

**Response Headers**:
```
Content-Type: image/jpeg
Cache-Control: public, max-age=3600
Last-Modified: Mon, 11 Nov 2025 10:30:00 GMT
```

**Error Responses**:
- `404 Not Found` - User has no avatar
  ```json
  {
    "detail": "User has no avatar"
  }
  ```
- `401 Unauthorized` - Invalid or missing JWT token

**Usage Example**:
```html
<img src="http://localhost:8000/api/v1/users/me/avatar?t=1731321000" alt="User avatar">
```

**Note**: Add cache-busting query parameter (`?t=timestamp`) to force reload after upload.

---

### Get Avatar Info

**GET** `/api/v1/users/me/avatar/info`

Get avatar metadata without downloading the image. Useful for checking if user has an avatar and when it was last updated.

**Authentication**: Required (JWT Bearer token)

**Response** (200):
```json
{
  "has_avatar": true,
  "avatar_url": "/api/v1/users/me/avatar",
  "avatar_updated_date": "2025-11-11T10:30:00Z"
}
```

**Response** (200) - No avatar:
```json
{
  "has_avatar": false,
  "avatar_url": null,
  "avatar_updated_date": null
}
```

**Response Fields**:
| Field | Type | Description |
|-------|------|-------------|
| `has_avatar` | boolean | Whether user has uploaded an avatar |
| `avatar_url` | string\|null | Relative URL to avatar image (null if no avatar) |
| `avatar_updated_date` | string\|null | ISO 8601 timestamp of last avatar update |

**Error Responses**:
- `401 Unauthorized` - Invalid or missing JWT token

**Use Cases**:
- Check if avatar exists before displaying default icon
- Get last updated timestamp for cache control
- Construct full avatar URL for frontend display

---

### Delete Avatar

**DELETE** `/api/v1/users/me/avatar`

Delete user's avatar image.

**Authentication**: Required (JWT Bearer token)

**Response** (200):
```json
{
  "success": true,
  "message": "Avatar deleted successfully"
}
```

**Error Responses**:
- `404 Not Found` - User has no avatar to delete
  ```json
  {
    "detail": "User has no avatar to delete"
  }
  ```
- `401 Unauthorized` - Invalid or missing JWT token

**Behavior**:
- Removes `avatar_data` from database
- Clears `avatar_mime_type` field
- Clears `avatar_updated_date` field
- Sets `has_avatar` property to `false`

**Use Cases**:
- User wants to remove their avatar and use default icon
- Admin removing inappropriate avatar images
- User resetting profile before account deletion

---

### TTS Job Management (DD-16)

The TTS Job Management endpoints provide asynchronous audio generation capabilities for the TTS service. These endpoints implement the job queue pattern where:
1. Worker submits a TTS job → receives `job_id` immediately (202 Accepted)
2. Worker polls for completion using `job_id`
3. TTS service processes jobs in background
4. Audio files are written to shared storage (MinIO or `/output` directory)

**Architecture Pattern**: Async job-based (DD-16) replacing synchronous HTTP pattern

#### Submit TTS Job

**POST** `/api/v1/tts/jobs`

Submit a TTS audio generation job (async, non-blocking).

**Authentication**: Internal service-to-service (no user auth required)

**Request**:
```json
{
  "segment_id": 123,
  "script_text": "Speaker 0: Welcome to today's tech news.\nSpeaker 1: Thanks for joining us!",
  "voice_files": ["voice_alex.wav", "voice_sam.wav"],
  "num_speakers": 2,
  "language_code": "en"
}
```

**Request Fields**:
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `segment_id` | integer | Yes | Episode segment ID from `episode_segments` table |
| `script_text` | string | Yes | Script text to synthesize (min length: 1) |
| `voice_files` | array[string] | Yes | Voice file names (1-4 files) |
| `num_speakers` | integer | Yes | Number of speakers (1-4) |
| `language_code` | string | No | ISO 639-1 language code (default: "en") |

**Response** (202 Accepted):
```json
{
  "job_id": 456,
  "status": "pending",
  "message": "Job created successfully"
}
```

**Job Lifecycle**:
1. `pending` → Job created, queued for processing
2. `processing` → TTS service generating audio
3. `completed` → Audio generated, `audio_file_path` available
4. `failed` → Generation failed, `error_message` available

**Estimated Processing Time**: 30-90 seconds per segment

**Error Responses**:
- `400 Bad Request` - Invalid request data (validation error)
- `500 Internal Server Error` - Job creation failed
- `503 Service Unavailable` - Database not initialized

---

#### Get TTS Job Status

**GET** `/api/v1/tts/jobs/{job_id}`

Poll TTS job status and retrieve audio file path when completed.

**Authentication**: Internal service-to-service

**Path Parameters**:
- `job_id` (integer) - Unique job ID returned from job creation

**Response** (200 OK):
```json
{
  "job_id": 456,
  "segment_id": 123,
  "status": "completed",
  "audio_file_path": "/output/episodes/123/segment_456.wav",
  "audio_duration_seconds": 45.3,
  "audio_file_size_bytes": 2500000,
  "error_message": null,
  "retry_count": 0,
  "max_retries": 3,
  "submitted_at": "2025-10-30T14:30:00Z",
  "started_at": "2025-10-30T14:30:05Z",
  "completed_at": "2025-10-30T14:31:20Z",
  "processing_time_seconds": 75.5
}
```

**Response Fields**:
| Field | Type | Description |
|-------|------|-------------|
| `job_id` | integer | Unique job identifier |
| `segment_id` | integer | Episode segment ID |
| `status` | string | Job status (`pending`, `processing`, `completed`, `failed`) |
| `audio_file_path` | string\|null | Path to generated audio (only when `status='completed'`) |
| `audio_duration_seconds` | float\|null | Audio duration in seconds |
| `audio_file_size_bytes` | integer\|null | Audio file size in bytes |
| `error_message` | string\|null | Error description if `status='failed'` |
| `retry_count` | integer | Number of retry attempts made |
| `max_retries` | integer | Maximum retry attempts allowed |
| `submitted_at` | string | Job submission timestamp (ISO 8601) |
| `started_at` | string\|null | Processing start timestamp |
| `completed_at` | string\|null | Completion timestamp |
| `processing_time_seconds` | float\|null | Total processing time |

**Status Values**:
- `pending` - Job queued, not yet processed
- `processing` - TTS service generating audio
- `completed` - Audio generation successful, `audio_file_path` available
- `failed` - Generation failed, `error_message` available

**Polling Recommendations**:
- Poll every 5 seconds while status is `pending` or `processing`
- Stop polling when status is `completed` or `failed`
- Implement exponential backoff if desired

**Audio File Path Format**:
- **Filesystem storage**: `/output/episodes/{episode_id}/segment_{segment_id}.wav`
- **S3 storage**: `s3://bucket-name/episodes/{episode_id}/segment_{segment_id}.wav`

**Error Responses**:
- `404 Not Found` - TTS job not found
- `500 Internal Server Error` - Failed to retrieve job status

---

#### Retry Failed TTS Job

**POST** `/api/v1/tts/jobs/{job_id}/retry`

Retry a failed TTS job by resetting its status to `pending`.

**Authentication**: Internal service-to-service

**Path Parameters**:
- `job_id` (integer) - Job ID to retry

**Requirements**:
- Job must exist
- Job status must be `failed`
- Job `retry_count` must be < `max_retries`

**Response** (200 OK):
```json
{
  "job_id": 456,
  "status": "pending",
  "message": "Job reset for retry"
}
```

**Behavior**:
- Resets `status` to `pending`
- Clears `error_message` and `error_details`
- Preserves `retry_count` for monitoring
- Clears `audio_file_path` and metadata
- Job will be picked up by TTS worker again

**Use Cases**:
- Transient errors (GPU out of memory, network issues)
- Manual intervention after fixing underlying issues
- Automatic retry by worker when `retry_count < max_retries`

**Error Responses**:
- `400 Bad Request` - Cannot retry job (wrong status or max retries exceeded)
  ```json
  {
    "detail": "Cannot retry job with status 'completed'. Only 'failed' jobs can be retried."
  }
  ```
  ```json
  {
    "detail": "Job has exceeded max retries (3)"
  }
  ```
- `404 Not Found` - TTS job not found
- `500 Internal Server Error` - Failed to reset job for retry

---

### TTS Job Management Integration

**Worker Integration Pattern**:

```python
# 1. Submit TTS job
response = await http_client.post(
    f"{TTS_SERVICE_URL}/api/v1/tts/jobs",
    json={
        "segment_id": segment.segment_id,
        "script_text": segment.script_text,
        "voice_files": ["voice1.wav", "voice2.wav"],
        "num_speakers": 2,
    }
)
job_id = response.json()["job_id"]

# 2. Poll for completion
while True:
    response = await http_client.get(
        f"{TTS_SERVICE_URL}/api/v1/tts/jobs/{job_id}"
    )
    job = response.json()

    if job["status"] == "completed":
        audio_path = job["audio_file_path"]
        # Retrieve audio file from shared storage
        break
    elif job["status"] == "failed":
        if job["retry_count"] < job["max_retries"]:
            # Automatic retry
            await http_client.post(
                f"{TTS_SERVICE_URL}/api/v1/tts/jobs/{job_id}/retry"
            )
        else:
            # Max retries exceeded, handle failure
            raise Exception(job["error_message"])

    # Wait before next poll
    await asyncio.sleep(5)
```

**Benefits of Async Pattern**:
- ✅ **Non-blocking**: Worker receives `job_id` immediately (<1s response)
- ✅ **Resource efficiency**: Worker can process other segments while waiting
- ✅ **Error recovery**: Network interruptions don't cause work loss
- ✅ **Progress tracking**: Worker can monitor job status in real-time
- ✅ **Scalability**: Foundation for TTS job queuing and prioritization

**Migration from Legacy Endpoints**:
- **Deprecated**: `POST /generate` (synchronous, blocking connection)
- **Deprecated**: `POST /generate_multi_speaker` (synchronous, blocking connection)
- **Recommended**: Use async job pattern (`POST /api/v1/tts/jobs`)

---

## Error Handling

### Error Response Format

All errors follow consistent structure:

```json
{
  "detail": "Error message describing what went wrong",
  "error_code": "VALIDATION_ERROR",
  "timestamp": "2025-10-25T10:00:00Z",
  "request_id": "req_abc123",
  "fields": {
    "email": ["Email already exists"],
    "password": ["Password must be at least 8 characters"]
  }
}
```

### Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| VALIDATION_ERROR | 422 | Request validation failed |
| AUTHENTICATION_REQUIRED | 401 | Missing or invalid token |
| PERMISSION_DENIED | 403 | Insufficient permissions |
| RESOURCE_NOT_FOUND | 404 | Resource doesn't exist |
| RESOURCE_CONFLICT | 409 | Resource already exists |
| RATE_LIMIT_EXCEEDED | 429 | Too many requests |
| INTERNAL_ERROR | 500 | Server error |
| SERVICE_UNAVAILABLE | 503 | Temporary unavailability |

### Validation Error Example

**Request**:
```json
POST /podcasts
{
  "title": "AB",
  "language": "invalid"
}
```

**Response** (422):
```json
{
  "detail": "Validation error",
  "error_code": "VALIDATION_ERROR",
  "timestamp": "2025-10-25T10:00:00Z",
  "request_id": "req_abc123",
  "fields": {
    "title": ["Title must be at least 3 characters long"],
    "language": ["Invalid language code, must be ISO 639-1 format"],
    "description": ["This field is required"]
  }
}
```

---

## Rate Limiting

### Rate Limit Rules

| User Type | Limit | Window |
|-----------|-------|--------|
| Unauthenticated | 20 requests | 1 minute |
| Authenticated Free | 60 requests | 1 minute |
| Authenticated Pro | 120 requests | 1 minute |
| Admin | 300 requests | 1 minute |

### Rate Limit Headers

Every response includes rate limit information:

```
X-RateLimit-Limit: 120
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 2025-10-25T10:01:00Z
```

### Rate Limit Exceeded Response

**Response** (429):
```json
{
  "detail": "Rate limit exceeded. Please try again later.",
  "error_code": "RATE_LIMIT_EXCEEDED",
  "retry_after": 45,
  "limit": 120,
  "reset_at": "2025-10-25T10:01:00Z"
}
```

---

## Pagination

### Cursor-Based Pagination

All list endpoints use cursor-based pagination for consistency and performance.

**Request**:
```bash
GET /podcasts?limit=20&cursor=eyJpZCI6IDIxfQ
```

**Response**:
```json
{
  "data": [ /* results */ ],
  "pagination": {
    "next_cursor": "eyJpZCI6IDQxfQ",
    "prev_cursor": "eyJpZCI6IDExfQ",
    "has_more": true,
    "total_count": 150
  }
}
```

**Cursor Format**: Base64-encoded JSON with pagination state

---

## Webhooks

### Webhook Events

Webhooks notify your application of events (e.g., episode completed, payment succeeded).

**Supported Events**:
- `episode.completed` - Episode generation finished
- `episode.failed` - Episode generation failed
- `subscription.created` - New subscription started
- `subscription.canceled` - Subscription canceled
- `payment.succeeded` - Payment processed
- `payment.failed` - Payment failed

### Webhook Payload

```json
{
  "event_id": "evt_abc123",
  "event_type": "episode.completed",
  "timestamp": "2025-10-25T10:00:00Z",
  "data": {
    "episode_id": 101,
    "podcast_id": 1,
    "status": "completed",
    "audio_url": "https://cdn.podforger.com/audio/ep101.mp3"
  },
  "signature": "sha256=..."
}
```

### Webhook Verification

Verify webhook signature to ensure authenticity:

```python
import hmac
import hashlib

def verify_webhook(payload: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)
```

---

## API Versioning

### Versioning Strategy

- **URL Versioning**: `/api/v1/`, `/api/v2/`
- **Current Version**: v1
- **Deprecation Policy**: 12 months notice before version removal

### Version Headers

```
Accept: application/vnd.podforger.v1+json
```

### Breaking Changes

Breaking changes require new version:
- Removing fields from responses
- Changing field types
- Changing endpoint URLs
- Changing authentication requirements

Non-breaking changes (no version bump):
- Adding new fields to responses
- Adding new endpoints
- Adding optional request parameters

---

## Summary

This API design provides:

✅ **RESTful Design**: Standard HTTP methods and status codes
✅ **JWT Authentication**: Secure token-based auth
✅ **Comprehensive Endpoints**: Full CRUD for all resources
✅ **Async Operations**: 202 Accepted for long-running tasks
✅ **Error Handling**: Consistent error responses
✅ **Rate Limiting**: Protection against abuse
✅ **Pagination**: Cursor-based for performance
✅ **Webhooks**: Real-time event notifications
✅ **Versioning**: Future-proof API evolution

### Next Steps

1. ✅ **Phase 0 Complete**: All foundation documentation created
2. ⏸️ **Phase 1**: Begin backend implementation following TDD workflow
3. ⏸️ **API Implementation**: Implement endpoints per this specification
4. ⏸️ **API Testing**: Comprehensive test coverage (80%+)
5. ⏸️ **OpenAPI Spec**: Generate OpenAPI 3.1 spec from FastAPI routes
