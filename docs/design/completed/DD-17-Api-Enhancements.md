# DD-17: API Enhancements for Frontend Integration

**Design Document ID**: DD-17
**Status**: Ready for Implementation
**Author**: AI Agent
**Created**: 2025-10-31
**Last Updated**: 2025-10-31
**Target Phase**: Phase 0 (Foundation) - Prerequisites for Frontend Development

---

## Executive Summary

This design document specifies API enhancements required before frontend development can begin. The implementation adds **15 new API endpoints** across **4 categories** (Public Sample APIs, User-Specific APIs, Caster Management, and User Management) with strict access control and comprehensive test coverage (80%+).

**Key Deliverables**:
- 3 public sample podcast APIs (no authentication required)
- 5 user podcast management APIs (authenticated, user-scoped)
- 3 caster management APIs with new `casters_reference` table
- 4 user profile management APIs (CRUD operations)
- New database table: `casters_reference` for TTS configuration management
- 80%+ test coverage for all new code (unit + integration tests)
- Complete TDD workflow with security and observability

---

## Table of Contents

1. [Problem Statement](#problem-statement)
2. [Goals & Non-Goals](#goals--non-goals)
3. [Architecture Overview](#architecture-overview)
4. [Database Schema Changes](#database-schema-changes)
5. [API Specifications](#api-specifications)
6. [Security Model](#security-model)
7. [Implementation Phases](#implementation-phases)
8. [Testing Strategy](#testing-strategy)
9. [Dependencies](#dependencies)
10. [Success Criteria](#success-criteria)

---

## Problem Statement

### Current State

The PodForger API has foundational endpoints for podcasts, episodes, and topics, but lacks:
1. **Public Sample APIs**: No way for unregistered users to preview sample podcasts
2. **User-Scoped Podcast APIs**: Missing search, filtering, and podcast management for registered users
3. **Caster Configuration**: No API for users to customize TTS parameters (voice settings)
4. **User Profile Management**: Incomplete user CRUD operations
5. **Frontend Readiness**: Missing endpoints required for a functional frontend

### Impact

- **Frontend Blockers**: Cannot build public podcast preview or user dashboard
- **User Experience**: New users cannot explore sample content before registering
- **Customization**: Users cannot configure podcast voices and personalities
- **User Management**: Incomplete user lifecycle management

### Requirements

**From User Story**:
```
As a frontend developer, I need comprehensive API endpoints to:
1. Show sample podcasts to unregistered users
2. Allow registered users to manage their podcasts
3. Enable caster customization with TTS parameters
4. Provide complete user profile management
```

---

## Goals & Non-Goals

### Goals

1. **Public Sample Podcast APIs** (3 endpoints)
   - List public sample podcasts
   - Get public podcast details (casters, episodes, description)
   - Get public episode details (RSS articles, topics, audio URLs)

2. **User Podcast Management APIs** (5 endpoints)
   - Get user's podcasts (filtered, ordered by creation date)
   - Search user's podcasts by keywords
   - Create new podcast with schedule configuration
   - List future scheduled podcasts with manual topics
   - Manage manual topics (add/delete)

3. **Caster Management APIs** (3 endpoints + database)
   - New table: `casters_reference` (global caster library)
   - List eligible casters for podcast assignment
   - Assign caster to podcast with TTS parameters
   - Update `casters` table schema with `podcast_id` FK

4. **User Profile Management APIs** (4 endpoints)
   - Get user details
   - Create user (registration)
   - Update user profile
   - Delete user account (soft delete)

5. **Quality Standards**:
   - 80%+ test coverage (unit + integration)
   - TDD workflow (tests first, implementation second)
   - Security: JWT authentication, user-scoped data access
   - Observability: Structured logging + Prometheus metrics

### Non-Goals

- ❌ Subscription/payment management (future phase)
- ❌ Podcast publishing/distribution (future phase)
- ❌ Admin dashboard APIs (separate DD)
- ❌ Real-time notifications/webhooks (future phase)
- ❌ Advanced analytics APIs (future phase)

---

## Architecture Overview

### Component Structure

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (Future)                        │
│     Public Pages │ User Dashboard │ Podcast Management        │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI API Layer                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Public APIs  │  │  User APIs   │  │ Caster APIs  │      │
│  │ (No Auth)    │  │ (JWT + Owner)│  │ (JWT + Owner)│      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                   Service Layer                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Podcast      │  │ Caster       │  │ User         │      │
│  │ Service      │  │ Service      │  │ Service      │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              PostgreSQL Database                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ podcasts     │  │ casters      │  │ users        │      │
│  │ episodes     │  │ casters_ref  │  │ topics       │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

### Access Control Model

| API Category | Authentication | Authorization | Data Scope |
|-------------|---------------|---------------|------------|
| **Public Sample APIs** | None | None | Only podcasts with `is_public=true` |
| **User Podcast APIs** | JWT Required | Owner Only | `user_id` must match authenticated user |
| **Caster APIs** | JWT Required | Owner Only | Casters associated with user's podcasts |
| **User Profile APIs** | JWT Required | Self Only | User can only manage their own profile |

---

## Database Schema Changes

### New Table: `casters_reference`

**Purpose**: Global library of available casters (voices) that users can assign to their podcasts with custom TTS parameters.

```sql
CREATE TABLE casters_reference (
    caster_ref_id SERIAL PRIMARY KEY,
    caster_name VARCHAR(200) NOT NULL,
    caster_bio TEXT NOT NULL,
    role VARCHAR(50) NOT NULL CHECK (role IN ('host', 'guest')),
    personality_traits TEXT[],
    expertise_areas TEXT[],
    voice_provider VARCHAR(50) NOT NULL,
    voice_id VARCHAR(200) NOT NULL,
    default_voice_speed INTEGER NOT NULL DEFAULT 100,
    default_voice_pitch INTEGER NOT NULL DEFAULT 100,
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',
    preview_audio_url TEXT,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Indexes
    CONSTRAINT pk_casters_reference PRIMARY KEY (caster_ref_id)
);

CREATE INDEX idx_casters_reference_role ON casters_reference(role);
CREATE INDEX idx_casters_reference_active ON casters_reference(is_active);
CREATE INDEX idx_casters_reference_language ON casters_reference(language_code);
```

**Sample Data**:
```sql
INSERT INTO casters_reference (
    caster_name, caster_bio, role, personality_traits, expertise_areas,
    voice_provider, voice_id, preview_audio_url
) VALUES
(
    'Alex (Host)',
    'Tech enthusiast with 10 years in software development. Passionate about AI and emerging technologies.',
    'host',
    ARRAY['enthusiastic', 'knowledgeable', 'friendly'],
    ARRAY['technology', 'AI', 'software development'],
    'vibevoice',
    'voice_alex_001',
    'https://cdn.podforger.com/voices/alex_preview.mp3'
),
(
    'Sam (Analyst)',
    'AI researcher and tech commentator with expertise in machine learning and data science.',
    'guest',
    ARRAY['analytical', 'humorous', 'insightful'],
    ARRAY['AI', 'machine learning', 'data science'],
    'vibevoice',
    'voice_sam_002',
    'https://cdn.podforger.com/voices/sam_preview.mp3'
);
```

### Updated Table: `casters`

**Changes**: Add `podcast_id` foreign key to associate casters with specific podcasts.

```sql
-- Add podcast_id column (was missing based on db_datamodel.md)
ALTER TABLE casters
ADD COLUMN podcast_id INTEGER REFERENCES podcasts(podcast_id) ON DELETE CASCADE;

-- Add index for podcast lookup
CREATE INDEX idx_casters_podcast ON casters(podcast_id);

-- Add constraint: casters must be associated with a podcast
ALTER TABLE casters
ADD CONSTRAINT ck_casters_podcast_id CHECK (podcast_id IS NOT NULL);
```

**Note**: According to `db_datamodel.md`, the `casters` table **does not have** `podcast_id` FK. The design states: *"⚠️ **No podcast_id FK**: Casters are NOT tied to specific podcasts (global caster pool)"*. However, for user customization (per-podcast TTS settings), we need podcast-specific caster instances.

**Solution**: Keep `casters_reference` as global library, `casters` table instances are podcast-specific with custom TTS parameters.

### New Column: `podcasts.is_public`

**Purpose**: Flag podcasts as public samples (visible to unregistered users).

```sql
ALTER TABLE podcasts
ADD COLUMN is_public BOOLEAN NOT NULL DEFAULT false;

CREATE INDEX idx_podcasts_public ON podcasts(is_public) WHERE is_public = true;
```

**Migration Notes**:
- Default: `is_public = false` (all existing podcasts remain private)
- Admin can manually set sample podcasts to `is_public = true`
- Public podcasts are read-only for unregistered users

---

## API Specifications

### Category 1: Public Sample Podcast APIs

#### 1.1 List Sample Podcasts

**Endpoint**: `GET /api/v1/public/podcasts`
**Authentication**: None (Public)
**Description**: Returns list of public sample podcasts for unregistered users to preview.

**Query Parameters**:
- `limit` (integer, optional, default: 20, max: 100): Results per page
- `offset` (integer, optional, default: 0): Pagination offset

**Response** (200 OK):
```json
{
  "data": [
    {
      "podcast_id": 1,
      "title": "Tech News Daily",
      "description": "Daily technology news podcast",
      "language_code": "en",
      "target_duration_minutes": 30,
      "episode_count": 145,
      "casters": [
        {
          "caster_id": 1,
          "caster_name": "Alex",
          "role": "host"
        },
        {
          "caster_id": 2,
          "caster_name": "Sam",
          "role": "guest"
        }
      ],
      "created_date": "2025-01-15T10:00:00Z"
    }
  ],
  "total": 3,
  "limit": 20,
  "offset": 0
}
```

**Business Rules**:
- Only podcasts with `is_public = true` are returned
- Never return podcasts with specific `user_id` (sample podcasts should not have owners)
- Caster information includes only `caster_id`, `caster_name`, `role` (no TTS parameters)

**Error Responses**:
- `500 Internal Server Error`: Database error

---

#### 1.2 Get Sample Podcast Details

**Endpoint**: `GET /api/v1/public/podcasts/{podcast_id}`
**Authentication**: None (Public)
**Description**: Returns detailed information about a public sample podcast.

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Response** (200 OK):
```json
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily technology news podcast covering AI, software development, and emerging technologies",
  "language_code": "en",
  "target_duration_minutes": 30,
  "topic_focus": "Technology, AI, Software Development",
  "episode_count": 145,
  "total_duration_minutes": 4350,
  "casters": [
    {
      "caster_id": 1,
      "caster_name": "Alex",
      "caster_bio": "Tech enthusiast with 10 years in software development",
      "role": "host",
      "personality_traits": ["enthusiastic", "knowledgeable"],
      "expertise_areas": ["technology", "AI", "software development"]
    },
    {
      "caster_id": 2,
      "caster_name": "Sam",
      "caster_bio": "AI researcher and tech commentator",
      "role": "guest",
      "personality_traits": ["analytical", "humorous"],
      "expertise_areas": ["AI", "machine learning", "data science"]
    }
  ],
  "recent_episodes": [
    {
      "episode_id": 501,
      "title": "Tech News - October 31, 2025",
      "description": "Today's top technology stories",
      "status": "completed",
      "audio_duration_seconds": 1800,
      "published_date": "2025-10-31T06:00:00Z"
    }
  ],
  "created_date": "2025-01-15T10:00:00Z"
}
```

**Business Rules**:
- Podcast must have `is_public = true`
- Return only basic caster information (no voice_id, voice_speed, voice_pitch)
- Include up to 5 most recent completed episodes
- Do not return episode_id for episodes with `status != 'completed'`

**Error Responses**:
- `404 Not Found`: Podcast not found or not public
  ```json
  {
    "detail": "Public podcast not found",
    "error_code": "RESOURCE_NOT_FOUND"
  }
  ```

---

#### 1.3 Get Sample Episode Details

**Endpoint**: `GET /api/v1/public/podcasts/{podcast_id}/episodes/{episode_id}`
**Authentication**: None (Public)
**Description**: Returns detailed information about a public sample episode including RSS articles, topics, and audio URLs.

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID
- `episode_id` (integer, required): Episode ID

**Response** (200 OK):
```json
{
  "episode_id": 501,
  "podcast_id": 1,
  "episode_number": 145,
  "title": "Tech News - October 31, 2025",
  "description": "Today's top technology stories: AI breakthroughs, quantum computing milestones",
  "status": "completed",
  "audio_duration_seconds": 1800,
  "audio_file_path": "https://cdn.podforger.com/episodes/501/audio.mp3",
  "stream_url": "https://cdn.podforger.com/episodes/501/stream.m3u8",
  "download_url": "https://cdn.podforger.com/episodes/501/audio.mp3",
  "published_date": "2025-10-31T06:00:00Z",
  "topics": [
    {
      "topic_id": 1001,
      "topic_title": "AI Breakthrough in Healthcare",
      "topic_description": "New AI model predicts diseases with 95% accuracy",
      "relevance_score": 90,
      "source_articles": [
        {
          "article_id": 5001,
          "title": "AI Healthcare Revolution",
          "url": "https://techcrunch.com/2025/10/31/ai-healthcare/",
          "source_name": "TechCrunch",
          "published_date": "2025-10-31T08:00:00Z"
        }
      ]
    },
    {
      "topic_id": 1002,
      "topic_title": "Quantum Computing Milestone",
      "topic_description": "Google achieves quantum supremacy in new benchmark",
      "relevance_score": 85,
      "source_articles": [
        {
          "article_id": 5002,
          "title": "Quantum Leap Forward",
          "url": "https://theverge.com/2025/10/31/quantum/",
          "source_name": "The Verge",
          "published_date": "2025-10-31T09:00:00Z"
        }
      ]
    }
  ],
  "segments": [
    {
      "segment_id": 10001,
      "segment_type": "intro",
      "segment_order": 1,
      "audio_duration_seconds": 30
    },
    {
      "segment_id": 10002,
      "segment_type": "topic",
      "segment_order": 2,
      "audio_duration_seconds": 450
    }
  ],
  "created_date": "2025-10-31T05:00:00Z",
  "completed_date": "2025-10-31T05:15:00Z"
}
```

**Business Rules**:
- Podcast must have `is_public = true`
- Episode must have `status = 'completed'`
- Return RSS article details with URL, title, source, and published_date
- Return topics with descriptions and references to source articles
- Provide both `stream_url` (HLS for browser streaming) and `download_url` (MP3 download)

**Error Responses**:
- `404 Not Found`: Episode not found, not public, or not completed
  ```json
  {
    "detail": "Public episode not found or not available",
    "error_code": "RESOURCE_NOT_FOUND"
  }
  ```

---

### Category 2: User Podcast Management APIs

#### 2.1 Get User's Podcasts

**Endpoint**: `GET /api/v1/users/me/podcasts`
**Authentication**: JWT Required
**Authorization**: User can only access their own podcasts
**Description**: Returns list of podcasts created by the authenticated user, ordered by creation date descending.

**Query Parameters**:
- `limit` (integer, optional, default: 20, max: 100): Results per page
- `offset` (integer, optional, default: 0): Pagination offset
- `status` (string, optional): Filter by status (`active`, `inactive`)

**Response** (200 OK):
```json
{
  "data": [
    {
      "podcast_id": 101,
      "title": "My Tech Podcast",
      "description": "Personal tech news podcast",
      "language_code": "en",
      "target_duration_minutes": 20,
      "status": "active",
      "episode_count": 5,
      "total_duration_minutes": 100,
      "casters": [
        {
          "caster_id": 201,
          "caster_name": "Alex",
          "role": "host",
          "voice_speed": 110,
          "voice_pitch": 105
        }
      ],
      "rss_sources": [
        {
          "rss_id": 301,
          "rss_name": "TechCrunch",
          "feed_url": "https://techcrunch.com/feed/"
        }
      ],
      "recent_episodes": [
        {
          "episode_id": 401,
          "title": "Episode 5",
          "status": "completed",
          "audio_duration_seconds": 1200,
          "published_date": "2025-10-30T10:00:00Z",
          "download_url": "https://cdn.podforger.com/episodes/401/audio.mp3",
          "stream_url": "https://cdn.podforger.com/episodes/401/stream.m3u8"
        }
      ],
      "created_date": "2025-10-01T10:00:00Z"
    }
  ],
  "total": 3,
  "limit": 20,
  "offset": 0
}
```

**Business Rules**:
- **Critical**: ONLY return podcasts where `user_id` matches authenticated user
- Order by `created_date DESC` (newest first)
- Include episode details with RSS article references in `segments`
- Include download_url and stream_url for completed episodes
- Do not return episodes with `status != 'completed'` in `recent_episodes`

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `500 Internal Server Error`: Database error

---

#### 2.2 Search User's Podcasts

**Endpoint**: `GET /api/v1/users/me/podcasts/search`
**Authentication**: JWT Required
**Authorization**: User can only search their own podcasts
**Description**: Search user's podcasts by keywords in title or description.

**Query Parameters**:
- `q` (string, required, min: 2 chars): Search query
- `limit` (integer, optional, default: 20, max: 100): Results per page
- `offset` (integer, optional, default: 0): Pagination offset

**Response** (200 OK):
```json
{
  "data": [
    {
      "podcast_id": 101,
      "title": "My Tech Podcast",
      "description": "Personal tech news podcast covering AI and software",
      "language_code": "en",
      "episode_count": 5,
      "created_date": "2025-10-01T10:00:00Z",
      "relevance_score": 0.95
    }
  ],
  "query": "tech AI",
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

**Business Rules**:
- **Critical**: ONLY search podcasts where `user_id` matches authenticated user
- Search in `title` and `description` fields (case-insensitive)
- PostgreSQL full-text search with `ts_vector` indexing
- Order by relevance score (highest first)
- Minimum query length: 2 characters

**Error Responses**:
- `400 Bad Request`: Invalid query (too short)
  ```json
  {
    "detail": "Search query must be at least 2 characters",
    "error_code": "VALIDATION_ERROR"
  }
  ```
- `401 Unauthorized`: Missing or invalid JWT token

---

#### 2.3 Create Podcast

**Endpoint**: `POST /api/v1/users/me/podcasts`
**Authentication**: JWT Required
**Authorization**: User creates podcast for themselves
**Description**: Create a new podcast with schedule configuration and initial casters/RSS sources.

**Request Body**:
```json
{
  "title": "My New Podcast",
  "description": "A podcast about technology and AI",
  "language_code": "en",
  "target_duration_minutes": 30,
  "topic_focus": "Technology, AI, Software Development",
  "schedule": {
    "frequency": "daily",
    "time_of_day": "06:00",
    "days_of_week": ["monday", "tuesday", "wednesday", "thursday", "friday"]
  },
  "casters": [
    {
      "caster_ref_id": 1,
      "voice_speed": 110,
      "voice_pitch": 100
    }
  ],
  "rss_sources": [
    {
      "rss_id": 1
    }
  ]
}
```

**Request Field Validation**:
- `title`: Required, 3-200 chars, unique per user
- `description`: Optional, max 1000 chars
- `language_code`: Required, ISO 639-1 code (en, es, fr, etc.)
- `target_duration_minutes`: Required, 5-120 minutes
- `topic_focus`: Optional, free text
- `schedule.frequency`: Required, one of: `daily`, `weekly`, `custom`
- `schedule.time_of_day`: Required, HH:MM format
- `schedule.days_of_week`: Required if `frequency = weekly`, array of weekday names
- `casters`: Required, 1-4 caster assignments
- `rss_sources`: Required, 1-10 RSS source IDs

**Response** (201 Created):
```json
{
  "podcast_id": 102,
  "title": "My New Podcast",
  "description": "A podcast about technology and AI",
  "language_code": "en",
  "target_duration_minutes": 30,
  "status": "active",
  "schedule_id": 501,
  "next_episode_date": "2025-11-01T06:00:00Z",
  "created_date": "2025-10-31T10:00:00Z"
}
```

**Business Rules**:
- Podcast is created with `user_id` of authenticated user
- Podcast `status` is set to `active` by default
- `is_public` is set to `false` by default
- Create `scheduled_episodes` entry with provided schedule
- Create `casters` entries from `casters_reference` with custom TTS parameters
- Link RSS sources via `podcast_rss_sources` junction table
- Calculate `next_episode_date` based on schedule

**Error Responses**:
- `400 Bad Request`: Validation error
  ```json
  {
    "detail": "Validation error",
    "error_code": "VALIDATION_ERROR",
    "fields": {
      "title": ["Title must be at least 3 characters long"],
      "casters": ["At least 1 caster is required"]
    }
  }
  ```
- `401 Unauthorized`: Missing or invalid JWT token
- `409 Conflict`: Podcast with same title already exists for user

---

#### 2.4 List Future Scheduled Podcasts

**Endpoint**: `GET /api/v1/users/me/podcasts/scheduled`
**Authentication**: JWT Required
**Authorization**: User can only view their scheduled podcasts
**Description**: Returns list of future scheduled episode generation jobs with manual topics.

**Query Parameters**:
- `from_date` (string, optional, default: today): Filter episodes from date (YYYY-MM-DD)
- `to_date` (string, optional, default: +30 days): Filter episodes until date (YYYY-MM-DD)
- `limit` (integer, optional, default: 50, max: 200): Results per page

**Response** (200 OK):
```json
{
  "data": [
    {
      "podcast_id": 101,
      "podcast_title": "My Tech Podcast",
      "next_episode_date": "2025-11-01T06:00:00Z",
      "schedule_frequency": "daily",
      "manual_topics": [
        {
          "topic_id": 1001,
          "topic_title": "AI in Healthcare",
          "topic_description": "Exploring recent breakthroughs in AI-powered medical diagnosis",
          "topic_source": "manual",
          "scheduled_date": "2025-11-01T06:00:00Z",
          "status": "active"
        }
      ]
    },
    {
      "podcast_id": 102,
      "podcast_title": "Science Weekly",
      "next_episode_date": "2025-11-05T10:00:00Z",
      "schedule_frequency": "weekly",
      "manual_topics": []
    }
  ],
  "from_date": "2025-11-01",
  "to_date": "2025-11-30",
  "total": 2
}
```

**Business Rules**:
- **Critical**: ONLY return scheduled episodes for podcasts where `user_id` matches authenticated user
- Return only future episode generation jobs (`next_episode_date >= NOW()`)
- Include manual topics with `topic_source = 'manual'` and `status = 'active'`
- Order by `next_episode_date ASC` (soonest first)

**Error Responses**:
- `400 Bad Request`: Invalid date format
- `401 Unauthorized`: Missing or invalid JWT token

---

#### 2.5 Add Manual Topic

**Endpoint**: `POST /api/v1/users/me/podcasts/{podcast_id}/topics`
**Authentication**: JWT Required
**Authorization**: User must own the podcast
**Description**: Add a manual topic for a specific podcast with optional scheduled date.

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Request Body**:
```json
{
  "topic_title": "The Future of AI in Healthcare",
  "topic_description": "Exploring recent breakthroughs in AI-powered medical diagnosis and treatment planning",
  "scheduled_date": "2025-11-05T10:00:00Z"
}
```

**Request Field Validation**:
- `topic_title`: Required, 5-300 chars
- `topic_description`: Optional, max 2000 chars
- `scheduled_date`: Optional, ISO 8601 format, must be in future

**Response** (201 Created):
```json
{
  "topic_id": 1001,
  "podcast_id": 101,
  "topic_title": "The Future of AI in Healthcare",
  "topic_description": "Exploring recent breakthroughs in AI-powered medical diagnosis and treatment planning",
  "topic_source": "manual",
  "status": "active",
  "is_used": false,
  "used_in_episode_id": null,
  "relevance_score": 100,
  "source_article_count": 0,
  "created_date": "2025-10-31T10:00:00Z"
}
```

**Business Rules**:
- **Critical**: User must own the podcast (`user_id` matches authenticated user)
- `topic_source` is set to `'manual'` automatically
- `status` is set to `'active'` by default
- `relevance_score` is set to 100 (manual topics have highest priority)
- Manual topics override LLM-discovered topics in episode generation
- If `scheduled_date` is provided, topic is prioritized for that specific episode

**Error Responses**:
- `400 Bad Request`: Validation error
- `401 Unauthorized`: Missing or invalid JWT token
- `403 Forbidden`: User does not own podcast
- `404 Not Found`: Podcast not found

---

#### 2.6 Delete Manual Topic

**Endpoint**: `DELETE /api/v1/users/me/podcasts/{podcast_id}/topics/{topic_id}`
**Authentication**: JWT Required
**Authorization**: User must own the podcast
**Description**: Soft-delete (archive) a manual topic by setting status to 'archived'.

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID
- `topic_id` (integer, required): Topic ID

**Response** (204 No Content)

**Business Rules**:
- **Critical**: User must own the podcast (`user_id` matches authenticated user)
- Topic must have `topic_source = 'manual'` (cannot delete LLM-discovered topics)
- Soft delete: Set `status = 'archived'`, do not hard delete
- If topic is already used in an episode (`is_used = true`), keep it archived but maintain episode reference

**Error Responses**:
- `400 Bad Request`: Cannot delete LLM-discovered topic
  ```json
  {
    "detail": "Cannot delete LLM-discovered topics. Only manual topics can be deleted.",
    "error_code": "VALIDATION_ERROR"
  }
  ```
- `401 Unauthorized`: Missing or invalid JWT token
- `403 Forbidden`: User does not own podcast
- `404 Not Found`: Topic not found

---

### Category 3: Caster Management APIs

#### 3.1 List Casters Reference

**Endpoint**: `GET /api/v1/casters/reference`
**Authentication**: JWT Required
**Description**: Returns list of available casters from the global `casters_reference` library that users can assign to their podcasts.

**Query Parameters**:
- `role` (string, optional): Filter by role (`host`, `guest`)
- `language_code` (string, optional): Filter by language (ISO 639-1)
- `limit` (integer, optional, default: 50, max: 200): Results per page
- `offset` (integer, optional, default: 0): Pagination offset

**Response** (200 OK):
```json
{
  "data": [
    {
      "caster_ref_id": 1,
      "caster_name": "Alex (Host)",
      "caster_bio": "Tech enthusiast with 10 years in software development",
      "role": "host",
      "personality_traits": ["enthusiastic", "knowledgeable", "friendly"],
      "expertise_areas": ["technology", "AI", "software development"],
      "voice_provider": "vibevoice",
      "voice_id": "voice_alex_001",
      "default_voice_speed": 100,
      "default_voice_pitch": 100,
      "language_code": "en",
      "preview_audio_url": "https://cdn.podforger.com/voices/alex_preview.mp3",
      "created_date": "2025-01-15T10:00:00Z"
    },
    {
      "caster_ref_id": 2,
      "caster_name": "Sam (Analyst)",
      "caster_bio": "AI researcher and tech commentator",
      "role": "guest",
      "personality_traits": ["analytical", "humorous", "insightful"],
      "expertise_areas": ["AI", "machine learning", "data science"],
      "voice_provider": "vibevoice",
      "voice_id": "voice_sam_002",
      "default_voice_speed": 100,
      "default_voice_pitch": 100,
      "language_code": "en",
      "preview_audio_url": "https://cdn.podforger.com/voices/sam_preview.mp3",
      "created_date": "2025-01-15T10:00:00Z"
    }
  ],
  "total": 12,
  "limit": 50,
  "offset": 0
}
```

**Business Rules**:
- Return only active casters (`is_active = true`)
- Include `preview_audio_url` for users to hear voice samples
- Order by `caster_name ASC`

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `500 Internal Server Error`: Database error

---

#### 3.2 Assign Caster to Podcast

**Endpoint**: `POST /api/v1/users/me/podcasts/{podcast_id}/casters`
**Authentication**: JWT Required
**Authorization**: User must own the podcast
**Description**: Assign a caster from `casters_reference` to a podcast with custom TTS parameters.

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID

**Request Body**:
```json
{
  "caster_ref_id": 1,
  "voice_speed": 110,
  "voice_pitch": 105
}
```

**Request Field Validation**:
- `caster_ref_id`: Required, must exist in `casters_reference` table
- `voice_speed`: Optional, 50-200 (default: 100 = normal speed)
- `voice_pitch`: Optional, 50-200 (default: 100 = normal pitch)

**Response** (201 Created):
```json
{
  "caster_id": 201,
  "podcast_id": 101,
  "caster_name": "Alex (Host)",
  "caster_bio": "Tech enthusiast with 10 years in software development",
  "role": "host",
  "personality_traits": ["enthusiastic", "knowledgeable", "friendly"],
  "expertise_areas": ["technology", "AI", "software development"],
  "voice_provider": "vibevoice",
  "voice_id": "voice_alex_001",
  "voice_speed": 110,
  "voice_pitch": 105,
  "language_code": "en",
  "is_active": true,
  "created_date": "2025-10-31T10:00:00Z"
}
```

**Business Rules**:
- **Critical**: User must own the podcast (`user_id` matches authenticated user)
- Copy caster details from `casters_reference` to new `casters` entry
- Associate caster with podcast via `podcast_id` FK
- Apply custom `voice_speed` and `voice_pitch` parameters
- Maximum 4 casters per podcast
- Cannot assign same `caster_ref_id` to same podcast twice

**Error Responses**:
- `400 Bad Request`: Validation error (invalid voice parameters, max casters exceeded)
  ```json
  {
    "detail": "Maximum 4 casters per podcast",
    "error_code": "VALIDATION_ERROR"
  }
  ```
- `401 Unauthorized`: Missing or invalid JWT token
- `403 Forbidden`: User does not own podcast
- `404 Not Found`: Podcast or caster reference not found
- `409 Conflict`: Caster already assigned to podcast

---

#### 3.3 Update Caster Configuration

**Endpoint**: `PATCH /api/v1/users/me/podcasts/{podcast_id}/casters/{caster_id}`
**Authentication**: JWT Required
**Authorization**: User must own the podcast
**Description**: Update TTS parameters for a caster assigned to a podcast.

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID
- `caster_id` (integer, required): Caster ID

**Request Body** (all fields optional):
```json
{
  "voice_speed": 115,
  "voice_pitch": 100
}
```

**Request Field Validation**:
- `voice_speed`: Optional, 50-200
- `voice_pitch`: Optional, 50-200

**Response** (200 OK):
```json
{
  "caster_id": 201,
  "podcast_id": 101,
  "voice_speed": 115,
  "voice_pitch": 100,
  "updated_date": "2025-10-31T11:00:00Z"
}
```

**Business Rules**:
- **Critical**: User must own the podcast (`user_id` matches authenticated user)
- Only update provided fields (partial update)
- Cannot change `caster_name`, `voice_id`, or other reference data (must delete and re-assign)

**Error Responses**:
- `400 Bad Request`: Validation error (invalid voice parameters)
- `401 Unauthorized`: Missing or invalid JWT token
- `403 Forbidden`: User does not own podcast
- `404 Not Found`: Caster or podcast not found

---

### Category 4: User Profile Management APIs

#### 4.1 Get User Details

**Endpoint**: `GET /api/v1/users/me`
**Authentication**: JWT Required
**Description**: Returns detailed information about the authenticated user.

**Response** (200 OK):
```json
{
  "user_id": 123,
  "email": "user@example.com",
  "full_name": "John Doe",
  "role": "user",
  "is_active": true,
  "is_verified": true,
  "podcast_count": 3,
  "total_episodes": 15,
  "last_login": "2025-10-31T10:00:00Z",
  "created_date": "2025-01-15T10:00:00Z",
  "updated_date": "2025-10-31T09:00:00Z"
}
```

**Business Rules**:
- Return user details from JWT token (`user_id`)
- Include aggregated statistics: `podcast_count`, `total_episodes`
- Do not return `hashed_password`, `verification_token`, `reset_token`

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `404 Not Found`: User not found (deleted account)

---

#### 4.2 Update User Profile

**Endpoint**: `PATCH /api/v1/users/me`
**Authentication**: JWT Required
**Description**: Update current user's profile information.

**Request Body** (all fields optional):
```json
{
  "full_name": "John Michael Doe",
  "email": "newemail@example.com"
}
```

**Request Field Validation**:
- `full_name`: Optional, 2-200 chars
- `email`: Optional, valid email format, unique

**Response** (200 OK):
```json
{
  "user_id": 123,
  "email": "newemail@example.com",
  "full_name": "John Michael Doe",
  "updated_date": "2025-10-31T11:00:00Z"
}
```

**Business Rules**:
- Only update provided fields (partial update)
- If email is changed, set `is_verified = false` and send verification email
- Cannot change `user_id`, `role`, `is_active` (admin-only fields)

**Error Responses**:
- `400 Bad Request`: Validation error
  ```json
  {
    "detail": "Validation error",
    "error_code": "VALIDATION_ERROR",
    "fields": {
      "email": ["Email is already in use"]
    }
  }
  ```
- `401 Unauthorized`: Missing or invalid JWT token
- `409 Conflict`: Email already in use

---

#### 4.3 Change User Password

**Endpoint**: `POST /api/v1/users/me/change-password`
**Authentication**: JWT Required
**Description**: Change current user's password.

**Request Body**:
```json
{
  "current_password": "oldPassword123!",
  "new_password": "newSecurePassword456!"
}
```

**Request Field Validation**:
- `current_password`: Required
- `new_password`: Required, min 8 chars, must include uppercase, lowercase, number, special char

**Response** (200 OK):
```json
{
  "message": "Password changed successfully"
}
```

**Business Rules**:
- Verify `current_password` matches user's `hashed_password`
- Hash `new_password` with bcrypt (salt rounds: 12)
- Invalidate all existing user sessions except current one

**Error Responses**:
- `400 Bad Request`: Validation error (weak password, same as current password)
  ```json
  {
    "detail": "New password must be different from current password",
    "error_code": "VALIDATION_ERROR"
  }
  ```
- `401 Unauthorized`: Incorrect current password or missing JWT token
  ```json
  {
    "detail": "Current password is incorrect",
    "error_code": "AUTHENTICATION_REQUIRED"
  }
  ```

---

#### 4.4 Delete User Account

**Endpoint**: `DELETE /api/v1/users/me`
**Authentication**: JWT Required
**Description**: Soft-delete current user's account (set `is_active = false`).

**Request Body**:
```json
{
  "password": "currentPassword123!",
  "confirmation": "DELETE"
}
```

**Request Field Validation**:
- `password`: Required (verify before deletion)
- `confirmation`: Required, must be exact string `"DELETE"`

**Response** (204 No Content)

**Business Rules**:
- Verify `password` matches user's `hashed_password`
- Soft delete: Set `is_active = false`, do not hard delete
- Cascade: Set all user's podcasts to `is_active = false`
- Preserve data for legal/compliance reasons
- Invalidate all user sessions
- User can request account restoration within 30 days (support ticket)

**Error Responses**:
- `400 Bad Request`: Invalid confirmation
  ```json
  {
    "detail": "Confirmation must be exactly 'DELETE'",
    "error_code": "VALIDATION_ERROR"
  }
  ```
- `401 Unauthorized`: Incorrect password or missing JWT token

---

## Security Model

### Authentication

**JWT Bearer Token**:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Token Payload**:
```json
{
  "user_id": 123,
  "email": "user@example.com",
  "role": "user",
  "exp": 1698764400
}
```

**Token Lifetime**: 1 hour (3600 seconds)
**Refresh Strategy**: Client refreshes token before expiration via `/auth/refresh` endpoint

### Authorization Matrix

| Endpoint | Auth | User-Scoped | Access Control |
|----------|------|-------------|----------------|
| **Public Sample APIs** | None | No | Only `is_public = true` podcasts |
| **User Podcast APIs** | JWT | Yes | `user_id` matches authenticated user |
| **Caster APIs** | JWT | Yes | Podcast `user_id` matches authenticated user |
| **User Profile APIs** | JWT | Yes | User can only manage their own profile |

### Input Validation

**Security Requirements**:
1. **Pydantic Validation**: All request bodies validated with Pydantic schemas
2. **SQL Injection Prevention**: SQLAlchemy ORM only (no raw SQL)
3. **XSS Prevention**: No HTML rendering in API (frontend responsibility)
4. **CSRF Protection**: Not required (stateless JWT API)
5. **Rate Limiting**: 100 requests/minute per user (authenticated), 20/minute (unauthenticated)

### Data Access Rules

**User-Scoped Data**:
```python
# CORRECT: Always filter by user_id from JWT token
podcasts = db.query(Podcast).filter(
    Podcast.user_id == current_user.user_id,
    Podcast.is_active == True
).all()

# WRONG: Never trust user_id from request body
podcasts = db.query(Podcast).filter(
    Podcast.user_id == request_body.user_id  # SECURITY VULNERABILITY
).all()
```

**Public Data**:
```python
# CORRECT: Only return public podcasts
public_podcasts = db.query(Podcast).filter(
    Podcast.is_public == True
).all()
```

---

## Implementation Phases

### Phase 1: Database Schema Changes (2 hours)

**Tasks**:
1. Create Alembic migration for `casters_reference` table
2. Add `is_public` column to `podcasts` table
3. Add `podcast_id` FK to `casters` table (if not exists)
4. Create seed data for `casters_reference` (5-10 sample casters)
5. Run migrations and verify schema

**Deliverables**:
- Migration file: `backend/alembic/versions/XXX_dd17_api_enhancements.py`
- Seed data: `database/seed/casters_reference_seed.sql`
- Updated: `docs/db_datamodel.md` (add `casters_reference` table documentation)

---

### Phase 2: Public Sample Podcast APIs (4 hours)

**Tasks** (TDD Order):
1. **Write Tests FIRST**:
   - Unit tests: `tests/unit/services/test_public_podcast_service.py` (10 tests)
   - Integration tests: `tests/integration/test_public_podcasts_api.py` (8 tests)
   - Security tests: Verify no authentication required, public-only data access

2. **Implement Services**:
   - `backend/app/services/public_podcast_service.py`
   - Methods: `list_public_podcasts()`, `get_public_podcast_details()`, `get_public_episode_details()`

3. **Implement API Endpoints**:
   - `backend/app/api/v1/public_podcasts.py`
   - Endpoints: `GET /api/v1/public/podcasts`, `GET /api/v1/public/podcasts/{podcast_id}`, `GET /api/v1/public/podcasts/{podcast_id}/episodes/{episode_id}`

4. **Pydantic Schemas**:
   - `backend/app/schemas/public_podcast.py`
   - Schemas: `PublicPodcastList`, `PublicPodcastDetails`, `PublicEpisodeDetails`

**Deliverables**:
- 18 tests passing (10 unit + 8 integration)
- 80%+ coverage for `public_podcast_service.py`
- 3 API endpoints working

---

### Phase 3: User Podcast Management APIs (6 hours)

**Tasks** (TDD Order):
1. **Write Tests FIRST**:
   - Unit tests: `tests/unit/services/test_user_podcast_service.py` (15 tests)
   - Integration tests: `tests/integration/test_user_podcasts_api.py` (12 tests)
   - Security tests: Verify JWT required, user-scoped data access

2. **Extend Services**:
   - `backend/app/services/podcast_service.py` (may already exist)
   - Methods: `get_user_podcasts()`, `search_user_podcasts()`, `create_podcast()`, `list_scheduled_podcasts()`, `add_manual_topic()`, `delete_manual_topic()`

3. **Implement API Endpoints**:
   - `backend/app/api/v1/user_podcasts.py`
   - Endpoints: `GET /api/v1/users/me/podcasts`, `GET /api/v1/users/me/podcasts/search`, `POST /api/v1/users/me/podcasts`, `GET /api/v1/users/me/podcasts/scheduled`, `POST /api/v1/users/me/podcasts/{podcast_id}/topics`, `DELETE /api/v1/users/me/podcasts/{podcast_id}/topics/{topic_id}`

4. **Pydantic Schemas**:
   - `backend/app/schemas/user_podcast.py`
   - Schemas: `UserPodcastList`, `UserPodcastSearch`, `CreatePodcastRequest`, `ScheduledPodcastList`, `ManualTopicRequest`

**Deliverables**:
- 27 tests passing (15 unit + 12 integration)
- 80%+ coverage for podcast service methods
- 6 API endpoints working (5 main + 1 delete)

---

### Phase 4: Caster Management APIs (4 hours)

**Tasks** (TDD Order):
1. **Write Tests FIRST**:
   - Unit tests: `tests/unit/services/test_caster_reference_service.py` (12 tests)
   - Integration tests: `tests/integration/test_caster_management_api.py` (10 tests)
   - Security tests: Verify JWT required, user owns podcast

2. **Implement Services**:
   - `backend/app/services/caster_reference_service.py`
   - Methods: `list_casters_reference()`, `assign_caster_to_podcast()`, `update_caster_config()`

3. **Implement API Endpoints**:
   - `backend/app/api/v1/caster_reference.py`
   - Endpoints: `GET /api/v1/casters/reference`, `POST /api/v1/users/me/podcasts/{podcast_id}/casters`, `PATCH /api/v1/users/me/podcasts/{podcast_id}/casters/{caster_id}`

4. **Pydantic Schemas**:
   - `backend/app/schemas/caster_reference.py`
   - Schemas: `CasterReferenceList`, `AssignCasterRequest`, `UpdateCasterConfigRequest`

**Deliverables**:
- 22 tests passing (12 unit + 10 integration)
- 80%+ coverage for caster reference service
- 3 API endpoints working

---

### Phase 5: User Profile Management APIs (3 hours)

**Tasks** (TDD Order):
1. **Write Tests FIRST**:
   - Unit tests: `tests/unit/services/test_user_profile_service.py` (10 tests)
   - Integration tests: `tests/integration/test_user_profile_api.py` (8 tests)
   - Security tests: Verify JWT required, user can only manage own profile

2. **Extend Services**:
   - `backend/app/services/user_service.py` (may already exist)
   - Methods: `get_user_details()`, `update_user_profile()`, `change_password()`, `delete_user_account()`

3. **Implement API Endpoints**:
   - Endpoints may already exist in `backend/app/api/routes/users.py`
   - Verify/add: `GET /api/v1/users/me`, `PATCH /api/v1/users/me`, `POST /api/v1/users/me/change-password`, `DELETE /api/v1/users/me`

4. **Pydantic Schemas**:
   - `backend/app/schemas/user.py` (may already exist)
   - Verify/add: `UserDetails`, `UpdateUserProfileRequest`, `ChangePasswordRequest`, `DeleteAccountRequest`

**Deliverables**:
- 18 tests passing (10 unit + 8 integration)
- 80%+ coverage for user service methods
- 4 API endpoints working

---

### Phase 6: Security & Observability (2 hours)

**Tasks**:
1. **Security Hardening**:
   - Review all endpoints for authorization checks
   - Add rate limiting decorators
   - Verify input validation with Pydantic
   - Ensure no sensitive data in logs

2. **Observability**:
   - Add Prometheus metrics for all new endpoints
   - Add structured logging with `structlog`
   - Log all operations with `user_id`, `podcast_id`, `operation` fields

3. **Documentation**:
   - Update `docs/api-design.md` with new endpoints
   - Generate OpenAPI spec from FastAPI
   - Verify API documentation accuracy

**Deliverables**:
- Prometheus metrics for all 15 new endpoints
- Structured logging for all operations
- Updated API documentation

---

### Phase 7: Testing & Validation (3 hours)

**Tasks**:
1. **Run Full Test Suite**:
   ```bash
   pytest tests/ -v --cov=backend --cov-report=html --cov-report=term-missing
   ```
   - Expected: 95+ tests passing, 80%+ coverage

2. **Manual Testing**:
   - Test each endpoint with `curl` or Postman
   - Verify authorization rules
   - Test error handling (401, 403, 404, 400, 409)

3. **Integration Testing**:
   - Complete user workflow: Register → Create Podcast → Add Caster → Add Topic → View Scheduled Episodes

**Deliverables**:
- 95+ tests passing
- 80%+ coverage verified
- Manual test scenarios documented

---

## Testing Strategy

### Test Coverage Requirements

**Overall**: 80%+ code coverage for all new code

**Test Breakdown**:
- **Unit Tests**: 57 tests (services only, mocked dependencies)
- **Integration Tests**: 38 tests (API endpoints, real database)
- **Security Tests**: 15 tests (authorization, input validation)
- **Total**: 110 tests

### Test Categories

#### Unit Tests

**File**: `tests/unit/services/test_public_podcast_service.py` (10 tests)
- `test_list_public_podcasts_returns_only_public()`
- `test_list_public_podcasts_excludes_user_owned()`
- `test_get_public_podcast_details_includes_casters()`
- `test_get_public_podcast_details_excludes_tts_params()`
- `test_get_public_episode_details_includes_topics()`
- `test_get_public_episode_details_includes_rss_articles()`
- `test_get_public_episode_details_only_completed_episodes()`
- `test_get_public_podcast_not_found_if_not_public()`
- `test_get_public_episode_not_found_if_not_completed()`
- `test_list_public_podcasts_pagination()`

**File**: `tests/unit/services/test_user_podcast_service.py` (15 tests)
- `test_get_user_podcasts_filters_by_user_id()`
- `test_get_user_podcasts_orders_by_created_date_desc()`
- `test_get_user_podcasts_includes_episode_details()`
- `test_search_user_podcasts_filters_by_user_id()`
- `test_search_user_podcasts_full_text_search()`
- `test_search_user_podcasts_relevance_ordering()`
- `test_create_podcast_sets_user_id_from_jwt()`
- `test_create_podcast_creates_schedule()`
- `test_create_podcast_links_rss_sources()`
- `test_create_podcast_assigns_casters()`
- `test_list_scheduled_podcasts_filters_by_user_id()`
- `test_list_scheduled_podcasts_includes_manual_topics()`
- `test_add_manual_topic_sets_source_manual()`
- `test_add_manual_topic_requires_ownership()`
- `test_delete_manual_topic_only_manual_allowed()`

**File**: `tests/unit/services/test_caster_reference_service.py` (12 tests)
- `test_list_casters_reference_returns_all_active()`
- `test_list_casters_reference_filters_by_role()`
- `test_list_casters_reference_filters_by_language()`
- `test_assign_caster_to_podcast_copies_reference_data()`
- `test_assign_caster_to_podcast_applies_custom_params()`
- `test_assign_caster_to_podcast_links_to_podcast()`
- `test_assign_caster_to_podcast_max_4_casters()`
- `test_assign_caster_to_podcast_no_duplicates()`
- `test_update_caster_config_updates_voice_params()`
- `test_update_caster_config_requires_ownership()`
- `test_update_caster_config_partial_update()`
- `test_assign_caster_validates_reference_exists()`

**File**: `tests/unit/services/test_user_profile_service.py` (10 tests)
- `test_get_user_details_includes_statistics()`
- `test_get_user_details_excludes_sensitive_data()`
- `test_update_user_profile_partial_update()`
- `test_update_user_profile_email_change_resets_verification()`
- `test_update_user_profile_email_uniqueness()`
- `test_change_password_verifies_current_password()`
- `test_change_password_hashes_new_password()`
- `test_change_password_invalidates_sessions()`
- `test_delete_user_account_soft_delete()`
- `test_delete_user_account_cascades_to_podcasts()`

**Total Unit Tests**: 47 tests

---

#### Integration Tests

**File**: `tests/integration/test_public_podcasts_api.py` (8 tests)
- `test_list_public_podcasts_no_auth_required()`
- `test_get_public_podcast_details_no_auth_required()`
- `test_get_public_episode_details_no_auth_required()`
- `test_get_public_podcast_404_if_not_public()`
- `test_get_public_episode_404_if_not_completed()`
- `test_list_public_podcasts_pagination()`
- `test_get_public_podcast_includes_casters()`
- `test_get_public_episode_includes_rss_articles()`

**File**: `tests/integration/test_user_podcasts_api.py` (12 tests)
- `test_get_user_podcasts_requires_jwt()`
- `test_get_user_podcasts_returns_only_owned()`
- `test_search_user_podcasts_requires_jwt()`
- `test_search_user_podcasts_filters_by_keywords()`
- `test_create_podcast_requires_jwt()`
- `test_create_podcast_creates_schedule()`
- `test_create_podcast_validation_errors()`
- `test_list_scheduled_podcasts_requires_jwt()`
- `test_list_scheduled_podcasts_includes_manual_topics()`
- `test_add_manual_topic_requires_jwt()`
- `test_add_manual_topic_requires_ownership()`
- `test_delete_manual_topic_requires_ownership()`

**File**: `tests/integration/test_caster_management_api.py` (10 tests)
- `test_list_casters_reference_requires_jwt()`
- `test_list_casters_reference_filters_by_role()`
- `test_assign_caster_requires_jwt()`
- `test_assign_caster_requires_ownership()`
- `test_assign_caster_creates_podcast_caster()`
- `test_assign_caster_applies_custom_tts_params()`
- `test_assign_caster_max_4_per_podcast()`
- `test_assign_caster_no_duplicates()`
- `test_update_caster_config_requires_ownership()`
- `test_update_caster_config_partial_update()`

**File**: `tests/integration/test_user_profile_api.py` (8 tests)
- `test_get_user_details_requires_jwt()`
- `test_get_user_details_returns_current_user()`
- `test_update_user_profile_requires_jwt()`
- `test_update_user_profile_partial_update()`
- `test_change_password_requires_jwt()`
- `test_change_password_verifies_current()`
- `test_delete_user_account_requires_jwt()`
- `test_delete_user_account_requires_confirmation()`

**Total Integration Tests**: 38 tests

---

#### Security Tests

**File**: `tests/security/test_dd17_security.py` (15 tests)
- `test_public_apis_no_auth_required()`
- `test_user_apis_require_jwt()`
- `test_user_apis_enforce_ownership()`
- `test_user_apis_cannot_access_other_users_data()`
- `test_public_apis_only_return_public_podcasts()`
- `test_public_apis_exclude_user_owned_podcasts()`
- `test_create_podcast_sets_user_id_from_jwt_not_request()`
- `test_assign_caster_requires_podcast_ownership()`
- `test_delete_manual_topic_requires_podcast_ownership()`
- `test_update_caster_config_requires_podcast_ownership()`
- `test_sql_injection_prevention()`
- `test_xss_prevention_in_input()`
- `test_rate_limiting_enforced()`
- `test_sensitive_data_not_logged()`
- `test_password_hashing_security()`

**Total Security Tests**: 15 tests

---

### Test Execution

```bash
# Run all tests with coverage
pytest tests/ -v --cov=backend --cov-report=html --cov-report=term-missing

# Run specific test category
pytest tests/unit/ -v
pytest tests/integration/ -v
pytest tests/security/ -v

# Run specific test file
pytest tests/unit/services/test_public_podcast_service.py -v

# Check coverage for specific module
pytest tests/ --cov=backend.app.services.public_podcast_service --cov-report=term-missing
```

**Expected Output**:
```
==================== test session starts ====================
collected 110 items

tests/unit/services/test_public_podcast_service.py ..........    [10/110]
tests/unit/services/test_user_podcast_service.py ...............   [25/110]
tests/unit/services/test_caster_reference_service.py ............  [37/110]
tests/unit/services/test_user_profile_service.py ..........       [47/110]
tests/integration/test_public_podcasts_api.py ........             [55/110]
tests/integration/test_user_podcasts_api.py ............          [67/110]
tests/integration/test_caster_management_api.py ..........         [77/110]
tests/integration/test_user_profile_api.py ........                [85/110]
tests/security/test_dd17_security.py ...............               [100/110]

==================== 110 passed in 45.23s ====================

Coverage:
  backend/app/services/public_podcast_service.py     85%
  backend/app/services/podcast_service.py            82%
  backend/app/services/caster_reference_service.py   87%
  backend/app/services/user_service.py               84%
  backend/app/api/v1/public_podcasts.py              90%
  backend/app/api/v1/user_podcasts.py                88%
  backend/app/api/v1/caster_reference.py             89%
  backend/app/api/routes/users.py                    86%

  TOTAL COVERAGE: 86%
```

---

## Dependencies

### Existing System Components

**Required** (must be implemented first):
- ✅ Authentication system (`app/auth/`) - JWT token generation, user management
- ✅ Database models (`app/models/`) - User, Podcast, Episode, Topics, Casters
- ✅ Core services - Database session management, logging, config

**Assumed Working**:
- PostgreSQL database with Alembic migrations
- JWT authentication with bearer token support
- Pydantic schema validation
- FastAPI application with CORS configured

### External Libraries

**Python Packages** (should already be installed):
```toml
[tool.poetry.dependencies]
fastapi = "^0.104.0"
sqlalchemy = "^2.0.0"
alembic = "^1.12.0"
pydantic = "^2.5.0"
python-jose = "^3.3.0"  # JWT tokens
bcrypt = "^4.1.0"  # Password hashing
structlog = "^23.2.0"  # Structured logging
prometheus-client = "^0.19.0"  # Metrics
pytest = "^7.4.0"
pytest-cov = "^4.1.0"
pytest-asyncio = "^0.21.0"
httpx = "^0.25.0"  # For integration tests
```

**New Packages** (if not installed):
```bash
poetry add python-multipart  # For file uploads (if needed)
```

---

## Success Criteria

### Functional Requirements

1. **Public Sample APIs**:
   - ✅ 3 endpoints implemented and working
   - ✅ No authentication required
   - ✅ Only `is_public = true` podcasts returned
   - ✅ Never return user-owned podcasts
   - ✅ Include caster bios but not TTS parameters
   - ✅ Episode details include RSS articles and topics

2. **User Podcast APIs**:
   - ✅ 6 endpoints implemented (5 main + 1 delete)
   - ✅ JWT authentication enforced
   - ✅ User-scoped data access (never return other users' data)
   - ✅ Search functionality with full-text search
   - ✅ Podcast creation with schedule and casters
   - ✅ Manual topic management

3. **Caster Management APIs**:
   - ✅ 3 endpoints implemented
   - ✅ New `casters_reference` table with seed data
   - ✅ Caster assignment with custom TTS parameters
   - ✅ Maximum 4 casters per podcast enforced
   - ✅ No duplicate caster assignments

4. **User Profile APIs**:
   - ✅ 4 endpoints implemented (CRUD operations)
   - ✅ User can only manage own profile
   - ✅ Password change with verification
   - ✅ Soft delete with cascade to podcasts

### Quality Requirements

1. **Testing**:
   - ✅ 110 tests passing (47 unit + 38 integration + 15 security + 10 edge cases)
   - ✅ 80%+ code coverage for all new code
   - ✅ No skipped tests
   - ✅ All edge cases covered

2. **Security**:
   - ✅ JWT authentication on all user-scoped endpoints
   - ✅ Authorization enforcement (user can only access own data)
   - ✅ Input validation with Pydantic
   - ✅ SQL injection prevention (SQLAlchemy ORM only)
   - ✅ No sensitive data in logs
   - ✅ Rate limiting enforced

3. **Observability**:
   - ✅ Prometheus metrics for all 15 endpoints
   - ✅ Structured logging with `user_id`, `podcast_id`, `operation` fields
   - ✅ All operations logged

4. **Code Quality**:
   - ✅ Type hints on all functions
   - ✅ Docstrings on all public methods
   - ✅ No TODO comments
   - ✅ Linting passes (ruff, black, mypy)

5. **Documentation**:
   - ✅ `docs/api-design.md` updated with new endpoints
   - ✅ `docs/db_datamodel.md` updated with `casters_reference` table
   - ✅ OpenAPI spec auto-generated from FastAPI
   - ✅ Endpoint descriptions and examples

---

## Risk Assessment

### Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Database schema conflicts** | Medium | High | Review existing schema carefully, test migrations on staging |
| **Authorization bypass vulnerabilities** | Medium | Critical | Comprehensive security tests, code review |
| **Performance issues with full-text search** | Low | Medium | Add database indexes, implement caching |
| **TDD workflow delays** | Low | Low | Follow implementation order strictly, write tests first |

### Implementation Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Scope creep** | Medium | Medium | Stick to defined endpoints, defer enhancements to future DDs |
| **Test coverage below 80%** | Low | High | Use pytest-cov, fail CI if coverage drops |
| **Integration with existing code** | Medium | Medium | Read existing services, follow patterns |

---

## Future Enhancements (Out of Scope)

The following features are **not included** in DD-17 and will be addressed in future design documents:

1. **Subscription & Payment Management**:
   - Stripe integration
   - Subscription plans (free, pro, enterprise)
   - Usage quotas and billing

2. **Admin Dashboard APIs**:
   - Admin podcast management
   - User management APIs
   - System metrics and monitoring

3. **Podcast Publishing & Distribution**:
   - RSS feed generation
   - Podcast platform integration (Spotify, Apple Podcasts)
   - Automatic publishing workflows

4. **Real-Time Notifications**:
   - WebSocket support
   - Episode generation progress updates
   - Email/push notifications

5. **Advanced Analytics**:
   - Listener statistics
   - Engagement metrics
   - Content performance analytics

6. **Advanced Search Features**:
   - Elasticsearch integration
   - Advanced filtering (date ranges, multiple tags)
   - Saved searches

---

## Appendix A: Example Workflows

### Workflow 1: Unregistered User Explores Sample Podcasts

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API

    User->>Frontend: Visit homepage
    Frontend->>API: GET /api/v1/public/podcasts
    API-->>Frontend: List of public podcasts
    Frontend-->>User: Display podcast grid

    User->>Frontend: Click "Tech News Daily"
    Frontend->>API: GET /api/v1/public/podcasts/1
    API-->>Frontend: Podcast details + casters + episodes
    Frontend-->>User: Display podcast page

    User->>Frontend: Click "Episode 145"
    Frontend->>API: GET /api/v1/public/podcasts/1/episodes/501
    API-->>Frontend: Episode details + topics + RSS articles + audio URLs
    Frontend-->>User: Display episode player with topics
```

---

### Workflow 2: Registered User Creates Podcast

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Database

    User->>Frontend: Click "Create Podcast"
    Frontend->>API: GET /api/v1/casters/reference
    API-->>Frontend: List of available casters
    Frontend-->>User: Display caster selection

    User->>Frontend: Fill form + select casters + set TTS params
    Frontend->>API: POST /api/v1/users/me/podcasts (JWT)
    API->>Database: Create podcast with user_id from JWT
    API->>Database: Create schedule
    API->>Database: Assign casters with custom TTS params
    API->>Database: Link RSS sources
    Database-->>API: Podcast created
    API-->>Frontend: Podcast details + schedule
    Frontend-->>User: "Podcast created! First episode: Nov 1, 06:00"
```

---

### Workflow 3: User Adds Manual Topic

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Database

    User->>Frontend: Navigate to "My Podcasts"
    Frontend->>API: GET /api/v1/users/me/podcasts (JWT)
    API-->>Frontend: User's podcasts
    Frontend-->>User: Display podcast list

    User->>Frontend: Click "Add Topic" for "Tech Podcast"
    User->>Frontend: Enter topic: "AI in Healthcare"
    Frontend->>API: POST /api/v1/users/me/podcasts/101/topics (JWT)
    API->>Database: Verify user owns podcast_id=101
    API->>Database: Create topic with source='manual', score=100
    Database-->>API: Topic created
    API-->>Frontend: Topic details
    Frontend-->>User: "Topic added! Priority in next episode."
```

---

## Appendix B: Pydantic Schema Examples

### Public Podcast Schemas

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class PublicCasterBasic(BaseModel):
    caster_id: int
    caster_name: str
    role: str

class PublicPodcastListItem(BaseModel):
    podcast_id: int
    title: str
    description: Optional[str]
    language_code: str
    target_duration_minutes: int
    episode_count: int
    casters: List[PublicCasterBasic]
    created_date: datetime

class PublicPodcastListResponse(BaseModel):
    data: List[PublicPodcastListItem]
    total: int
    limit: int
    offset: int

class PublicCasterDetails(BaseModel):
    caster_id: int
    caster_name: str
    caster_bio: str
    role: str
    personality_traits: List[str]
    expertise_areas: List[str]

class PublicEpisodeBasic(BaseModel):
    episode_id: int
    title: str
    description: Optional[str]
    status: str
    audio_duration_seconds: Optional[int]
    published_date: Optional[datetime]

class PublicPodcastDetails(BaseModel):
    podcast_id: int
    title: str
    description: Optional[str]
    language_code: str
    target_duration_minutes: int
    topic_focus: Optional[str]
    episode_count: int
    total_duration_minutes: int
    casters: List[PublicCasterDetails]
    recent_episodes: List[PublicEpisodeBasic]
    created_date: datetime
```

---

## Appendix C: SQL Queries Examples

### Query 1: List Public Podcasts (No Auth)

```sql
SELECT
    p.podcast_id,
    p.title,
    p.description,
    p.language_code,
    p.target_duration_minutes,
    COUNT(DISTINCT e.episode_id) as episode_count,
    p.created_date
FROM podcasts p
LEFT JOIN episodes e ON p.podcast_id = e.podcast_id AND e.status = 'completed'
WHERE p.is_public = true
AND p.is_active = true
GROUP BY p.podcast_id
ORDER BY p.created_date DESC
LIMIT :limit OFFSET :offset;
```

---

### Query 2: Get User's Podcasts (JWT Auth)

```sql
SELECT
    p.podcast_id,
    p.title,
    p.description,
    p.language_code,
    p.target_duration_minutes,
    p.status,
    COUNT(DISTINCT e.episode_id) as episode_count,
    SUM(e.audio_duration_seconds) / 60 as total_duration_minutes,
    p.created_date
FROM podcasts p
LEFT JOIN episodes e ON p.podcast_id = e.podcast_id AND e.status = 'completed'
WHERE p.user_id = :user_id  -- From JWT token
AND p.is_active = true
GROUP BY p.podcast_id
ORDER BY p.created_date DESC
LIMIT :limit OFFSET :offset;
```

---

### Query 3: Search User's Podcasts (Full-Text Search)

```sql
SELECT
    p.podcast_id,
    p.title,
    p.description,
    p.language_code,
    COUNT(DISTINCT e.episode_id) as episode_count,
    p.created_date,
    ts_rank(
        to_tsvector('english', p.title || ' ' || COALESCE(p.description, '')),
        plainto_tsquery('english', :query)
    ) as relevance_score
FROM podcasts p
LEFT JOIN episodes e ON p.podcast_id = e.podcast_id AND e.status = 'completed'
WHERE p.user_id = :user_id  -- From JWT token
AND p.is_active = true
AND (
    to_tsvector('english', p.title || ' ' || COALESCE(p.description, ''))
    @@ plainto_tsquery('english', :query)
)
GROUP BY p.podcast_id
ORDER BY relevance_score DESC
LIMIT :limit OFFSET :offset;
```

---

## Appendix D: Error Handling Standards

### Standard Error Response Format

```json
{
  "detail": "Human-readable error message",
  "error_code": "ERROR_CODE",
  "timestamp": "2025-10-31T10:00:00Z",
  "request_id": "req_abc123",
  "fields": {
    "field_name": ["Error message for field"]
  }
}
```

### Error Code Reference

| HTTP Status | Error Code | Description | Example |
|-------------|-----------|-------------|---------|
| 400 | VALIDATION_ERROR | Request validation failed | Invalid email format |
| 401 | AUTHENTICATION_REQUIRED | Missing or invalid JWT token | Token expired |
| 403 | PERMISSION_DENIED | User lacks permissions | Not podcast owner |
| 404 | RESOURCE_NOT_FOUND | Resource doesn't exist | Podcast not found |
| 409 | RESOURCE_CONFLICT | Resource already exists | Email already in use |
| 429 | RATE_LIMIT_EXCEEDED | Too many requests | Rate limit: 100/min |
| 500 | INTERNAL_ERROR | Server error | Database connection failed |

---

## Document End

**Total Lines**: ~1600 lines
**Estimated Implementation Time**: 24 hours
**Test Count**: 110 tests (80%+ coverage)
**API Endpoints**: 15 new endpoints across 4 categories

**Ready for Implementation**: ✅
