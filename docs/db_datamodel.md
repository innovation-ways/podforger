# PodForger Database Model Documentation

**Purpose**: Central source of truth for all database objects in the PodForger system.

**Last Updated**: 2026-01-23
**Status**: ✅ Aligned with Alembic migrations (F113: Content Area Default Covers)

**Table Count**: 60 tables (excluding alembic_version) across 8 categories:
- Core Platform: 9 tables (podcasts, casters, casters_ref, content_areas, podcast_content_areas, content_area_rss_sources, scheduled_episodes, scheduled_tasks, **schedule_run_history**)
- Configuration: 1 table (podforger_config)
- Authentication & User Management: 12 tables (users, user_preferences, user_sessions, **password_reset_tokens [F070]**, user_api_keys, user_roles, email_verification_events, email_change_requests, **user_notifications**, **feedback_submissions [F080]**, **user_podcast_subscriptions [F083]**, **user_episode_views [F083]**)
- Payment & Subscription: 9 tables (subscription_plans, tier_configurations, subscriptions, payment_methods, invoices, usage_records, **consumption_records [F081]**, **minute_packages [F084]**, stripe_webhook_events)
- Task Processing & Queue: 2 tables
- Audit & Security: 3 tables
- RSS & Content: 5 tables
- Episodes & Audio: 12 tables (includes tts_workers for DD-F007 Phase 2, episode_status_mappings for F056, **episode_sub_segments [F111]**)
- LLM & Classification: 5 tables
- Topics & Research: 3 tables

---

## Important Notes

⚠️ **Schema Alignment**: This documentation is now synchronized with the actual Alembic migration schema (revision 962d5e257b03). All column names, types, and relationships match the deployed database.

⚠️ **Sequence Names**: PostgreSQL sequences follow the pattern `tablename_columnname_seq` (e.g., `podcasts_podcast_id_seq`, not `podcasts_id_seq`).

⚠️ **Junction Tables**: Many-to-many relationships use junction tables (e.g., `podcast_rss_sources`, `episode_segment_casters`).

---

## Database Objects Inventory

### Core Platform Tables

#### Table: `podcasts`
- **Type**: Table
- **Description**: Podcast configuration and metadata

**Fields**:
| Field                   | Type                     | Nullable | Default           | Description                                   |
|-------------------------|--------------------------|----------|-------------------|-----------------------------------------------|
| podcast_id              | INTEGER (PK)             | NO       | auto              | Primary key                                   |
| user_id                 | INTEGER (FK)             | NO       | -                 | Owner user ID (DD-F004: now NOT NULL)         |
| title                   | VARCHAR(200)             | NO       | -                 | Podcast title                                 |
| description             | TEXT                     | YES      | NULL              | Podcast description (max 500 chars, public)   |
| description_llm         | TEXT                     | YES      | NULL              | Private AI generation instructions (max 5000 chars) **[F095]** |
| language_code           | VARCHAR(10)              | NO       | 'en'              | Language code (ISO 639-1)                     |
| cover_image             | BYTEA                    | YES      | NULL              | Cover image binary (DD-F004)                  |
| cover_image_content_type| VARCHAR(50)              | YES      | NULL              | Cover image MIME type (DD-F004)               |
| target_duration_minutes | INTEGER                  | NO       | 15                | Target episode duration                       |
| segment_mix             | JSONB                    | YES      | NULL              | Episode segment configuration (DD-F004)       |
| episode_frequency       | VARCHAR(20)              | NO       | 'manual'          | Frequency: daily/weekly/weekly_custom/monthly/manual |
| publication_schedule    | JSONB                    | YES      | NULL              | Publication schedule config (DD-F004)         |
| tts_provider            | VARCHAR(50)              | NO       | 'vibevoice'       | TTS provider name                             |
| tts_model_version       | VARCHAR(50)              | YES      | NULL              | TTS model version (e.g., "7b")                |
| tts_provider_config     | JSONB                    | YES      | NULL              | Provider-specific config                      |
| topic_focus             | TEXT                     | YES      | NULL              | Topic focus description (free text)           |
| eligible_host_casters   | INTEGER[]                | YES      | NULL              | Array of caster IDs for hosts                 |
| eligible_guest_casters  | INTEGER[]                | YES      | NULL              | Array of caster IDs for guests                |
| status                  | VARCHAR(20)              | NO       | 'active'          | Status: active/archived/deleted (DD-F004)     |
| is_public               | BOOLEAN                  | NO       | false             | Public visibility for discovery               |
| is_active               | BOOLEAN                  | NO       | true              | Active status                                 |
| created_date            | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                            |
| archived_at             | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Archive timestamp (DD-F004)                   |
| read_only               | BOOLEAN                  | NO       | false             | Read-only flag for tier downgrade             |
| subscriber_count        | INTEGER                  | NO       | 0                 | Denormalized subscriber count for performance |
| total_play_count        | INTEGER                  | NO       | 0                 | Denormalized total play count across episodes |
| landing_page_eligible   | BOOLEAN                  | NO       | false             | Whether podcast appears on public landing page **[F091]** |

**Indexes**:
- PRIMARY KEY: `pk_podcasts` on (podcast_id)
- INDEX: `idx_podcasts_is_public` on (is_public)
- INDEX: `idx_podcasts_user_id` on (user_id)
- INDEX: `idx_podcasts_read_only` on (read_only) WHERE read_only = TRUE **[F048]**
- INDEX: `idx_podcasts_subscriber_count` on (subscriber_count) WHERE is_public = TRUE **[F083]**
- INDEX: `idx_podcasts_landing_eligible` on (landing_page_eligible) WHERE landing_page_eligible = TRUE **[F091]**

**Constraints**:
- CHECK: `ck_podcasts_status` - status IN ('active', 'archived', 'deleted')
- CHECK: `ck_podcasts_episode_frequency` - episode_frequency IN ('daily', 'weekly', 'weekly_custom', 'monthly', 'manual')
- CHECK: `ck_podcasts_tts_provider` - tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom') **[DD-F007 Phase 3, F085]**

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

**Referenced By**:
- `classification_jobs` (podcast_id)
- `episodes` (podcast_id)
- `podcast_rss_sources` (podcast_id)
- `podcast_topics` (podcast_id)
- `rss_article_classifications` (podcast_id)
- `scheduled_episodes` (podcast_id)

---

#### Table: `casters`
- **Type**: Table
- **Description**: Podcast hosts and guests with voice configurations

**Fields**:
| Field              | Type                     | Nullable | Default           | Description                                              |
|--------------------|--------------------------|----------|-------------------|----------------------------------------------------------|
| caster_id          | INTEGER (PK)             | NO       | auto              | Primary key                                              |
| podcast_id         | INTEGER (FK)             | NO       | auto              | Foreign key                                              |
| caster_name        | VARCHAR(200)             | NO       | -                 | Caster display name                                      |
| caster_bio         | TEXT                     | NO       | -                 | Caster biography (REQUIRED)                              |
| role               | VARCHAR(50)              | NO       | -                 | Role: 'host' or 'guest'                                  |
| personality_traits | JSONB                    | YES      | NULL              | Personality traits (JSON object)                         |
| expertise_areas    | TEXT[]                   | YES      | NULL              | Array of expertise areas                                 |
| voice_provider     | VARCHAR(50)              | NO       | -                 | Voice provider (e.g., 'elevenlabs')                      |
| voice_id           | VARCHAR(200)             | NO       | -                 | Voice ID from provider                                   |
| voice_speed        | INTEGER                  | NO       | 100               | Voice speed (100 = normal)                               |
| voice_pitch        | INTEGER                  | NO       | 100               | Voice pitch (100 = normal)                               |
| language_code      | VARCHAR(10)              | NO       | 'en'              | Language code                                            |
| is_active          | BOOLEAN                  | NO       | true              | Active status                                            |
| created_date       | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                                       |
| caster_ref_id      | INTEGER (FK)             | YES      | NULL              | Optional reference to casters_ref                        |
| profile_pic        | VARCHAR(255)             | YES      | NULL              | Profile picture filename (F105)                          |

**Indexes**:
- PRIMARY KEY: `pk_casters` on (caster_id)
- INDEX: `idx_casters_caster_ref_id` on (caster_ref_id)

**Constraints**:
- CHECK: `ck_casters_ck_caster_role` - role IN ('host', 'guest')

**Foreign Keys**:
- caster_ref_id → casters_ref(caster_ref_id) ON DELETE SET NULL

**Referenced By**:
- `episode_segment_casters` (caster_id)

**Notes**:
- ⚠️ **No podcast_id FK**: Casters are NOT tied to specific podcasts (global caster pool)
- Use `podcasts.eligible_host_casters` and `podcasts.eligible_guest_casters` arrays to link casters to podcasts
- ⚠️ **DD-F004 Updates**: Added caster_ref_id FK for podcast wizard
- ⚠️ **F105 Refactor**: Replaced binary avatar columns with profile_pic filename (stored in frontend/public/assets/caster_pics/)

---

#### Table: `casters_ref`
- **Type**: Table
- **Description**: Master caster templates for podcast wizard (DD-F004)

**Fields**:
| Field                     | Type                     | Nullable | Default           | Description                                              |
|---------------------------|--------------------------|----------|-------------------|----------------------------------------------------------|
| caster_ref_id             | INTEGER (PK)             | NO       | auto              | Primary key                                              |
| content_area_slug         | VARCHAR(50) (FK)         | NO       | -                 | Foreign key to content_areas                             |
| caster_name               | VARCHAR(100)             | NO       | -                 | Display name (e.g., "Alex Thompson")                     |
| caster_bio                | TEXT                     | NO       | -                 | Short biography describing the caster                    |
| personality_traits        | JSONB                    | YES      | NULL              | Personality traits (JSON object)                         |
| expertise_areas           | TEXT[]                   | YES      | NULL              | Array of expertise topics                                |
| voice_filename            | VARCHAR(255)             | NO       | -                 | Voice reference file for TTS                             |
| language_code             | VARCHAR(10)              | NO       | 'en'              | ISO language code (default: 'en')                        |
| profile_pic               | VARCHAR(255)             | YES      | NULL              | Profile picture filename (F105)                          |
| is_active                 | BOOLEAN                  | NO       | true              | Whether caster is available for selection                |
| created_date              | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Creation timestamp                                       |
| updated_date              | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Last update timestamp (auto-updated)                     |

**Indexes**:
- PRIMARY KEY on (caster_ref_id)
- INDEX: `idx_casters_ref_content_area` on (content_area_slug)
- INDEX: `idx_casters_ref_active` on (is_active)
- INDEX: `idx_casters_ref_language` on (language_code)
- UNIQUE: `uq_casters_ref_area_name` on (content_area_slug, caster_name)

**Foreign Keys**:
- content_area_slug → content_areas(slug) ON DELETE CASCADE

**Referenced By**:
- `casters` (caster_ref_id)

**Notes**:
- ⚠️ **DD-F004 Feature**: Caster templates browsable by users during podcast creation wizard
- ⚠️ **Content Area Association**: Each caster is tied to a specific content area to help users find appropriate voices
- ⚠️ **F105 Refactor**: Replaced binary avatar/voice_sample columns with file-based storage
  - `profile_pic`: filename stored in `frontend/public/assets/caster_pics/`
  - Voice samples: accessed via `voice_filename` from `settings.VOICES_DIR`
- Model properties: `has_avatar` and `has_voice_sample` check for profile_pic/voice_filename + file existence
- ⚠️ **Seed Data**: Seeded with default caster templates via `database/seed/002_casters_reference.sql`

---

#### Table: `content_areas`
- **Type**: Table
- **Description**: User-facing content categories for podcast topic selection

**Fields**:
| Field                   | Type                     | Nullable | Default           | Description                                              |
|-------------------------|--------------------------|----------|-------------------|----------------------------------------------------------|
| content_area_id         | INTEGER (PK)             | NO       | auto              | Primary key                                              |
| name                    | VARCHAR(100)             | NO       | -                 | Display name (e.g., "Technology & AI")                   |
| slug                    | VARCHAR(100)             | NO       | -                 | URL-safe identifier (e.g., "technology-ai")              |
| description             | TEXT                     | YES      | NULL              | Description of the content area                          |
| icon_name               | VARCHAR(50)              | YES      | NULL              | Icon identifier for UI (e.g., "cpu", "heart-pulse")      |
| display_order           | INTEGER                  | NO       | 0                 | Sort order for UI display                                |
| is_active               | BOOLEAN                  | NO       | true              | Whether available for selection                          |
| default_cover_filename  | VARCHAR(100)             | YES      | NULL              | Default cover image filename **[F113]**                  |
| created_at              | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                                       |
| updated_at              | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp (auto-updated)                     |

**Indexes**:
- PRIMARY KEY on (content_area_id)
- UNIQUE: on (name)
- UNIQUE: on (slug)

**Relationships**:
- podcasts (M:M via podcast_content_areas junction table)
- rss_sources (M:M via content_area_rss_sources junction table)
- caster_refs (1:M via content_area_slug foreign key)

**Referenced By**:
- `podcast_content_areas` (content_area_id)
- `content_area_rss_sources` (content_area_id)
- `casters_ref` (content_area_slug)

**Notes**:
- ⚠️ **DD-F004 Feature**: Content areas provide user-friendly topic selection in podcast wizard
- ⚠️ **F113 Enhancement**: Added default_cover_filename for content-area-specific default podcast covers
- ⚠️ **Seed Data**: Seeded via `database/seed/002_content_areas.sql` with 11 default content areas

---

#### Table: `podcast_content_areas`
- **Type**: Junction Table
- **Description**: Many-to-many relationship between podcasts and content areas

**Fields**:
| Field                    | Type                     | Nullable | Default | Description                        |
|--------------------------|--------------------------|----------|---------|------------------------------------|
| podcast_content_area_id  | INTEGER (PK)             | NO       | auto    | Primary key                        |
| podcast_id               | INTEGER (FK)             | NO       | -       | Foreign key to podcasts            |
| content_area_id          | INTEGER (FK)             | NO       | -       | Foreign key to content_areas       |
| created_at               | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                 |

**Indexes**:
- PRIMARY KEY on (podcast_content_area_id)
- UNIQUE: `uq_podcast_content_area` on (podcast_id, content_area_id)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- content_area_id → content_areas(content_area_id) ON DELETE CASCADE

---

#### Table: `content_area_rss_sources`
- **Type**: Junction Table
- **Description**: Many-to-many relationship between content areas and RSS sources

**Fields**:
| Field                       | Type                     | Nullable | Default | Description                        |
|-----------------------------|--------------------------|----------|---------|------------------------------------|
| content_area_rss_source_id  | INTEGER (PK)             | NO       | auto    | Primary key                        |
| content_area_id             | INTEGER (FK)             | NO       | -       | Foreign key to content_areas       |
| rss_source_id               | INTEGER (FK)             | NO       | -       | Foreign key to rss_sources         |
| created_at                  | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                 |

**Indexes**:
- PRIMARY KEY on (content_area_rss_source_id)
- UNIQUE: `uq_content_area_rss_source` on (content_area_id, rss_source_id)

**Foreign Keys**:
- content_area_id → content_areas(content_area_id) ON DELETE CASCADE
- rss_source_id → rss_sources(rss_id) ON DELETE CASCADE

---

#### Table: `rss_sources`
- **Type**: Table
- **Description**: RSS feed sources for content ingestion

**Fields**:
| Field                  | Type                     | Nullable | Default           | Description                     |
|------------------------|--------------------------|----------|-------------------|---------------------------------|
| rss_id                 | INTEGER (PK)             | NO       | auto              | Primary key                     |
| rss_name               | VARCHAR(200)             | NO       | -                 | RSS source name                 |
| rss_areas              | TEXT[]                   | YES      | NULL              | Content categories/areas        |
| feed_url               | TEXT                     | NO       | -                 | RSS feed URL                    |
| description            | TEXT                     | YES      | NULL              | RSS source description          |
| category               | VARCHAR(100)             | YES      | NULL              | Primary category (single value) |
| fetch_interval_minutes | INTEGER                  | NO       | 60                | Fetch frequency (minutes)       |
| is_active              | BOOLEAN                  | NO       | true              | Active status                   |
| created_date           | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp              |
| updated_at             | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp           |
| last_fetched_date      | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Last successful fetch timestamp |

**Indexes**:
- PRIMARY KEY: `pk_rss_sources` on (rss_id)
- INDEX: `ix_rss_sources_category` on (category)

**Referenced By**:
- `podcast_rss_sources` (rss_id)
- `rss_articles` (source_id → rss_id)
- `rss_fetch_jobs` (source_id → rss_id)

**Notes**:
- ⚠️ **No podcast_id FK**: RSS sources are NOT directly tied to podcasts
- Use junction table `podcast_rss_sources` to link RSS sources to podcasts (many-to-many)
- **Admin API Field Mapping**: Frontend uses aliased field names (id, name, created_at, last_fetched_at) which map to database columns (rss_id, rss_name, created_date, last_fetched_date) via Pydantic schemas

---

### Junction Tables

#### Table: `podcast_rss_sources`
- **Type**: Junction Table
- **Description**: Links podcasts to RSS sources (many-to-many)

**Fields**:
| Field           | Type         | Nullable | Default | Description                 |
|-----------------|--------------|----------|---------|-----------------------------|
| podcast_rss_id  | INTEGER (PK) | NO       | auto    | Primary key                 |
| podcast_id      | INTEGER (FK) | NO       | -       | Foreign key to podcasts     |
| rss_id          | INTEGER (FK) | NO       | -       | Foreign key to rss_sources  |

**Indexes**:
- PRIMARY KEY: `pk_podcast_rss_sources` on (podcast_rss_id)
- UNIQUE: `uq_podcast_rss` on (podcast_id, rss_id)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- rss_id → rss_sources(rss_id) ON DELETE CASCADE

---

#### Table: `episode_segment_casters`
- **Type**: Junction Table
- **Description**: Links episode segments to casters (many-to-many)

**Fields**:
| Field              | Type         | Nullable | Default | Description                     |
|--------------------|--------------|----------|---------|---------------------------------|
| segment_caster_id  | INTEGER (PK) | NO       | auto    | Primary key                     |
| segment_id         | INTEGER (FK) | NO       | -       | Foreign key to episode_segments |
| caster_id          | INTEGER (FK) | NO       | -       | Foreign key to casters          |

**Indexes**:
- PRIMARY KEY: `pk_episode_segment_casters` on (segment_caster_id)
- UNIQUE: `uq_segment_caster` on (segment_id, caster_id)

**Foreign Keys**:
- segment_id → episode_segments(segment_id) ON DELETE CASCADE
- caster_id → casters(caster_id) ON DELETE CASCADE

---

### Episodes & Audio Tables

#### Table: `episodes`
- **Type**: Table
- **Description**: Podcast episodes with state and metadata

**Fields**:
| Field                  | Type                     | Nullable | Default           | Description                   |
|------------------------|--------------------------|----------|-------------------|-------------------------------|
| episode_id             | INTEGER (PK)             | NO       | auto              | Primary key                   |
| podcast_id             | INTEGER (FK)             | NO       | -                 | Foreign key to podcasts       |
| episode_number         | INTEGER                  | NO       | -                 | Episode number within podcast |
| title                  | VARCHAR(200)             | YES      | NULL              | Episode title                 |
| description            | TEXT                     | YES      | NULL              | Episode description           |
| status                 | VARCHAR(20)              | NO       | 'pending'         | Episode status                |
| script_content         | TEXT                     | YES      | NULL              | Full episode script           |
| audio_file_path        | VARCHAR(500)             | YES      | NULL              | Path to final audio file      |
| audio_duration_seconds | INTEGER                  | YES      | NULL              | Audio duration                |
| audio_file_size_bytes  | BIGINT                   | YES      | NULL              | Audio file size               |
| total_cost_usd         | NUMERIC(10,4)            | NO       | 0.0000            | Total generation cost         |
| created_date           | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp            |
| completed_date         | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Completion timestamp          |
| published_date         | TIMESTAMP WITH TIME ZONE | YES      | NULL              | **[F106]** Scheduled visibility time. Episodes visible when `NOW() >= published_date` or when `NULL` (immediate visibility). For scheduled episodes, set to scheduled launch time. For manual episodes, set to `NOW()` at creation |
| updated_at             | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp         |
| is_active              | BOOLEAN                  | NO       | true              | Soft delete flag (F058)       |
| archived_at            | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Soft delete timestamp (F058)  |
| is_public              | BOOLEAN                  | NO       | false             | **[F025]** Public visibility control. `true` = publicly accessible by all authenticated users, `false` = only owner can access |
| public_published_date  | TIMESTAMP WITH TIME ZONE | YES      | NULL              | **[F025]** Timestamp when episode was first published publicly (renamed from `published_at` for clarity). Set when `is_public` changes from `false` to `true`, reset to `NULL` when unpublished |
| play_count             | INTEGER                  | NO       | 0                 | **[F083]** Denormalized play count for performance |

**Indexes**:
- PRIMARY KEY: `pk_episodes` on (episode_id)
- UNIQUE: `uq_podcast_episode_number` on (podcast_id, episode_number)
- INDEX: `idx_episodes_is_active` on (is_active) -- F058: Efficient filtering of active episodes
- INDEX: `idx_episodes_is_public_public_published_date` on (is_public, public_published_date DESC) WHERE is_public = true -- **[F025]** Partial index for efficient public episode queries (renamed from `idx_episodes_is_public_published_at`)
- INDEX: `idx_episodes_podcast_public` on (podcast_id, is_public, public_published_date DESC) WHERE is_public = true -- **[F025]** Partial index for podcast's public episodes
- INDEX: `idx_episodes_published_date` on (published_date) WHERE published_date IS NOT NULL -- **[F106]** Visibility filtering
- INDEX: `idx_episodes_podcast_published_date` on (podcast_id, published_date DESC NULLS FIRST) WHERE is_active = true -- **[F106]** User episode list queries with visibility
- INDEX: `idx_episodes_play_count` on (play_count DESC) WHERE is_public = true -- **[F083]** For top episodes sorting

**Constraints**:
- CHECK: `ck_episodes_ck_episode_status` - status IN ('pending', 'script_generation', 'audio_generation', 'completed', 'failed', 'generating_content', 'generating_topics', 'writing_script', 'generating_audio', 'processing_audio', 'concatenating_audio')
- CHECK: `check_public_published_date_requires_public` - **[F025]** (is_public = false AND public_published_date IS NULL) OR (is_public = true). Ensures `public_published_date` can only be set when `is_public = true` (renamed from `check_published_at_requires_public`)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

**Referenced By**:
- `episode_articles` (episode_id)
- `episode_publishing_jobs` (episode_id)
- `episode_segments` (episode_id)
- `episode_topics` (episode_id)
- `audio_files` (episode_id)

---

#### Table: `episode_segments`
- **Type**: Table
- **Description**: Individual segments within an episode

**Fields**:
| Field                  | Type                     | Nullable | Default           | Description                       |
|------------------------|--------------------------|----------|-------------------|-----------------------------------|
| segment_id             | INTEGER (PK)             | NO       | auto              | Primary key                       |
| episode_id             | INTEGER (FK)             | NO       | -                 | Foreign key to episodes           |
| segment_order          | INTEGER                  | NO       | -                 | Order within episode              |
| segment_type           | VARCHAR(50)              | NO       | -                 | Segment type                      |
| script_text            | TEXT                     | NO       | -                 | Script text for segment           |
| audio_file_path        | VARCHAR(500)             | YES      | NULL              | Path to segment audio file        |
| audio_duration_seconds | INTEGER                  | YES      | NULL              | Segment audio duration            |
| created_date           | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                |
| job_id                 | VARCHAR(100)             | YES      | NULL              | Audio generation job ID           |
| participating_casters  | INTEGER[]                | YES      | NULL              | Array of caster IDs (deprecated)  |
| status                 | VARCHAR(20)              | NO       | 'pending'         | Segment status                    |
| llm_attempts           | INTEGER                  | NO       | 0                 | Number of LLM generation attempts |
| llm_cost               | NUMERIC(10,4)            | NO       | 0.0000            | LLM generation cost               |
| processing_stage       | VARCHAR(50)              | YES      | 'queued'          | **[DD-14]** Current processing stage |
| progress_percent       | INTEGER                  | YES      | 0                 | **[DD-14]** Progress percentage (0-100) |
| retry_count            | INTEGER                  | YES      | 0                 | **[DD-14]** Number of retry attempts |
| last_updated           | TIMESTAMP                | YES      | now()             | **[DD-14]** Last status update timestamp |
| crossfade_duration_ms  | INTEGER                  | YES      | 500               | **[DD-14]** Crossfade duration in milliseconds |
| error_message          | TEXT                     | YES      | NULL              | **[DD-14]** Error message if failed |

**Indexes**:
- PRIMARY KEY: `pk_episode_segments` on (segment_id)
- UNIQUE: `uq_episode_segment_order` on (episode_id, segment_order)
- **[DD-14]** INDEX: `idx_episode_segments_pending` on (status, episode_id, segment_order) WHERE status = 'pending'
- **[DD-14]** INDEX: `idx_episode_segments_episode_status` on (episode_id, status)

**Constraints**:
- CHECK: `ck_episode_segments_ck_segment_type` - segment_type IN ('intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro')
- CHECK: `ck_episode_segments_ck_segment_status` - status IN ('pending', 'script_generated', 'audio_generating', 'audio_generated', 'failed')
- **[DD-14]** CHECK: `progress_percent_range` - progress_percent >= 0 AND progress_percent <= 100

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE

**Referenced By**:
- `audio_files` (segment_id)
- `audio_generation_jobs` (segment_id)
- `episode_segment_casters` (segment_id)
- `tts_jobs` (segment_id)

**Notes**:
- ⚠️ `participating_casters` is deprecated - use `episode_segment_casters` junction table instead
- **[DD-14]** `processing_stage` values: 'queued', 'vibevoice_generation', 'ffmpeg_processing', 'storage_upload', 'done', 'error'
- **[DD-14]** `retry_count` tracks number of retry attempts for failed segments (max 3)
- **[DD-14]** `crossfade_duration_ms` configurable per segment for episode concatenation

---

#### Table: `episode_status_mappings`
- **Type**: Table
- **Description**: Maps internal episode status values to user-friendly display statuses (F056)

**Fields**:
| Field Name         | Type                     | Nullable | Default | Description                                    |
|--------------------|--------------------------|----------|---------|------------------------------------------------|
| mapping_id         | SERIAL (PK)              | NO       | auto    | Primary key                                    |
| db_status          | VARCHAR(50)              | NO       | -       | Internal database status (from episodes.status)|
| display_status     | VARCHAR(50)              | NO       | -       | User-friendly display status                   |
| description        | TEXT                     | YES      | NULL    | Description of what this status means          |
| icon               | VARCHAR(50)              | YES      | NULL    | Icon identifier for frontend                   |
| color              | VARCHAR(50)              | YES      | NULL    | Color code/name for frontend                   |
| created_date       | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                             |
| updated_date       | TIMESTAMP WITH TIME ZONE | NO       | now()   | Last update timestamp                          |

**Indexes**:
- PRIMARY KEY: `pk_episode_status_mappings` on (mapping_id)
- INDEX: `idx_episode_status_mappings_db_status` on (db_status)
- UNIQUE: `uq_episode_status_mappings_db_status` on (db_status)

**Constraints**:
- UNIQUE: db_status (each internal status has exactly one mapping)

**Referenced By**:
None - used via LEFT JOIN in queries

**Notes**:
- ⚠️ **Reference Table**: Used by frontend to display user-friendly status labels
- ⚠️ **Seed Data**: Populated via F056_seed.sql with 11 status mappings
- Internal statuses come from `episodes.status` CHECK constraint
- Frontend uses display_status, icon, and color for UI presentation

---

#### Table: `audio_files`
- **Type**: Table
- **Description**: Generated audio files for segments and episodes

**Fields**:
| Field                  | Type                     | Nullable | Default           | Description                     |
|------------------------|--------------------------|----------|-------------------|---------------------------------|
| audio_id               | INTEGER (PK)             | NO       | auto              | Primary key                     |
| episode_id             | INTEGER (FK)             | YES      | NULL              | Foreign key to episodes         |
| segment_id             | INTEGER (FK)             | YES      | NULL              | Foreign key to episode_segments |
| file_path              | VARCHAR(500)             | NO       | -                 | Path to audio file              |
| file_size_bytes        | BIGINT                   | YES      | NULL              | File size                       |
| duration_seconds       | INTEGER                  | YES      | NULL              | Audio duration                  |
| format                 | VARCHAR(20)              | NO       | 'mp3'             | Audio format                    |
| sample_rate            | INTEGER                  | YES      | NULL              | Sample rate (Hz)                |
| bit_rate               | INTEGER                  | YES      | NULL              | Bit rate (bps)                  |
| channels               | INTEGER                  | YES      | NULL              | Number of channels              |
| created_date           | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp              |

**Indexes**:
- PRIMARY KEY: `pk_audio_files` on (audio_id)

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE
- segment_id → episode_segments(segment_id) ON DELETE CASCADE

---

#### Table: `audio_generation_jobs`
- **Type**: Table
- **Description**: Tracks audio generation jobs for segments

**Fields**:
| Field          | Type                     | Nullable | Default           | Description                     |
|----------------|--------------------------|----------|-------------------|---------------------------------|
| job_id         | INTEGER (PK)             | NO       | auto              | Primary key                     |
| segment_id     | INTEGER (FK)             | NO       | -                 | Foreign key to episode_segments |
| status         | VARCHAR(20)              | NO       | 'pending'         | Job status                      |
| tts_provider   | VARCHAR(50)              | YES      | NULL              | TTS provider used               |
| voice_id       | VARCHAR(200)             | YES      | NULL              | Voice ID used                   |
| started_at     | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Job start timestamp             |
| completed_at   | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Job completion timestamp        |
| error_message  | TEXT                     | YES      | NULL              | Error message if failed         |
| retry_count    | INTEGER                  | NO       | 0                 | Number of retry attempts        |
| created_date   | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp              |

**Indexes**:
- PRIMARY KEY: `pk_audio_generation_jobs` on (job_id)

**Constraints**:
- CHECK: `ck_audio_generation_jobs_ck_audio_job_status` - status IN ('pending', 'running', 'completed', 'failed')

**Foreign Keys**:
- segment_id → episode_segments(segment_id) ON DELETE CASCADE

---

#### Table: `tts_jobs`
- **Type**: Table
- **Description**: **[DD-16]** Async TTS audio generation jobs with job queue pattern

**Fields**:
| Field                        | Type                     | Nullable | Default           | Description                                    |
|------------------------------|--------------------------|----------|-------------------|------------------------------------------------|
| job_id                       | INTEGER (PK)             | NO       | auto              | Primary key                                    |
| segment_id                   | INTEGER (FK)             | NO       | -                 | Foreign key to episode_segments                |
| sub_segment_id               | INTEGER (FK)             | YES      | NULL              | **[F111]** Foreign key to episode_sub_segments for news article TTS |
| status                       | VARCHAR(50)              | NO       | 'pending'         | Job status (pending/processing/completed/failed) |
| script_text                  | TEXT                     | NO       | -                 | Script text to synthesize                      |
| voice_files                  | JSONB                    | NO       | -                 | Array of voice file configurations             |
| num_speakers                 | INTEGER                  | NO       | 1                 | Number of speakers (1-4)                       |
| language_code                | VARCHAR(10)              | NO       | 'en'              | Language code (ISO 639-1)                      |
| tts_provider                 | VARCHAR(50)              | NO       | 'vibevoice'       | **[F085]** TTS provider to process this job (denormalized from podcast) |
| audio_file_path              | TEXT                     | YES      | NULL              | Path to generated audio file (NULL until completed) |
| audio_duration_seconds       | FLOAT                    | YES      | NULL              | Duration of audio in seconds                   |
| audio_file_size_bytes        | BIGINT                   | YES      | NULL              | File size in bytes                             |
| error_message                | TEXT                     | YES      | NULL              | Error message if failed                        |
| error_details                | JSONB                    | YES      | NULL              | Detailed error information                     |
| retry_count                  | INTEGER                  | NO       | 0                 | Number of retry attempts                       |
| max_retries                  | INTEGER                  | NO       | 3                 | Maximum retry attempts allowed                 |
| progress_percent             | INTEGER                  | NO       | 0                 | **[DD-F007 Phase 2]** Progress tracking (0-100)|
| priority                     | INTEGER                  | NO       | 5                 | **[DD-F007 Phase 2]** Job priority (1=highest, 10=lowest) |
| validation_attempts          | INTEGER                  | NO       | 0                 | **[DD-F007 Phase 2]** Audio validation retry count |
| worker_id                    | VARCHAR(100) (FK)        | YES      | NULL              | **[DD-F007 Phase 2]** Assigned worker ID       |
| submitted_at                 | TIMESTAMP WITH TIME ZONE | NO       | now()             | Job submission timestamp                       |
| started_at                   | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Processing start timestamp                     |
| completed_at                 | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Completion timestamp                           |
| processing_time_seconds      | FLOAT                    | YES      | NULL              | Total processing time                          |
| created_at                   | TIMESTAMP WITH TIME ZONE | NO       | now()             | Record creation timestamp                      |
| updated_at                   | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp                          |

**Indexes**:
- PRIMARY KEY: `pk_tts_jobs` on (job_id)
- INDEX: `idx_tts_jobs_status` on (status) - Query jobs by status
- INDEX: `idx_tts_jobs_segment_id` on (segment_id) - Lookup jobs by segment
- INDEX: `idx_tts_jobs_sub_segment_id` on (sub_segment_id) WHERE sub_segment_id IS NOT NULL **[F111]** - Lookup jobs by sub-segment
- INDEX: `idx_tts_jobs_submitted_at` on (submitted_at) - Time-based queries
- INDEX: `idx_tts_jobs_priority_queue` on (status, priority, submitted_at) WHERE status='pending' **[DD-F007 Phase 2]** - Priority-based job polling
- INDEX: `idx_tts_jobs_provider_status_submitted` on (tts_provider, status, submitted_at) WHERE status='pending' **[F085]** - Provider-based job polling

**Constraints**:
- CHECK: `tts_jobs_status_check` - status IN ('pending', 'processing', 'completed', 'failed')
- CHECK: `tts_jobs_num_speakers_check` - num_speakers >= 1 AND num_speakers <= 4
- CHECK: `tts_jobs_retry_count_check` - retry_count >= 0
- CHECK: `tts_jobs_max_retries_check` - max_retries >= 0
- CHECK: `check_progress_percent` - progress_percent >= 0 AND progress_percent <= 100 **[DD-F007 Phase 2]**
- CHECK: `check_priority` - priority >= 1 AND priority <= 10 **[DD-F007 Phase 2]**
- CHECK: `ck_tts_jobs_provider` - tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom') **[F085]**

**Foreign Keys**:
- segment_id → episode_segments(segment_id) ON DELETE CASCADE
- sub_segment_id → episode_sub_segments(sub_segment_id) ON DELETE CASCADE **[F111]**
- worker_id → tts_workers(worker_id) ON DELETE SET NULL **[DD-F007 Phase 2]**

**Triggers**:
- `update_tts_jobs_updated_at` - Auto-update updated_at timestamp on UPDATE

**Status State Machine**:
```
pending → processing → completed
                    ↘ failed (with retry_count < max_retries) → pending (retry)
                    ↘ failed (with retry_count >= max_retries) → failed (terminal)
```

**Notes**:
- **[DD-16]** Implements async job pattern for TTS audio generation
- Worker submits job → receives job_id → polls for completion → retrieves audio_file_path
- TTS service processes jobs from queue: pending → processing → completed/failed
- Failed jobs can be retried up to max_retries times
- Audio files written to shared storage (/output directory or MinIO)
- Replaces synchronous HTTP blocking pattern (30-90s connections)
- Job lifecycle fully tracked with timestamps and metrics
- **[DD-F007 Phase 2]** Priority queue enables urgent jobs to jump ahead of background jobs
- **[DD-F007 Phase 2]** Validation retry mechanism with validation_attempts tracking
- **[F111]** Optional sub_segment_id enables parallel TTS processing for news article sub-segments

---

#### Table: `episode_sub_segments`
- **Type**: Table
- **Description**: **[F111]** Sub-segments for parallel TTS processing of news segments

**Fields**:
| Field                  | Type                     | Nullable | Default           | Description                                              |
|------------------------|--------------------------|----------|-------------------|----------------------------------------------------------|
| sub_segment_id         | INTEGER (PK)             | NO       | auto              | Primary key                                              |
| segment_id             | INTEGER (FK)             | NO       | -                 | Foreign key to parent episode_segment                    |
| sub_segment_order      | INTEGER                  | NO       | -                 | Order within parent segment (0, 1, 2...)                 |
| sub_segment_type       | VARCHAR(50)              | NO       | -                 | Type: news_intro, article, article_transition, news_outro|
| script_text            | TEXT                     | NO       | -                 | Script text for this sub-segment                         |
| article_id             | INTEGER (FK)             | YES      | NULL              | Reference to source article (for article type)           |
| audio_file_path        | VARCHAR(500)             | YES      | NULL              | Path to generated audio file                             |
| audio_duration_seconds | FLOAT                    | YES      | NULL              | Audio duration in seconds                                |
| status                 | VARCHAR(20)              | NO       | 'pending'         | Status: pending, audio_generating, audio_generated, failed|
| error_message          | TEXT                     | YES      | NULL              | Error message if failed                                  |
| created_at             | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                                       |
| updated_at             | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp                                    |

**Indexes**:
- PRIMARY KEY: on (sub_segment_id)
- INDEX: `idx_sub_segments_segment_id` on (segment_id) - Lookup sub-segments by parent
- INDEX: `idx_sub_segments_status` on (status) - Query by status
- INDEX: `idx_sub_segments_article_id` on (article_id) - Lookup by source article
- UNIQUE: `uq_sub_segment_order` on (segment_id, sub_segment_order) - No duplicate orders per segment

**Constraints**:
- CHECK: `ck_sub_segment_type` - sub_segment_type IN ('news_intro', 'article', 'article_transition', 'news_outro')
- CHECK: `ck_sub_segment_status` - status IN ('pending', 'audio_generating', 'audio_generated', 'failed')

**Foreign Keys**:
- segment_id → episode_segments(segment_id) ON DELETE CASCADE
- article_id → rss_articles(article_id) ON DELETE SET NULL

**Referenced By**:
- `tts_jobs` (sub_segment_id)

**Triggers**:
- `trg_update_sub_segments_updated_at` - Auto-update updated_at timestamp on UPDATE

**Notes**:
- **[F111]** Enables parallel TTS processing for news segments by splitting into sub-segments
- Each news article becomes a separate sub-segment with its own TTS job
- Sub-segments are processed concurrently using asyncio.gather()
- After all sub-segments complete, audio is concatenated via FFmpeg
- Sub-segment types:
  - `news_intro`: Opening of the news segment
  - `article`: Individual news article content (has article_id FK)
  - `article_transition`: Brief transition between articles
  - `news_outro`: Closing of the news segment
- Feature flag controlled via podforger_config (module='parallel_tts', key='enabled')

---

#### Table: `tts_workers`
- **Type**: Table
- **Description**: **[DD-F007 Phase 2]** TTS worker registration and health monitoring

**Fields**:
| Field                  | Type                     | Nullable | Default           | Description                                |
|------------------------|--------------------------|----------|-------------------|--------------------------------------------|
| worker_id              | VARCHAR(100) (PK)        | NO       | -                 | Unique worker identifier                   |
| status                 | VARCHAR(50)              | NO       | 'idle'            | Worker status (idle/processing/offline/error) |
| current_job_id         | INTEGER (FK)             | YES      | NULL              | Currently processing job ID                |
| last_heartbeat         | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last heartbeat timestamp                   |
| gpu_memory_used_mb     | INTEGER                  | YES      | NULL              | GPU memory used in MB                      |
| gpu_memory_total_mb    | INTEGER                  | YES      | NULL              | Total GPU memory in MB                     |
| jobs_completed         | INTEGER                  | NO       | 0                 | Total completed jobs                       |
| jobs_failed            | INTEGER                  | NO       | 0                 | Total failed jobs                          |
| registered_at          | TIMESTAMP WITH TIME ZONE | NO       | now()             | Worker registration timestamp              |
| updated_at             | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp                      |

**Indexes**:
- PRIMARY KEY: `pk_tts_workers` on (worker_id)
- INDEX: `idx_tts_workers_status_heartbeat` on (status, last_heartbeat) - Worker health monitoring

**Constraints**:
- CHECK: `check_worker_status` - status IN ('idle', 'processing', 'offline', 'error')

**Foreign Keys**:
- current_job_id → tts_jobs(job_id) ON DELETE SET NULL

**Referenced By**:
- `tts_jobs` (worker_id)

**Worker Status States**:
```
idle → processing → idle
idle → error → idle (after restart)
idle/processing/error → offline (on shutdown or heartbeat timeout)
```

**Notes**:
- **[DD-F007 Phase 2]** Enables distributed TTS worker management
- Workers send heartbeat every 30 seconds to update last_heartbeat
- Workers with last_heartbeat > 2 minutes ago are considered offline
- GPU metrics tracked for resource monitoring and stuck worker detection
- Performance statistics (jobs_completed, jobs_failed) enable worker health analysis
- Worker registration happens on startup with status='idle'
- Worker sets status='processing' when claiming a job, back to 'idle' when done
- Supports horizontal scaling: multiple workers can process jobs concurrently

---

### RSS & Content Tables

#### Table: `rss_articles`
- **Type**: Table
- **Description**: Articles fetched from RSS sources

**Fields**:
| Field          | Type                     | Nullable | Default           | Description                 |
|----------------|--------------------------|----------|-------------------|-----------------------------|
| article_id     | INTEGER (PK)             | NO       | auto              | Primary key                 |
| source_id      | INTEGER (FK)             | NO       | -                 | Foreign key to rss_sources  |
| title          | TEXT                     | NO       | -                 | Article title               |
| url            | TEXT                     | NO       | -                 | Article URL                 |
| summary        | TEXT                     | YES      | NULL              | Article summary (from RSS)  |
| description    | TEXT                     | YES      | NULL              | Article description         |
| content        | TEXT                     | YES      | NULL              | Full article content        |
| author         | VARCHAR(200)             | YES      | NULL              | Article author              |
| published_date | TIMESTAMP WITH TIME ZONE | NO       | -                 | Article publication date    |
| fetched_date   | TIMESTAMP WITH TIME ZONE | NO       | now()             | Fetch timestamp             |

**Indexes**:
- PRIMARY KEY: `pk_rss_articles` on (article_id)
- UNIQUE: `uq_rss_article_source_url` on (source_id, url)

**Foreign Keys**:
- source_id → rss_sources(rss_id) ON DELETE CASCADE

**Referenced By**:
- `episode_articles` (article_id)
- `rss_article_classifications` (article_id)

---

#### Table: `rss_fetch_jobs`
- **Type**: Table
- **Description**: Tracks RSS feed fetch jobs

**Fields**:
| Field              | Type                     | Nullable | Default           | Description                  |
|--------------------|--------------------------|----------|-------------------|------------------------------|
| job_id             | INTEGER (PK)             | NO       | auto              | Primary key                  |
| source_id          | INTEGER (FK)             | YES      | NULL              | Foreign key to rss_sources   |
| status             | VARCHAR(20)              | NO       | -                 | Job status                   |
| started_at         | TIMESTAMP WITH TIME ZONE | NO       | -                 | Job start timestamp          |
| completed_at       | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Job completion timestamp     |
| articles_fetched   | INTEGER                  | NO       | 0                 | Number of articles fetched   |
| articles_new       | INTEGER                  | NO       | 0                 | Number of new articles       |
| articles_duplicate | INTEGER                  | NO       | 0                 | Number of duplicate articles |
| articles_error     | INTEGER                  | NO       | 0                 | Number of articles with errors |
| error_message      | TEXT                     | YES      | NULL              | Error message if failed      |

**Indexes**:
- PRIMARY KEY: `pk_rss_fetch_jobs` on (job_id)

**Constraints**:
- CHECK: `ck_rss_fetch_jobs_ck_fetch_job_status` - status IN ('pending', 'running', 'completed', 'failed')

**Foreign Keys**:
- source_id → rss_sources(rss_id) ON DELETE SET NULL

---

#### Table: `rss_article_classifications`
- **Type**: Table
- **Description**: LLM-based article relevance classifications

**Fields**:
| Field                | Type                     | Nullable | Default           | Description                      |
|----------------------|--------------------------|----------|-------------------|----------------------------------|
| classification_id    | INTEGER (PK)             | NO       | auto              | Primary key                      |
| article_id           | INTEGER (FK)             | NO       | -                 | Foreign key to rss_articles      |
| podcast_id           | INTEGER (FK)             | NO       | -                 | Foreign key to podcasts          |
| llm_config_id        | INTEGER (FK)             | YES      | NULL              | Foreign key to llm_configurations |
| is_relevant          | BOOLEAN                  | NO       | -                 | Relevance classification result  |
| confidence_score     | INTEGER                  | YES      | NULL              | Confidence score (0-100)         |
| classification_reason | TEXT                    | YES      | NULL              | LLM reasoning for classification |
| input_tokens         | INTEGER                  | YES      | NULL              | Number of input tokens used      |
| output_tokens        | INTEGER                  | YES      | NULL              | Number of output tokens used     |
| cost_usd             | NUMERIC(10,4)            | YES      | NULL              | Classification cost              |
| classified_date      | TIMESTAMP WITH TIME ZONE | NO       | now()             | Classification timestamp         |
| article_summary      | TEXT                     | YES      | NULL              | F103: LLM-generated summary tailored to podcast context |

**Indexes**:
- PRIMARY KEY: `pk_rss_article_classifications` on (classification_id)
- UNIQUE: `uq_article_podcast_classification` on (article_id, podcast_id)
- PARTIAL: `idx_rss_article_classifications_has_summary` on (podcast_id, article_id) WHERE article_summary IS NOT NULL

**Foreign Keys**:
- article_id → rss_articles(article_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- llm_config_id → llm_configurations(llm_config_id) ON DELETE SET NULL

---

#### Table: `episode_articles`
- **Type**: Junction Table
- **Description**: Links episodes to articles used in generation

**Fields**:
| Field              | Type                     | Nullable | Default           | Description                    |
|--------------------|--------------------------|----------|-------------------|--------------------------------|
| episode_article_id | INTEGER (PK)             | NO       | auto              | Primary key                    |
| episode_id         | INTEGER (FK)             | NO       | -                 | Foreign key to episodes        |
| article_id         | INTEGER (FK)             | NO       | -                 | Foreign key to rss_articles    |
| used_in_segment    | VARCHAR(50)              | YES      | NULL              | Segment where article was used |
| assigned_date      | TIMESTAMP WITH TIME ZONE | NO       | now()             | Assignment timestamp           |
| presentation_order | INTEGER                  | YES      | NULL              | **[F104]** Order in news segment (1-based) |

**Indexes**:
- PRIMARY KEY: `pk_episode_articles` on (episode_article_id)
- UNIQUE: `uq_episode_article` on (episode_id, article_id)
- PARTIAL INDEX: `idx_episode_articles_presentation_order` on (episode_id, presentation_order) WHERE presentation_order IS NOT NULL **[F104]**

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE
- article_id → rss_articles(article_id) ON DELETE CASCADE

**Notes**:
- ⚠️ **F104 Feature**: `presentation_order` tracks the order articles are presented in news segments. NULL for articles not in news segments or legacy episodes.

---

### LLM & Classification Tables

#### Table: `llm_configurations`
- **Type**: Table
- **Description**: LLM provider configurations for different use cases

**Fields**:
| Field                     | Type                     | Nullable | Default | Description                          |
|---------------------------|--------------------------|----------|---------|--------------------------------------|
| llm_config_id             | INTEGER (PK)             | NO       | auto    | Primary key                          |
| config_name               | VARCHAR(200)             | NO       | -       | Configuration name (unique)          |
| provider_name             | VARCHAR(50)              | NO       | -       | Provider: 'ollama', 'openai', 'anthropic' |
| model_name                | VARCHAR(200)             | NO       | -       | Model name                           |
| usage_context             | VARCHAR(50)              | YES      | NULL    | Usage context                        |
| temperature               | DOUBLE PRECISION         | YES      | NULL    | Temperature parameter                |
| max_tokens                | INTEGER                  | YES      | NULL    | Max tokens parameter                 |
| top_p                     | DOUBLE PRECISION         | YES      | NULL    | Top-p parameter                      |
| cost_per_1k_input_tokens  | DOUBLE PRECISION         | NO       | 0.0     | Cost per 1K input tokens (USD)       |
| cost_per_1k_output_tokens | DOUBLE PRECISION         | NO       | 0.0     | Cost per 1K output tokens (USD)      |
| priority                  | INTEGER                  | NO       | 0       | Priority (higher = preferred)        |
| is_active                 | BOOLEAN                  | NO       | true    | Active status                        |
| created_date              | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                   |

**Indexes**:
- PRIMARY KEY: `pk_llm_configurations` on (llm_config_id)
- UNIQUE: `uq_llm_configurations_config_name` on (config_name)

**Constraints**:
- CHECK: `ck_llm_configurations_ck_llm_provider` - provider_name IN ('ollama', 'openai', 'anthropic')
- CHECK: `ck_llm_configurations_ck_llm_usage_context` - usage_context IS NULL OR usage_context IN ('classification', 'topic_generation', 'script_generation', 'topic_research')

**Referenced By**:
- `classification_jobs` (llm_config_id)
- `llm_usage_logs` (llm_config_id)
- `prompt_templates` (suggested_llm_config_id)
- `rss_article_classifications` (llm_config_id)
- `topic_research_jobs` (llm_config_id)

---

#### Table: `llm_usage_logs`
- **Type**: Table
- **Description**: Detailed logs of LLM API usage for cost tracking

**Fields**:
| Field         | Type                     | Nullable | Default | Description                       |
|---------------|--------------------------|----------|---------|-----------------------------------|
| log_id        | INTEGER (PK)             | NO       | auto    | Primary key                       |
| llm_config_id | INTEGER (FK)             | YES      | NULL    | Foreign key to llm_configurations |
| operation_type | VARCHAR(100)            | NO       | -       | Operation type                    |
| model_used    | VARCHAR(200)             | NO       | -       | Model name used                   |
| provider      | VARCHAR(50)              | NO       | -       | Provider name                     |
| input_tokens  | INTEGER                  | NO       | -       | Number of input tokens            |
| output_tokens | INTEGER                  | NO       | -       | Number of output tokens           |
| total_tokens  | INTEGER                  | NO       | -       | Total tokens used                 |
| cost_usd      | NUMERIC(10,4)            | NO       | -       | Cost in USD                       |
| latency_ms    | INTEGER                  | YES      | NULL    | API latency (milliseconds)        |
| request_id    | VARCHAR(100)             | YES      | NULL    | Request ID from provider          |
| user_id       | INTEGER (FK)             | YES      | NULL    | Foreign key to users              |
| created_date  | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                |

**Indexes**:
- PRIMARY KEY: `pk_llm_usage_logs` on (log_id)

**Foreign Keys**:
- llm_config_id → llm_configurations(llm_config_id) ON DELETE SET NULL
- user_id → users(user_id) ON DELETE SET NULL

---

#### Table: `classification_jobs`
- **Type**: Table
- **Description**: Batch classification jobs for articles

**Fields**:
| Field                       | Type                     | Nullable | Default   | Description                       |
|-----------------------------|--------------------------|----------|-----------|-----------------------------------|
| job_id                      | INTEGER (PK)             | NO       | auto      | Primary key                       |
| podcast_id                  | INTEGER (FK)             | NO       | -         | Foreign key to podcasts           |
| llm_config_id               | INTEGER (FK)             | YES      | NULL      | Foreign key to llm_configurations |
| job_type                    | VARCHAR(50)              | NO       | -         | Job type                          |
| status                      | VARCHAR(20)              | NO       | -         | Job status                        |
| total_articles              | INTEGER                  | NO       | 0         | Total articles to classify        |
| articles_processed          | INTEGER                  | NO       | 0         | Articles processed                |
| articles_classified_relevant | INTEGER                 | NO       | 0         | Articles classified as relevant   |
| articles_failed             | INTEGER                  | NO       | 0         | Failed classifications            |
| started_at                  | TIMESTAMP WITH TIME ZONE | YES      | NULL      | Job start timestamp               |
| completed_at                | TIMESTAMP WITH TIME ZONE | YES      | NULL      | Job completion timestamp          |
| error_message               | TEXT                     | YES      | NULL      | Error message if failed           |

**Indexes**:
- PRIMARY KEY: `pk_classification_jobs` on (job_id)

**Constraints**:
- CHECK: `ck_classification_jobs_ck_classification_job_type` - job_type IN ('scheduled', 'manual', 'backfill')
- CHECK: `ck_classification_jobs_ck_classification_job_status` - status IN ('pending', 'running', 'completed', 'failed')

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- llm_config_id → llm_configurations(llm_config_id) ON DELETE SET NULL

---

#### Table: `prompt_templates`
- **Type**: Table
- **Description**: Reusable prompt templates for LLM operations

**Fields**:
| Field                  | Type                     | Nullable | Default           | Description                        |
|------------------------|--------------------------|----------|-------------------|------------------------------------|
| template_id            | INTEGER (PK)             | NO       | auto              | Primary key                        |
| template_name          | VARCHAR(200)             | NO       | -                 | Template name (unique)             |
| template_type          | VARCHAR(100)             | NO       | -                 | Template type                      |
| description            | TEXT                     | YES      | NULL              | Template description               |
| system_prompt          | TEXT                     | YES      | NULL              | System prompt text                 |
| user_prompt_template   | TEXT                     | NO       | -                 | User prompt template with variables |
| variables              | JSON                     | YES      | NULL              | Template variables definition      |
| suggested_llm_config_id | INTEGER (FK)            | YES      | NULL              | Suggested LLM configuration        |
| version                | INTEGER                  | NO       | 1                 | Template version                   |
| is_active              | INTEGER                  | NO       | 1                 | Active status (0/1)                |
| created_date           | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                 |
| updated_date           | TIMESTAMP WITH TIME ZONE | NO       | now()             | Last update timestamp              |

**Indexes**:
- PRIMARY KEY: `pk_prompt_templates` on (template_id)
- UNIQUE: `uq_prompt_templates_template_name` on (template_name)

**Foreign Keys**:
- suggested_llm_config_id → llm_configurations(llm_config_id) ON DELETE SET NULL

---

### Topics & Research Tables

#### Table: `topics`
- **Type**: Table
- **Description**: Podcast-scoped topics for episode generation. Topics can be created manually by users or automatically discovered by LLM from classified articles. Manual topics have priority in episode selection.

**Fields**:
| Field                | Type                     | Nullable | Default  | Description                                    |
|----------------------|--------------------------|----------|----------|------------------------------------------------|
| topic_id             | INTEGER (PK)             | NO       | auto     | Primary key                                    |
| podcast_id           | INTEGER (FK)             | NO       | -        | Foreign key to podcasts (CASCADE)              |
| used_in_episode_id   | INTEGER (FK)             | YES      | NULL     | Foreign key to episodes (SET NULL)             |
| topic_title          | VARCHAR(300)             | NO       | -        | Topic title                                    |
| topic_description    | TEXT                     | YES      | NULL     | Topic description                              |
| relevance_score      | INTEGER                  | YES      | NULL     | Relevance score (0-100)                        |
| topic_source         | VARCHAR(20)              | NO       | 'llm'    | Topic source: 'manual', 'llm', 'search'        |
| is_used              | BOOLEAN                  | NO       | false    | Whether topic has been used in an episode      |
| status               | VARCHAR(20)              | NO       | 'active' | Status: 'active', 'used', 'archived'           |
| source_article_count | INTEGER                  | NO       | 0        | Number of source articles                      |
| created_date         | TIMESTAMP WITH TIME ZONE | NO       | now()    | Creation timestamp                             |

**Indexes**:
- PRIMARY KEY: `pk_topics` on (topic_id)
- INDEX: `ix_topics_podcast_id` on (podcast_id)
- INDEX: `ix_topics_status` on (status)
- INDEX: `ix_topics_topic_source` on (topic_source)

**Constraints**:
- CHECK: `ck_topics_topic_source` - topic_source IN ('manual', 'llm', 'search')
- CHECK: `ck_topics_status` - status IN ('active', 'used', 'archived')

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- used_in_episode_id → episodes(episode_id) ON DELETE SET NULL

**Referenced By**:
- `episode_topics` (topic_id)
- `topic_research_jobs` (topic_id)
- `topic_search_results` (topic_id)

---

#### Table: `episode_topics`
- **Type**: Junction Table
- **Description**: Links episodes to topics

**Fields**:
| Field           | Type                     | Nullable | Default | Description                |
|-----------------|--------------------------|----------|---------|----------------------------|
| episode_topic_id | INTEGER (PK)            | NO       | auto    | Primary key                |
| episode_id      | INTEGER (FK)             | NO       | -       | Foreign key to episodes    |
| topic_id        | INTEGER (FK)             | NO       | -       | Foreign key to topics      |
| topic_order     | INTEGER                  | YES      | NULL    | Topic order in episode     |
| assigned_date   | TIMESTAMP WITH TIME ZONE | NO       | now()   | Assignment timestamp       |

**Indexes**:
- PRIMARY KEY: `pk_episode_topics` on (episode_topic_id)
- UNIQUE: `uq_episode_topic` on (episode_id, topic_id)

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE
- topic_id → topics(topic_id) ON DELETE CASCADE

---

#### Table: `topic_research_jobs`
- **Type**: Table
- **Description**: Tracks topic research jobs using external APIs (e.g., Tavily)

**Fields**:
| Field                   | Type                     | Nullable | Default | Description                        |
|-------------------------|--------------------------|----------|---------|------------------------------------|
| job_id                  | INTEGER (PK)             | NO       | auto    | Primary key                        |
| topic_id                | INTEGER (FK)             | NO       | -       | Foreign key to topics              |
| llm_config_id           | INTEGER (FK)             | YES      | NULL    | Foreign key to llm_configurations  |
| status                  | VARCHAR(20)              | NO       | -       | Job status                         |
| search_queries_generated | INTEGER                 | NO       | 0       | Number of search queries generated |
| search_results_fetched  | INTEGER                  | NO       | 0       | Number of search results fetched   |
| research_summary        | TEXT                     | YES      | NULL    | Research summary                   |
| started_at              | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Job start timestamp                |
| completed_at            | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Job completion timestamp           |
| error_message           | TEXT                     | YES      | NULL    | Error message if failed            |

**Indexes**:
- PRIMARY KEY: `pk_topic_research_jobs` on (job_id)

**Foreign Keys**:
- topic_id → topics(topic_id) ON DELETE CASCADE
- llm_config_id → llm_configurations(llm_config_id) ON DELETE SET NULL

---

#### Table: `topic_search_results`
- **Type**: Table
- **Description**: Search results from topic research (Tavily integration F086)

**Fields**:
| Field           | Type                     | Nullable | Default  | Description                       |
|-----------------|--------------------------|----------|----------|-----------------------------------|
| result_id       | INTEGER (PK)             | NO       | auto     | Primary key                       |
| topic_id        | INTEGER (FK)             | NO       | -        | Foreign key to topics             |
| search_query    | VARCHAR(500)             | NO       | -        | Search query used                 |
| search_provider | VARCHAR(50)              | NO       | 'tavily' | Search provider (tavily, etc.)    |
| result_title    | VARCHAR(500)             | NO       | -        | Result title                      |
| result_url      | TEXT                     | NO       | -        | Result URL                        |
| result_snippet  | TEXT                     | YES      | NULL     | Result snippet from search API    |
| result_content  | TEXT                     | YES      | NULL     | Full extracted page content       |
| result_summary  | TEXT                     | YES      | NULL     | LLM-generated summary for scripts |
| relevance_score | INTEGER                  | YES      | NULL     | Relevance score (0-100)           |
| position        | INTEGER                  | YES      | NULL     | Position in search results        |
| fetched_date    | TIMESTAMP WITH TIME ZONE | NO       | now()    | Fetch timestamp                   |

**Indexes**:
- PRIMARY KEY: `pk_topic_search_results` on (result_id)
- INDEX: `idx_topic_search_results_topic_id` on (topic_id)

**Foreign Keys**:
- topic_id → topics(topic_id) ON DELETE CASCADE

---

### Configuration Tables

#### Table: `podforger_config`
- **Type**: Table
- **Description**: System-wide configuration settings for podcast wizard (DD-F004)

**Fields**:
| Field        | Type                     | Nullable | Default           | Description                                      |
|--------------|--------------------------|----------|-------------------|--------------------------------------------------|
| config_id    | INTEGER (PK)             | NO       | auto              | Primary key                                      |
| module       | VARCHAR(50)              | NO       | -                 | Configuration module (e.g., 'global', 'wizard')  |
| config_key   | VARCHAR(100)             | NO       | -                 | Configuration key                                |
| config_value | TEXT                     | NO       | -                 | Configuration value (stored as text)             |
| value_type   | VARCHAR(20)              | NO       | 'string'          | Type: 'string', 'integer', 'float', 'boolean', 'json' |
| description  | TEXT                     | YES      | NULL              | Human-readable description of config             |
| is_editable  | BOOLEAN                  | NO       | true              | Whether config can be edited via UI              |
| created_date | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Creation timestamp                               |
| updated_date | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Last update timestamp (auto-updated)             |

**Indexes**:
- PRIMARY KEY on (config_id)
- INDEX: `idx_podforger_config_module` on (module)
- INDEX: `idx_podforger_config_key` on (config_key)
- UNIQUE: `uq_podforger_config_module_key` on (module, config_key)

**Constraints**:
- CHECK: `ck_podforger_config_value_type` - value_type IN ('string', 'integer', 'float', 'boolean', 'json')

**Seed Data** (23 entries):
| Module  | Key                              | Value | Type    | Description                                           |
|---------|----------------------------------|-------|---------|-------------------------------------------------------|
| global  | episode_launch_minutes_before    | 30    | integer | Minutes to launch episode generation before scheduled |
| global  | max_cover_image_size_mb          | 4     | integer | Maximum cover image upload size in MB                 |
| global  | max_avatar_size_mb               | 2     | integer | Maximum caster avatar upload size in MB               |
| global  | max_voice_sample_size_mb         | 5     | integer | Maximum voice sample upload size in MB                |
| global  | supported_image_types            | JSON  | json    | Supported cover image MIME types                      |
| global  | supported_audio_types            | JSON  | json    | Supported voice sample MIME types                     |
| wizard  | default_segment_overhead_minutes | 3     | integer | Default fixed overhead for transitions                |
| email_verification | email_verification_rate_limit_per_day | 5 | integer | Maximum verification emails per user per day (F021) |
| email_verification | email_verification_rate_limit_window_hours | 24 | integer | Time window for rate limiting in hours (F021) |
| email_verification | email_change_rate_limit_per_week | 3 | integer | Maximum email change requests per user per week (F021) |
| email_verification | email_verification_token_expiry_hours | 24 | integer | Verification token expiration in hours (F021) |
| email_verification | email_change_request_expiry_hours | 48 | integer | Email change request expiration in hours (F021) |
| email_verification | email_verification_events_retention_days | 90 | integer | Days to retain verification events for audit (F021) |
| email_verification | email_change_requests_retention_days | 180 | integer | Days to retain completed/cancelled requests (F021) |
| email_verification | email_verification_max_failures_before_lockout | 5 | integer | Max failed verifications before account review (F021) |
| classification | default_classification_limit | 50 | integer | Default articles to classify per batch (F088) |
| classification | min_relevant_articles_for_news | 3 | integer | Minimum relevant articles for news segment (F088) |
| classification | classification_timeout_seconds | 120 | integer | Timeout for classification batch in seconds (F088) |
| news    | news_article_duration            | 90    | integer | Duration in seconds for each news article (F104)      |
| news    | news_intro_duration              | 30    | integer | Duration in seconds for news intro (F104)             |
| news    | news_outro_duration              | 20    | integer | Duration in seconds for news outro (F104)             |
| news    | news_intro_preview_count         | 5     | integer | Number of articles to preview in intro (F104)         |
| news    | news_transition_styles           | JSON  | json    | Available transition styles for variety (F104)        |

**Notes**:
- ⚠️ **DD-F004 Feature**: Configuration storage for podcast wizard
- ⚠️ **Type Conversion**: Model property `typed_value` converts `config_value` to proper Python type based on `value_type`
- Example: `config_value="30"` + `value_type="integer"` → `typed_value=30`
- Used by ConfigService with caching for performance

---

### Authentication & User Management Tables

#### Table: `users`
- **Type**: Table
- **Description**: User accounts for authentication

**Fields**:
| Field                | Type                     | Nullable | Default | Description                         |
|----------------------|--------------------------|----------|---------|-------------------------------------|
| user_id              | INTEGER (PK)             | NO       | auto    | Primary key                         |
| email                | VARCHAR(255)             | NO       | -       | User email (unique)                 |
| hashed_password      | VARCHAR(255)             | YES      | NULL    | Hashed password (NULL for OAuth-only users) **[F070]** |
| google_id            | VARCHAR(255)             | YES      | NULL    | Google OAuth subject ID (unique) **[F070]** |
| first_name           | VARCHAR(100)             | YES      | NULL    | User first name                     |
| last_name            | VARCHAR(100)             | YES      | NULL    | User last name                      |
| role                 | VARCHAR(20)              | NO       | 'user'  | User role                           |
| is_active            | BOOLEAN                  | NO       | true    | Active status                       |
| is_verified          | BOOLEAN                  | NO       | false   | Email verification status           |
| verification_token   | VARCHAR(255)             | YES      | NULL    | Email verification token            |
| reset_token          | VARCHAR(255)             | YES      | NULL    | Password reset token (DEPRECATED - use password_reset_tokens) |
| reset_token_exp      | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Reset token expiration (DEPRECATED) |
| timezone             | VARCHAR(50)              | NO       | 'UTC'   | User timezone (IANA format)         |
| country              | CHAR(2)                  | YES      | NULL    | Country code (ISO 3166-1 alpha-2)   |
| preferred_language   | VARCHAR(10)              | NO       | 'en'    | Language code (ISO 639-1)           |
| avatar_data          | BYTEA                    | YES      | NULL    | Avatar image binary data            |
| avatar_mime_type     | VARCHAR(50)              | YES      | NULL    | Avatar MIME type                    |
| avatar_updated_date  | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Avatar last update timestamp        |
| last_login           | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Last login timestamp                |
| created_date         | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                  |
| updated_date         | TIMESTAMP WITH TIME ZONE | NO       | now()   | Last update timestamp               |
| status               | ENUM(user_status)        | NO       | 'active'| Account status (active/deleted/suspended) **[F092]** |
| deleted_at           | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Soft deletion timestamp **[F092]**  |

**Indexes**:
- PRIMARY KEY: `pk_users` on (user_id)
- UNIQUE INDEX: `ix_users_email` on (email)
- UNIQUE INDEX: `ix_users_google_id` on (google_id) WHERE google_id IS NOT NULL **[F070]**
- INDEX: `ix_users_status` on (status) **[F092]**
- INDEX: `ix_users_deleted_at` on (deleted_at) WHERE deleted_at IS NOT NULL **[F092]**

**Constraints**:
- CHECK: `ck_users_ck_user_email_format` - email LIKE '%_@_%.__%'
- CHECK: `ck_users_ck_user_role` - role IN ('user', 'admin')
- ENUM: `user_status` - ('active', 'deleted', 'suspended') **[F092]**

**Referenced By**:
- `audit_logs` (user_id)
- `llm_usage_logs` (user_id)
- `password_reset_tokens` (user_id) **[F070]**
- `security_incidents` (user_id, resolved_by)
- `user_api_keys` (user_id)
- `user_preferences` (user_id)
- `user_roles` (user_id, granted_by)
- `user_sessions` (user_id)

---

#### Table: `user_preferences`
- **Type**: Table
- **Description**: User preferences for theme, timezone, and email notifications

**Fields**:
| Field                        | Type                     | Nullable | Default  | Description                              |
|------------------------------|--------------------------|----------|----------|------------------------------------------|
| preference_id                | INTEGER (PK)             | NO       | auto     | Primary key                              |
| user_id                      | INTEGER (FK)             | NO       | -        | Foreign key to users (unique)            |
| theme                        | VARCHAR(20)              | NO       | 'system' | Theme preference (light/dark/system)     |
| timezone                     | VARCHAR(50)              | NO       | 'UTC'    | **[DD-F060]** User timezone (e.g., 'America/New_York') |
| email_on_episode_complete    | BOOLEAN                  | NO       | true     | Email when episode generation completes  |
| email_on_episode_error       | BOOLEAN                  | NO       | true     | Email when episode generation fails      |
| email_on_podcast_invite      | BOOLEAN                  | NO       | true     | Email when invited to podcast            |
| email_weekly_digest          | BOOLEAN                  | NO       | false    | Weekly activity summary email            |
| email_marketing              | BOOLEAN                  | NO       | false    | Marketing and promotional emails         |
| email_on_schedule_paused     | BOOLEAN                  | NO       | true     | **[DD-F060]** Email when schedule paused |
| email_on_quota_insufficient  | BOOLEAN                  | NO       | true     | **[DD-F060]** Email when quota insufficient |
| created_date                 | TIMESTAMP WITH TIME ZONE | NO       | now()    | Creation timestamp                       |
| updated_date                 | TIMESTAMP WITH TIME ZONE | NO       | now()    | Last update timestamp                    |

**Indexes**:
- PRIMARY KEY: `pk_user_preferences` on (preference_id)
- UNIQUE CONSTRAINT: `uq_user_preferences_user_id` on (user_id)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `user_notifications`
- **Type**: Table
- **Description**: **[DD-F060]** In-app notifications for users (schedule events, errors, etc.)

**Fields**:
| Field               | Type                     | Nullable | Default | Description                                   |
|---------------------|--------------------------|----------|---------|-----------------------------------------------|
| notification_id     | INTEGER (PK)             | NO       | auto    | Primary key                                   |
| user_id             | INTEGER (FK)             | NO       | -       | Foreign key to users                         |
| notification_type   | VARCHAR(50)              | NO       | -       | Type: schedule_paused, quota_insufficient, episode_failed, episode_completed, info |
| title               | VARCHAR(200)             | NO       | -       | Notification title                           |
| message             | TEXT                     | NO       | -       | Notification message body                    |
| related_entity_type | VARCHAR(50)              | YES      | NULL    | Related entity type: podcast, episode, schedule |
| related_entity_id   | INTEGER                  | YES      | NULL    | Related entity ID                            |
| is_read             | BOOLEAN                  | NO       | false   | Whether user has read the notification       |
| action_url          | VARCHAR(500)             | YES      | NULL    | URL to navigate user to action               |
| created_date        | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                           |

**Indexes**:
- PRIMARY KEY: `pk_user_notifications` on (notification_id)
- INDEX: `ix_user_notifications_user_id` on (user_id)
- INDEX: `ix_user_notifications_is_read` on (is_read) WHERE is_read = FALSE
- INDEX: `ix_user_notifications_created_date` on (created_date)

**Constraints**:
- CHECK: `ck_user_notifications_type` - notification_type IN ('schedule_paused', 'quota_insufficient', 'episode_failed', 'episode_completed', 'info')

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `feedback_submissions`
- **Type**: Table
- **Description**: **[F080]** User feedback, newsletter signups, waitlist joins, and issue reports. Supports both authenticated and anonymous submissions with rate limiting.

**Fields**:
| Field            | Type                     | Nullable | Default | Description                                           |
|------------------|--------------------------|----------|---------|-------------------------------------------------------|
| feedback_id      | INTEGER (PK)             | NO       | auto    | Primary key                                           |
| user_id          | INTEGER (FK)             | YES      | NULL    | Foreign key to users (NULL for anonymous submissions) |
| feedback_type    | VARCHAR(50)              | NO       | -       | Type: feedback, newsletter, waitlist, contact, issue  |
| email            | VARCHAR(255)             | NO       | -       | Contact email address                                 |
| subject          | VARCHAR(500)             | YES      | NULL    | Optional subject line                                 |
| message          | TEXT                     | NO       | -       | Feedback message content                              |
| product_interest | VARCHAR(100)             | YES      | NULL    | Product interest for waitlist (e.g., 'creator_tier')  |
| status           | VARCHAR(20)              | NO       | 'new'   | Workflow status: new, in_review, responded, resolved, archived, spam |
| admin_notes      | TEXT                     | YES      | NULL    | Admin notes and comments                              |
| ip_address       | VARCHAR(45)              | NO       | -       | Client IP address (supports IPv6)                     |
| user_agent       | VARCHAR(500)             | YES      | NULL    | Browser user agent string                             |
| source_page      | VARCHAR(500)             | YES      | NULL    | Page URL where feedback was submitted                 |
| created_date     | TIMESTAMP WITH TIME ZONE | NO       | now()   | Submission timestamp                                  |
| updated_date     | TIMESTAMP WITH TIME ZONE | NO       | now()   | Last update timestamp                                 |

**Indexes**:
- PRIMARY KEY: `pk_feedback_submissions` on (feedback_id)
- INDEX: `idx_feedback_user_id` on (user_id)
- INDEX: `idx_feedback_status` on (status)
- INDEX: `idx_feedback_type` on (feedback_type)
- INDEX: `idx_feedback_email` on (email)
- INDEX: `idx_feedback_created` on (created_date)
- INDEX: `idx_feedback_rate_limit` on (ip_address, created_date)

**Constraints**:
- CHECK: `ck_feedback_status` - status IN ('new', 'in_review', 'responded', 'resolved', 'archived', 'spam')

**Foreign Keys**:
- user_id → users(user_id) ON DELETE SET NULL

**Rate Limiting**:
- 5 submissions per hour per user_id (authenticated) or ip_address (anonymous)

---

#### Table: `user_podcast_subscriptions`
- **Type**: Table
- **Description**: **[F083]** User subscriptions to public podcasts for the library feature

**Fields**:
| Field                | Type                     | Nullable | Default | Description                                        |
|----------------------|--------------------------|----------|---------|----------------------------------------------------|
| subscription_id      | INTEGER (PK)             | NO       | auto    | Primary key                                        |
| user_id              | INTEGER (FK)             | NO       | -       | Foreign key to users                               |
| podcast_id           | INTEGER (FK)             | NO       | -       | Foreign key to podcasts                            |
| subscribed_at        | TIMESTAMP WITH TIME ZONE | NO       | now()   | Subscription timestamp                             |
| is_active            | BOOLEAN                  | NO       | true    | Active subscription (false = soft unsubscribed)    |
| last_viewed_at       | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Last time user viewed subscription feed            |
| notification_enabled | BOOLEAN                  | NO       | true    | Whether to notify on new episodes                  |

**Indexes**:
- PRIMARY KEY: `pk_user_podcast_subscriptions` on (subscription_id)
- UNIQUE: `uq_user_podcast_subscription` on (user_id, podcast_id)
- INDEX: `idx_subscriptions_user_id` on (user_id)
- INDEX: `idx_subscriptions_podcast_id` on (podcast_id)
- INDEX: `idx_subscriptions_active` on (user_id, is_active) WHERE is_active = true

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

**Business Rules**:
- Users cannot subscribe to their own podcasts
- Users cannot subscribe to private podcasts
- Subscriber count on podcasts table is atomically incremented/decremented

---

#### Table: `user_episode_views`
- **Type**: Table
- **Description**: **[F083]** Tracks user episode views for play counts and resume functionality

**Fields**:
| Field                     | Type                     | Nullable | Default | Description                                |
|---------------------------|--------------------------|----------|---------|--------------------------------------------|
| view_id                   | INTEGER (PK)             | NO       | auto    | Primary key                                |
| user_id                   | INTEGER (FK)             | NO       | -       | Foreign key to users                       |
| episode_id                | INTEGER (FK)             | NO       | -       | Foreign key to episodes                    |
| podcast_id                | INTEGER (FK)             | NO       | -       | Foreign key to podcasts (denormalized)     |
| first_viewed_at           | TIMESTAMP WITH TIME ZONE | NO       | now()   | First view timestamp                       |
| last_viewed_at            | TIMESTAMP WITH TIME ZONE | NO       | now()   | Most recent view timestamp                 |
| view_count                | INTEGER                  | NO       | 1       | Number of times episode was viewed         |
| playback_position_seconds | INTEGER                  | YES      | NULL    | Last playback position for resume          |
| completed                 | BOOLEAN                  | NO       | false   | Whether user completed the episode         |

**Indexes**:
- PRIMARY KEY: `pk_user_episode_views` on (view_id)
- UNIQUE: `uq_user_episode_view` on (user_id, episode_id)
- INDEX: `idx_views_user_id` on (user_id)
- INDEX: `idx_views_episode_id` on (episode_id)
- INDEX: `idx_views_podcast_id` on (podcast_id)
- INDEX: `idx_views_continue_watching` on (user_id, completed) WHERE completed = false AND playback_position_seconds > 0

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- episode_id → episodes(episode_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

**Business Rules**:
- Play counts on episodes and podcasts are atomically incremented when recording plays
- Playback position enables resume functionality
- View history supports "Continue Watching" feature

---

#### Table: `user_sessions`
- **Type**: Table
- **Description**: Active user sessions (supports both JWT and NextAuth.js cookie-based sessions)

**Fields**:
| Field         | Type                     | Nullable | Default     | Description                                     |
|---------------|--------------------------|----------|-------------|-------------------------------------------------|
| session_id    | INTEGER (PK)             | NO       | auto        | Primary key                                     |
| user_id       | INTEGER (FK)             | NO       | -           | Foreign key to users                            |
| session_token | VARCHAR(255)             | NO       | -           | Session token (unique)                          |
| session_type  | VARCHAR(20)              | NO       | 'nextauth'  | Session type: 'jwt' or 'nextauth' **[F070]**    |
| csrf_token    | VARCHAR(255)             | YES      | NULL        | CSRF token for NextAuth sessions **[F070]**     |
| ip_address    | VARCHAR(45)              | YES      | NULL        | IP address                                      |
| user_agent    | TEXT                     | YES      | NULL        | User agent string                               |
| created_date  | TIMESTAMP WITH TIME ZONE | NO       | now()       | Creation timestamp                              |
| expires_at    | TIMESTAMP WITH TIME ZONE | NO       | -           | Expiration timestamp                            |
| last_activity | TIMESTAMP WITH TIME ZONE | YES      | NULL        | Last activity timestamp                         |

**Indexes**:
- PRIMARY KEY: `pk_user_sessions` on (session_id)
- UNIQUE: `uq_user_sessions_session_token` on (session_token)
- INDEX: `ix_user_sessions_session_type` on (session_type) **[F070]**

**Constraints**:
- CHECK: `ck_user_sessions_type` - session_type IN ('jwt', 'nextauth') **[F070]**

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `password_reset_tokens`
- **Type**: Table
- **Description**: **[F070]** Secure password reset tokens with single-use enforcement

**Fields**:
| Field        | Type                     | Nullable | Default | Description                                    |
|--------------|--------------------------|----------|---------|------------------------------------------------|
| token_id     | INTEGER (PK)             | NO       | auto    | Primary key                                    |
| user_id      | INTEGER (FK)             | NO       | -       | Foreign key to users                           |
| token_hash   | VARCHAR(255)             | NO       | -       | Hashed reset token (bcrypt)                    |
| expires_at   | TIMESTAMP WITH TIME ZONE | NO       | -       | Token expiration (1 hour from creation)        |
| used_at      | TIMESTAMP WITH TIME ZONE | YES      | NULL    | When token was used (NULL = unused)            |
| created_at   | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                             |
| ip_address   | VARCHAR(45)              | YES      | NULL    | IP address of request                          |

**Indexes**:
- PRIMARY KEY: `pk_password_reset_tokens` on (token_id)
- INDEX: `ix_password_reset_tokens_user_id` on (user_id)
- INDEX: `ix_password_reset_tokens_expires_at` on (expires_at)

**Constraints**:
- UNIQUE: One active (unused, non-expired) token per user at a time

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

**Security Notes**:
- Token is hashed using bcrypt (never stored in plaintext)
- Tokens expire after 1 hour
- Single-use: `used_at` is set when token is consumed
- Old tokens are not deleted immediately (audit trail)
- Cleanup job removes tokens older than 7 days

---

#### Table: `user_api_keys`
- **Type**: Table
- **Description**: API keys for programmatic access

**Fields**:
| Field          | Type                     | Nullable | Default | Description                |
|----------------|--------------------------|----------|---------|----------------------------|
| api_key_id     | INTEGER (PK)             | NO       | auto    | Primary key                |
| user_id        | INTEGER (FK)             | NO       | -       | Foreign key to users       |
| key_name       | VARCHAR(200)             | NO       | -       | API key name               |
| api_key        | VARCHAR(255)             | NO       | -       | API key (unique, hashed)   |
| is_active      | INTEGER                  | NO       | 1       | Active status (0/1)        |
| created_date   | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp         |
| last_used_date | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Last usage timestamp       |
| expires_at     | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Expiration timestamp       |

**Indexes**:
- PRIMARY KEY: `pk_user_api_keys` on (api_key_id)
- UNIQUE: `uq_user_api_keys_api_key` on (api_key)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `user_roles`
- **Type**: Table
- **Description**: User role assignments

**Fields**:
| Field        | Type                     | Nullable | Default | Description                |
|--------------|--------------------------|----------|---------|----------------------------|
| user_role_id | INTEGER (PK)             | NO       | auto    | Primary key                |
| user_id      | INTEGER (FK)             | NO       | -       | Foreign key to users       |
| role_name    | VARCHAR(50)              | NO       | -       | Role name                  |
| granted_by   | INTEGER (FK)             | YES      | NULL    | Foreign key to users (granter) |
| granted_date | TIMESTAMP WITH TIME ZONE | NO       | now()   | Grant timestamp            |

**Indexes**:
- PRIMARY KEY: `pk_user_roles` on (user_role_id)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- granted_by → users(user_id) ON DELETE SET NULL

---

### Task Processing & Queue Tables

#### Table: `task_queue`
- **Type**: Table
- **Description**: General-purpose task queue for async operations

**Fields**:
| Field              | Type                     | Nullable | Default   | Description                  |
|--------------------|--------------------------|----------|-----------|------------------------------|
| task_id            | INTEGER (PK)             | NO       | auto      | Primary key                  |
| task_type          | VARCHAR(100)             | NO       | -         | Task type                    |
| task_payload       | JSON                     | YES      | NULL      | Task payload data            |
| status             | VARCHAR(20)              | NO       | 'pending' | Task status                  |
| priority           | INTEGER                  | NO       | 0         | Task priority                |
| progress_percentage | INTEGER                 | NO       | 0         | Progress (0-100)             |
| result             | JSON                     | YES      | NULL      | Task result data             |
| error_message      | TEXT                     | YES      | NULL      | Error message if failed      |
| retry_count        | INTEGER                  | NO       | 0         | Retry attempts               |
| max_retries        | INTEGER                  | NO       | 3         | Maximum retry attempts       |
| scheduled_for      | TIMESTAMP WITH TIME ZONE | YES      | NULL      | Scheduled execution time     |
| started_at         | TIMESTAMP WITH TIME ZONE | YES      | NULL      | Start timestamp              |
| completed_at       | TIMESTAMP WITH TIME ZONE | YES      | NULL      | Completion timestamp         |
| created_date       | TIMESTAMP WITH TIME ZONE | NO       | now()     | Creation timestamp           |

**Indexes**:
- PRIMARY KEY: `pk_task_queue` on (task_id)

**Constraints**:
- CHECK: `ck_task_queue_ck_task_status` - status IN ('pending', 'running', 'completed', 'failed', 'cancelled')

---

#### Table: `scheduled_tasks`
- **Type**: Table
- **Description**: Recurring scheduled tasks (DD-15 updated schema, DD-F060 enhanced)

**Fields**:
| Field               | Type                     | Nullable | Default | Description                          |
|---------------------|--------------------------|----------|---------|--------------------------------------|
| schedule_id         | INTEGER (PK)             | NO       | auto    | Primary key                          |
| task_type           | VARCHAR(100)             | NO       | -       | Type of task to enqueue when triggered |
| payload_template    | JSONB                    | NO       | {}      | Payload template for enqueued tasks  |
| cron_expression     | VARCHAR(100)             | NO       | -       | Cron expression for schedule         |
| is_active           | BOOLEAN                  | NO       | true    | Whether this schedule is active      |
| description         | TEXT                     | YES      | NULL    | Human-readable description           |
| last_run            | TIMESTAMP WITH TIME ZONE | YES      | NULL    | When this schedule last triggered    |
| next_run            | TIMESTAMP WITH TIME ZONE | YES      | NULL    | When this schedule will next trigger |
| run_count           | INTEGER                  | NO       | 0       | Total number of times triggered      |
| last_task_id        | INTEGER                  | YES      | NULL    | Task ID of last enqueued task        |
| pause_reason        | VARCHAR(50)              | YES      | NULL    | **[DD-F060]** Pause reason: manual, failure, quota_exhausted |
| last_error_message  | TEXT                     | YES      | NULL    | **[DD-F060]** Last error message if paused due to failure |
| consecutive_failures| INTEGER                  | NO       | 0       | **[DD-F060]** Count of consecutive failed executions |
| user_timezone       | VARCHAR(50)              | YES      | NULL    | **[DD-F060]** User's timezone (e.g., 'America/New_York') |
| created_date        | TIMESTAMP WITH TIME ZONE | NO       | now()   | When this schedule was created       |
| updated_date        | TIMESTAMP WITH TIME ZONE | NO       | now()   | When this schedule was last updated  |

**Indexes**:
- PRIMARY KEY: `pk_scheduled_tasks` on (schedule_id)
- INDEX: `ix_scheduled_tasks_is_active` on (is_active)
- INDEX: `ix_scheduled_tasks_next_run` on (next_run)
- INDEX: `ix_scheduled_tasks_task_type` on (task_type)

**Referenced By**:
- `schedule_run_history` (schedule_id) **[DD-F060]**

---

#### Table: `schedule_run_history`
- **Type**: Table
- **Description**: **[DD-F060]** Execution history for scheduled tasks (30-day retention)

**Fields**:
| Field          | Type                     | Nullable | Default | Description                                   |
|----------------|--------------------------|----------|---------|-----------------------------------------------|
| run_id         | INTEGER (PK)             | NO       | auto    | Primary key                                   |
| schedule_id    | INTEGER (FK)             | NO       | -       | Foreign key to scheduled_tasks               |
| podcast_id     | INTEGER (FK)             | YES      | NULL    | Foreign key to podcasts                      |
| episode_id     | INTEGER (FK)             | YES      | NULL    | Foreign key to episodes (created episode)    |
| run_status     | VARCHAR(20)              | NO       | -       | Status: success, failed, skipped_quota, skipped_paused |
| started_at     | TIMESTAMP WITH TIME ZONE | NO       | -       | When the run started                         |
| completed_at   | TIMESTAMP WITH TIME ZONE | YES      | NULL    | When the run completed                       |
| duration_ms    | INTEGER                  | YES      | NULL    | Run duration in milliseconds                 |
| error_message  | TEXT                     | YES      | NULL    | Error message if failed                      |
| quota_info     | JSONB                    | YES      | NULL    | Quota information at time of run             |
| created_date   | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                           |

**Indexes**:
- PRIMARY KEY: `pk_schedule_run_history` on (run_id)
- INDEX: `ix_schedule_run_history_schedule_id` on (schedule_id)
- INDEX: `ix_schedule_run_history_podcast_id` on (podcast_id)
- INDEX: `ix_schedule_run_history_created_date` on (created_date)

**Constraints**:
- CHECK: `ck_schedule_run_history_status` - run_status IN ('success', 'failed', 'skipped_quota', 'skipped_paused')

**Foreign Keys**:
- schedule_id → scheduled_tasks(schedule_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE SET NULL
- episode_id → episodes(episode_id) ON DELETE SET NULL

---

### Audit & Security Tables

#### Table: `audit_logs`
- **Type**: Table
- **Description**: Audit trail for user actions

**Fields**:
| Field          | Type                     | Nullable | Default | Description               |
|----------------|--------------------------|----------|---------|---------------------------|
| log_id         | INTEGER (PK)             | NO       | auto    | Primary key               |
| user_id        | INTEGER (FK)             | YES      | NULL    | Foreign key to users      |
| action_type    | VARCHAR(100)             | NO       | -       | Action type               |
| resource_type  | VARCHAR(100)             | YES      | NULL    | Resource type             |
| resource_id    | INTEGER                  | YES      | NULL    | Resource ID               |
| action_details | JSON                     | YES      | NULL    | Action details            |
| ip_address     | VARCHAR(45)              | YES      | NULL    | IP address                |
| user_agent     | TEXT                     | YES      | NULL    | User agent string         |
| success        | INTEGER                  | NO       | -       | Success status (0/1)      |
| error_message  | TEXT                     | YES      | NULL    | Error message if failed   |
| created_date   | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp        |

**Indexes**:
- PRIMARY KEY: `pk_audit_logs` on (log_id)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE SET NULL

---

#### Table: `security_incidents`
- **Type**: Table
- **Description**: Security incident tracking

**Fields**:
| Field            | Type                     | Nullable | Default | Description                 |
|------------------|--------------------------|----------|---------|-----------------------------|
| incident_id      | INTEGER (PK)             | NO       | auto    | Primary key                 |
| incident_type    | VARCHAR(100)             | NO       | -       | Incident type               |
| severity         | VARCHAR(20)              | NO       | -       | Severity level              |
| description      | TEXT                     | NO       | -       | Incident description        |
| source_ip        | VARCHAR(45)              | YES      | NULL    | Source IP address           |
| user_id          | INTEGER (FK)             | YES      | NULL    | Foreign key to users        |
| status           | VARCHAR(20)              | NO       | 'open'  | Incident status             |
| resolved_by      | INTEGER (FK)             | YES      | NULL    | Foreign key to users (resolver) |
| resolved_date    | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Resolution timestamp        |
| resolution_notes | TEXT                     | YES      | NULL    | Resolution notes            |
| detected_date    | TIMESTAMP WITH TIME ZONE | NO       | now()   | Detection timestamp         |

**Indexes**:
- PRIMARY KEY: `pk_security_incidents` on (incident_id)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE SET NULL
- resolved_by → users(user_id) ON DELETE SET NULL

---

#### Table: `email_verification_events`
- **Type**: Table
- **Description**: Audit trail for email verification attempts and deliveries (F021)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| event_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User who triggered event |
| email_address | VARCHAR(255) | NO | - | Target email address |
| event_type | VARCHAR(50) | NO | - | Type of verification event |
| event_status | VARCHAR(20) | NO | - | Status: success/failure/rate_limited/bounced/delivered/opened |
| source_ip | VARCHAR(45) | YES | NULL | Request IP address |
| user_agent | TEXT | YES | NULL | User agent string |
| error_message | TEXT | YES | NULL | Error details if failed |
| brevo_message_id | VARCHAR(255) | YES | NULL | Brevo API message ID |
| brevo_event_data | JSONB | YES | NULL | Raw Brevo webhook data |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Event timestamp |

**Event Types** (event_type values):
- `verification_email_sent` - Initial verification email sent
- `verification_email_resent` - User clicked "Resend verification email"
- `verification_completed` - User clicked verification link successfully
- `verification_failed` - Verification link expired or invalid
- `email_change_verification_sent` - Verification email sent to new email address
- `email_change_notification_sent` - Notification sent to old email address
- `email_change_completed` - Email change verified successfully
- `email_change_cancelled` - User cancelled email change from old email link

**Indexes**:
- PRIMARY KEY: `pk_email_verification_events` on (event_id)
- INDEX: `ix_email_verification_events_user_id` on (user_id)
- INDEX: `ix_email_verification_events_user_created` on (user_id, created_at DESC)
- INDEX: `ix_email_verification_events_email_address` on (email_address)
- INDEX: `ix_email_verification_events_created_at` on (created_at)

**Constraints**:
- CHECK: `ck_email_verification_events_event_type` - event_type IN ('verification_email_sent', 'verification_email_resent', 'verification_completed', 'verification_failed', 'email_change_verification_sent', 'email_change_notification_sent', 'email_change_completed', 'email_change_cancelled')
- CHECK: `ck_email_verification_events_event_status` - event_status IN ('success', 'failure', 'rate_limited', 'bounced', 'delivered', 'opened')

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `email_change_requests`
- **Type**: Table
- **Description**: Pending email change requests (before verification) (F021)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| request_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User requesting change |
| old_email | VARCHAR(255) | NO | - | Current email |
| new_email | VARCHAR(255) | NO | - | Requested new email |
| verification_token | VARCHAR(255) | NO | - | INTEGER for verifying new email |
| cancellation_token | VARCHAR(255) | NO | - | INTEGER for cancelling from old email |
| status | VARCHAR(20) | NO | 'pending' | pending/verified/cancelled/expired |
| requested_at | TIMESTAMP WITH TIME ZONE | NO | now() | Request timestamp |
| verified_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Verification timestamp |
| cancelled_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Cancellation timestamp |
| expires_at | TIMESTAMP WITH TIME ZONE | NO | - | Expiration timestamp (24h) |
| source_ip | VARCHAR(45) | YES | NULL | Request IP address |
| completed_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Completion timestamp |

**Indexes**:
- PRIMARY KEY: `pk_email_change_requests` on (request_id)
- INDEX: `ix_email_change_requests_user_id` on (user_id)
- INDEX: `ix_email_change_requests_verification_token` on (verification_token)
- INDEX: `ix_email_change_requests_cancellation_token` on (cancellation_token)
- INDEX: `ix_email_change_requests_expires` on (expires_at) WHERE status='pending'
- UNIQUE INDEX: `ix_email_change_requests_active` on (user_id) WHERE status='pending'

**Constraints**:
- CHECK: `ck_email_change_requests_status` - status IN ('pending', 'verified', 'cancelled', 'expired')
- CHECK: `ck_email_change_requests_emails_different` - old_email <> new_email
- UNIQUE: Only one pending request per user (enforced by partial unique index)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

### Payment & Subscription Tables (F047 Stripe Integration)

#### Table: `subscription_plans`
- **Type**: Table
- **Description**: Pricing configuration for subscription tiers (Free, Pro, future Enterprise)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| plan_id | INTEGER (PK) | NO | gen_random_uuid() | Primary key |
| name | VARCHAR(50) | NO | - | Plan identifier: 'free', 'pro_monthly', 'pro_annual' (unique) |
| display_name | VARCHAR(100) | NO | - | User-facing name: 'Free Tier', 'Pro (Monthly)', 'Pro (Annual)' |
| description | TEXT | YES | NULL | Plan description for marketing |
| price_cents | INTEGER | NO | 0 | Price in cents (2000 = $20.00) |
| currency | VARCHAR(3) | NO | 'USD' | ISO 4217 currency code |
| billing_interval | VARCHAR(20) | NO | 'month' | Billing frequency: 'month', 'year' |
| monthly_minutes | INTEGER | NO | 0 | TTS minutes quota per month |
| stripe_price_id | VARCHAR(255) | YES | NULL | Stripe Price API ID ('price_xxxxx') |
| stripe_product_id | VARCHAR(255) | YES | NULL | Stripe Product API ID ('prod_xxxxx') |
| plan_group_id | INTEGER | YES | NULL | **[F082]** Links monthly/annual variants (e.g., pro_monthly + pro_annual share group_id=1) |
| is_active | BOOLEAN | NO | true | Soft delete flag (allows historical references) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Seed Data**:
- Free Tier: $0/month, 10 minutes (plan_group_id=NULL)
- Pro Monthly: $10/month, 240 minutes (plan_group_id=1)
- Pro Annual: $100/year, 240 minutes/month (plan_group_id=1) **[F082]**

**Indexes**:
- PRIMARY KEY: (plan_id)
- INDEX: `idx_subscription_plans_name` on (name)
- INDEX: `idx_subscription_plans_active` on (is_active)
- INDEX: `idx_subscription_plans_group` on (plan_group_id) WHERE plan_group_id IS NOT NULL **[F082]**

**Constraints**:
- CHECK: `price_non_negative` - price_cents >= 0
- CHECK: `minutes_non_negative` - monthly_minutes >= 0
- CHECK: `valid_currency` - currency ~ '^[A-Z]{3}$'
- CHECK: `valid_interval` - billing_interval IN ('month', 'year')
- UNIQUE: name (enforces unique plan names)

**Referenced By**:
- subscriptions(plan_id)

**Notes**:
- Grandfathering: Create NEW plan row for price changes, keep old plan for existing users
- Stripe IDs populated when plans created in Stripe dashboard
- **[F082]** Plan Grouping: Monthly and annual variants share the same `plan_group_id` to enable:
  - Billing interval switching (monthly ↔ annual)
  - Pricing page annual savings display (17% discount)
  - Monthly quota grants for annual subscribers on anniversary date

---

#### Table: `tier_configurations`
- **Type**: Table
- **Description**: **[F048]** Feature limits and capabilities for each subscription tier. Separates feature gates from pricing.
- **Added**: F048 (2025-11-18)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| id | INTEGER (PK) | NO | auto | Primary key |
| tier_name | VARCHAR(50) | NO | - | Tier identifier: 'free', 'pro', 'creator' (unique) |
| display_name | VARCHAR(100) | NO | - | User-facing name: 'Free Tier', 'Pro Tier' |
| description | TEXT | YES | NULL | Tier description for marketing |
| monthly_minutes_quota | INTEGER | NO | - | Monthly audio generation allowance (minutes) |
| max_podcasts | INTEGER | YES | NULL | Maximum podcasts (NULL = unlimited) |
| max_episode_duration_minutes | INTEGER | NO | - | Maximum single episode length (minutes) |
| retention_days | INTEGER | NO | - | Episode retention period (days) |
| can_publish_publicly | BOOLEAN | NO | false | Feature gate: Public library access |
| has_analytics | BOOLEAN | NO | false | Feature gate: Analytics dashboard |
| has_youtube_integration | BOOLEAN | NO | false | Feature gate: YouTube auto-upload |
| has_rss_feeds | BOOLEAN | NO | false | Feature gate: RSS feed generation |
| is_active | BOOLEAN | NO | true | Tier is active (soft delete) |
| sort_order | INTEGER | NO | 0 | Display order on pricing page |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Seed Data**:
- Free Tier: 30 min/month, 3 podcasts max, 15 min/episode, 60 days retention, no Pro features
- Pro Tier: 240 min/month, unlimited podcasts, 60 min/episode, 365 days retention, all Pro features
- Creator Tier: 1000 min/month, unlimited podcasts, 120 min/episode, 730 days retention, inactive (placeholder)

**Indexes**:
- PRIMARY KEY: (id)
- UNIQUE INDEX: `tier_configurations_tier_name_unique` on (tier_name)
- INDEX: `idx_tier_configurations_tier_name` on (tier_name)
- INDEX: `idx_tier_configurations_is_active` on (is_active) WHERE is_active = TRUE
- INDEX: `idx_tier_configurations_sort_order` on (sort_order)

**Constraints**:
- UNIQUE: tier_name (enforces unique tier identifiers)

**Referenced By**:
- subscriptions(tier) via tier_name (no FK, derived relationship)

**Notes**:
- No FK from users or subscriptions - tier derived from active subscription status
- Feature gates enforced in backend API (frontend for UX only)
- Tier determination: Active subscription → tier from subscription.tier, else 'free'

---

#### Table: `subscriptions`
- **Type**: Table
- **Description**: User subscription records with anniversary billing and Stripe references

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| subscription_id | INTEGER (PK) | NO | gen_random_uuid() | Primary key |
| user_id | INTEGER (FK) | NO | - | User reference (unique: one subscription per user) |
| plan_id | INTEGER (FK) | NO | - | Current plan reference |
| stripe_subscription_id | VARCHAR(255) | YES | NULL | Stripe Subscription ID ('sub_xxxxx') (unique) |
| stripe_customer_id | VARCHAR(255) | NO | - | Stripe Customer ID ('cus_xxxxx') |
| status | VARCHAR(50) | NO | 'active' | Subscription status |
| tier | VARCHAR(20) | NO | 'free' | Denormalized tier for fast access: 'free', 'pro' |
| current_period_start | TIMESTAMP WITH TIME ZONE | NO | - | Current billing period start |
| current_period_end | TIMESTAMP WITH TIME ZONE | NO | - | Current billing period end (anniversary billing) |
| cancel_at_period_end | BOOLEAN | NO | false | True when user downgrades (retains access until period ends) |
| canceled_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Cancellation timestamp |
| locked_price_cents | INTEGER | YES | NULL | Grandfathered price override (null = use plan price) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Status Values**:
- `active` - Subscription active, payment succeeded
- `past_due` - Payment failed, in grace period
- `canceled` - Subscription ended
- `incomplete` - Subscription created but first payment pending
- `trialing` - Free trial (future use)
- `unpaid` - Payment failed after grace period

**Indexes**:
- PRIMARY KEY: (subscription_id)
- UNIQUE INDEX: `idx_subscriptions_user` on (user_id) - **Enforces one subscription per user**
- INDEX: `idx_subscriptions_stripe_customer` on (stripe_customer_id)
- INDEX: `idx_subscriptions_status` on (status)
- INDEX: `idx_subscriptions_period_end` on (current_period_end) - For renewal queries

**Constraints**:
- CHECK: `valid_status` - status IN ('active', 'past_due', 'canceled', 'incomplete', 'trialing', 'unpaid')
- ~~CHECK: `valid_tier` - tier IN ('free', 'pro')~~ **[REMOVED in F091 - tiers now flexible via database]**
- CHECK: `period_dates_valid` - current_period_end > current_period_start

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- plan_id → subscription_plans(plan_id) ON DELETE RESTRICT

**Referenced By**:
- invoices(subscription_id)

**Notes**:
- Anniversary Billing: Each user has unique billing cycle based on signup date
- Locked Price: Allows grandfathering users at old price when plan price increases

---

#### Table: `payment_methods`
- **Type**: Table
- **Description**: Payment method metadata (NOT full card details - Stripe tokenizes sensitive data)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| payment_method_id | INTEGER (PK) | NO | gen_random_uuid() | Primary key |
| user_id | INTEGER (FK) | NO | - | User reference |
| stripe_payment_method_id | VARCHAR(255) | NO | - | Stripe PaymentMethod ID ('pm_xxxxx') (unique) |
| card_brand | VARCHAR(20) | YES | NULL | Card brand: 'visa', 'mastercard', 'amex' (display only) |
| card_last4 | VARCHAR(4) | YES | NULL | Last 4 digits for display ('4242') |
| card_exp_month | INTEGER | YES | NULL | Expiration month (1-12) |
| card_exp_year | INTEGER | YES | NULL | Expiration year (2025+) |
| is_default | BOOLEAN | NO | false | Default payment method for user |
| is_active | BOOLEAN | NO | true | Soft delete flag |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: (payment_method_id)
- INDEX: `idx_payment_methods_user` on (user_id)
- INDEX: `idx_payment_methods_default` on (user_id, is_default) WHERE is_default = true
- INDEX: `idx_payment_methods_expiring` on (card_exp_year, card_exp_month) WHERE is_active = true - For expiration warnings

**Constraints**:
- CHECK: `card_last4_format` - card_last4 ~ '^\d{4}$' (exactly 4 digits)
- CHECK: `exp_month_valid` - card_exp_month BETWEEN 1 AND 12
- CHECK: `exp_year_valid` - card_exp_year >= 2025
- UNIQUE: stripe_payment_method_id

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

**PCI Compliance Notes**:
- ❌ NEVER store full card numbers, CVV, or raw card data
- ✅ Only store metadata returned by Stripe API for display purposes
- ✅ All sensitive data tokenized and stored by Stripe

---

#### Table: `invoices`
- **Type**: Table
- **Description**: Invoice metadata (Stripe reference for full details and PDF)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| invoice_id | INTEGER (PK) | NO | gen_random_uuid() | Primary key |
| user_id | INTEGER (FK) | NO | - | User reference |
| subscription_id | INTEGER (FK) | YES | NULL | Subscription reference (null for a la carte) |
| stripe_invoice_id | VARCHAR(255) | NO | - | Stripe Invoice ID ('in_xxxxx') (unique) |
| invoice_type | VARCHAR(20) | NO | 'subscription' | Invoice type: 'subscription', 'a_la_carte' |
| amount_total_cents | INTEGER | NO | - | Total amount after tax (in cents) |
| amount_subtotal_cents | INTEGER | NO | - | Subtotal before tax (in cents) |
| amount_tax_cents | INTEGER | NO | 0 | Tax amount (in cents) |
| currency | VARCHAR(3) | NO | 'USD' | ISO 4217 currency code |
| status | VARCHAR(50) | NO | 'draft' | Invoice status |
| period_start | TIMESTAMP WITH TIME ZONE | YES | NULL | Billing period start (for subscription invoices) |
| period_end | TIMESTAMP WITH TIME ZONE | YES | NULL | Billing period end (for subscription invoices) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Invoice creation timestamp |
| paid_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Payment timestamp |

**Status Values**:
- `draft` - Invoice created but not finalized
- `open` - Invoice finalized and sent to customer
- `paid` - Payment succeeded
- `void` - Invoice voided
- `uncollectible` - Payment failed after all retry attempts

**Indexes**:
- PRIMARY KEY: (invoice_id)
- INDEX: `idx_invoices_user` on (user_id)
- INDEX: `idx_invoices_subscription` on (subscription_id)
- INDEX: `idx_invoices_status` on (status)
- INDEX: `idx_invoices_created` on (created_at DESC) - For "recent invoices" queries
- INDEX: `idx_invoices_paid` on (paid_at DESC) WHERE paid_at IS NOT NULL

**Constraints**:
- CHECK: `valid_invoice_type` - invoice_type IN ('subscription', 'a_la_carte')
- CHECK: `valid_status` - status IN ('draft', 'open', 'paid', 'void', 'uncollectible')
- CHECK: `amount_non_negative` - amount_total_cents >= 0
- UNIQUE: stripe_invoice_id

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- subscription_id → subscriptions(subscription_id) ON DELETE SET NULL

**Referenced By**:
- usage_records(invoice_id)

**Notes**:
- PDF URLs NOT stored (expire after 30 days) - fetch on-demand from Stripe API
- Line items NOT stored - fetch from Stripe API when needed

---

#### Table: `usage_records`
- **Type**: Table
- **Description**: Track a la carte minute purchases, monthly quota grants, and consumption

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| usage_record_id | INTEGER (PK) | NO | gen_random_uuid() | Primary key |
| user_id | INTEGER (FK) | NO | - | User reference |
| invoice_id | UUID (FK) | YES | NULL | Invoice reference (null for monthly quota) |
| record_type | VARCHAR(20) | NO | - | Record type: 'purchase', 'consumption', 'monthly_quota', 'expired' |
| minutes | INTEGER | NO | - | Minutes (positive for purchase/quota, negative for consumption) |
| expires_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Expiration timestamp (null for monthly quota, NOW() + 12 months for purchases) |
| episode_id | INTEGER (FK) | YES | NULL | Episode reference (for consumption records) |
| description | TEXT | YES | NULL | Human-readable description |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |

**Record Types**:
- `purchase` - A la carte minute purchase (expires after 12 months)
- `consumption` - Minutes consumed by episode generation (negative value)
- `monthly_quota` - Monthly subscription quota grant (never expires)
- `expired` - Purchased minutes that expired (marked by daily cron)

**Consumption Order** (F049 logic, F081 implementation):
1. Monthly quota first
2. Oldest a la carte purchases (FIFO)

**Note**: See `consumption_records` table for F081 source tracking implementation.

**Indexes**:
- PRIMARY KEY: (usage_record_id)
- INDEX: `idx_usage_records_user` on (user_id)
- INDEX: `idx_usage_records_type` on (record_type)
- INDEX: `idx_usage_records_expires` on (expires_at) WHERE expires_at IS NOT NULL - For expiration cron
- INDEX: `idx_usage_records_created` on (created_at DESC)

**Constraints**:
- CHECK: `valid_record_type` - record_type IN ('purchase', 'consumption', 'monthly_quota', 'expired')
- CHECK: `consumption_negative` - (record_type = 'consumption' AND minutes < 0) OR (record_type != 'consumption' AND minutes > 0)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- invoice_id → invoices(invoice_id) ON DELETE SET NULL
- episode_id → episodes(episode_id) ON DELETE SET NULL

**Usage Calculation Example**:
```sql
-- Total available minutes for user
SELECT SUM(minutes) AS total_minutes
FROM usage_records
WHERE user_id = $1
  AND record_type IN ('purchase', 'monthly_quota', 'consumption')
  AND (expires_at IS NULL OR expires_at > NOW());
```

---

#### Table: `consumption_records` [F081]
- **Type**: Table
- **Description**: Tracks consumption source breakdown (monthly vs a-la-carte) for F081 Credit Consumption Priority System

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| consumption_record_id | INTEGER (PK) | NO | autoincrement | Primary key |
| usage_record_id | INTEGER (FK) | NO | - | Parent consumption record in usage_records |
| source_type | VARCHAR(20) | NO | - | Credit source: 'monthly' or 'alacarte' |
| source_usage_record_id | INTEGER (FK) | YES | NULL | For alacarte: FK to the purchase record being consumed (FIFO tracking) |
| minutes | INTEGER | NO | - | Positive: amount consumed from this source |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |

**Source Types**:
- `monthly` - Consumed from monthly subscription quota (source_usage_record_id = NULL)
- `alacarte` - Consumed from a-la-carte purchase (source_usage_record_id links to purchase)

**Consumption Logic (F081)**:
1. Each `usage_records` consumption entry may have 1-2 `consumption_records`
2. Monthly consumption is used first (up to remaining quota)
3. A-la-carte consumption uses oldest purchases first (FIFO)
4. Split consumption creates 2 records (1 monthly + 1+ alacarte)

**Indexes**:
- PRIMARY KEY: (consumption_record_id)
- INDEX: `idx_consumption_records_usage` on (usage_record_id) - Parent lookup
- INDEX: `idx_consumption_records_source` on (source_type) - Type filtering
- INDEX: `idx_consumption_records_source_usage` on (source_usage_record_id) - FIFO balance calculation

**Constraints**:
- CHECK: `ck_consumption_records_valid_source_type` - source_type IN ('monthly', 'alacarte')
- CHECK: `ck_consumption_records_positive_minutes` - minutes > 0

**Foreign Keys**:
- usage_record_id → usage_records(usage_record_id) ON DELETE CASCADE
- source_usage_record_id → usage_records(usage_record_id) ON DELETE SET NULL

**Balance Calculation Example**:
```sql
-- A-la-carte balance = purchases - alacarte consumption
SELECT
  COALESCE(SUM(ur.minutes), 0) - (
    SELECT COALESCE(SUM(cr.minutes), 0)
    FROM consumption_records cr
    JOIN usage_records ur2 ON cr.usage_record_id = ur2.usage_record_id
    WHERE ur2.user_id = $1 AND cr.source_type = 'alacarte'
  )
FROM usage_records ur
WHERE ur.user_id = $1
  AND ur.record_type IN ('purchase', 'manual_grant')
  AND (ur.expires_at IS NULL OR ur.expires_at > NOW());
```

**Notes**:
- Created by F081 to fix critical bug where a-la-carte minutes were never consumed
- Monthly consumption has `source_usage_record_id = NULL`
- A-la-carte consumption links to specific purchase for FIFO tracking
- Pre-F081 consumption (without consumption_records) treated as monthly-only

---

#### Table: `minute_packages` [F084]
- **Type**: Table
- **Description**: Configuration for pre-defined minute packages available for purchase via Stripe Checkout

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| package_id | INTEGER (PK) | NO | autoincrement | Primary key |
| name | VARCHAR(50) | NO | - | Internal package identifier (unique, e.g., 'starter', 'standard', 'bulk') |
| display_name | VARCHAR(100) | NO | - | User-facing name (e.g., '30 Minutes', '100 Minutes') |
| description | TEXT | YES | NULL | Marketing description for the package |
| minutes | INTEGER | NO | - | Number of minutes included in package |
| price_cents | INTEGER | NO | - | Price in cents (e.g., 1500 = $15.00) |
| currency | VARCHAR(3) | NO | 'usd' | Currency code (ISO 4217) |
| savings_percent | INTEGER | YES | NULL | Optional savings badge (e.g., 20 for "20% savings") |
| is_popular | BOOLEAN | NO | false | Whether to show "Most Popular" badge |
| expires_months | INTEGER | NO | 12 | Number of months until purchased minutes expire |
| sort_order | INTEGER | NO | 1 | Display order in package list |
| is_active | BOOLEAN | NO | true | Whether package is available for purchase |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Default Packages (seeded)**:
| Name | Display | Minutes | Price | Savings | Popular |
|------|---------|---------|-------|---------|---------|
| starter | 30 Minutes | 30 | $15.00 | - | No |
| standard | 100 Minutes | 100 | $40.00 | 20% | Yes |
| bulk | 250 Minutes | 250 | $87.50 | 30% | No |

**Indexes**:
- PRIMARY KEY: (package_id)
- UNIQUE: (name) - Package names must be unique

**Constraints**:
- CHECK: `ck_minute_packages_positive_minutes` - minutes > 0
- CHECK: `ck_minute_packages_positive_price` - price_cents > 0

**Notes**:
- Packages are purchased via Stripe Checkout (no stored payment methods required)
- Minutes are added to user's balance via `usage_records` after successful payment
- Webhook `checkout.session.completed` triggers purchase fulfillment
- Replaces deprecated `/billing/minutes/purchase` endpoint that required stored payment methods

---

#### Table: `stripe_webhook_events`
- **Type**: Table
- **Description**: Audit log for all Stripe webhook events (idempotency + debugging)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| event_id | INTEGER (PK) | NO | gen_random_uuid() | Primary key |
| stripe_event_id | VARCHAR(255) | NO | - | Stripe Event ID ('evt_xxxxx') (unique for idempotency) |
| event_type | VARCHAR(100) | NO | - | Event type: 'invoice.payment_succeeded', 'customer.subscription.updated', etc. |
| api_version | VARCHAR(20) | YES | NULL | Stripe API version ('2023-10-16') |
| payload | JSONB | NO | - | Full event JSON from Stripe |
| processed | BOOLEAN | NO | false | Processing status |
| processed_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Processing completion timestamp |
| processing_error | TEXT | YES | NULL | Error message if processing failed |
| received_at | TIMESTAMP WITH TIME ZONE | NO | now() | Event receipt timestamp |

**Common Event Types**:
- `invoice.payment_succeeded` - Subscription payment succeeded
- `invoice.payment_failed` - Subscription payment failed
- `customer.subscription.created` - New subscription created
- `customer.subscription.updated` - Subscription changed (upgrade/downgrade)
- `customer.subscription.deleted` - Subscription cancelled
- `payment_method.attached` - Payment method added
- `payment_method.detached` - Payment method removed

**Indexes**:
- PRIMARY KEY: (event_id)
- UNIQUE INDEX: `idx_webhook_events_stripe_id` on (stripe_event_id) - **Idempotency enforcement**
- INDEX: `idx_webhook_events_type` on (event_type)
- INDEX: `idx_webhook_events_processed` on (processed, received_at)
- INDEX: `idx_webhook_events_received` on (received_at DESC) - For recent events query
- INDEX: `idx_webhook_events_error` on (processing_error) WHERE processing_error IS NOT NULL - Failed events

**Constraints**:
- CHECK: `processing_logic` - (processed = true AND processed_at IS NOT NULL) OR (processed = false AND processed_at IS NULL)
- UNIQUE: stripe_event_id (prevents duplicate processing)

**Notes**:
- Idempotency: Unique constraint on stripe_event_id prevents duplicate webhook processing
- Retry Logic: processed=false allows failed events to be retried
- Retention: Consider archiving events older than 90 days (cron job)

---

#### Table: `metrics`
- **Type**: Table
- **Description**: System metrics and monitoring data

**Fields**:
| Field         | Type                     | Nullable | Default | Description            |
|---------------|--------------------------|----------|---------|------------------------|
| metric_id     | INTEGER (PK)             | NO       | auto    | Primary key            |
| metric_name   | VARCHAR(200)             | NO       | -       | Metric name            |
| metric_type   | VARCHAR(20)              | NO       | -       | Metric type            |
| metric_value  | DOUBLE PRECISION         | NO       | -       | Metric value           |
| unit          | VARCHAR(50)              | YES      | NULL    | Measurement unit       |
| labels        | JSON                     | YES      | NULL    | Metric labels/tags     |
| source        | VARCHAR(100)             | YES      | NULL    | Metric source          |
| recorded_date | TIMESTAMP WITH TIME ZONE | NO       | now()   | Recording timestamp    |

**Indexes**:
- PRIMARY KEY: `pk_metrics` on (metric_id)

---

### Additional Tables

#### Table: `podcast_topics`
- **Type**: Table
- **Description**: **DEPRECATED** - Podcast-specific topic configurations. This table is being phased out in favor of the enhanced `topics` table which now includes podcast_id and topic_source fields. Manual topics should be created directly in the `topics` table with topic_source='manual'.

**Fields**:
| Field           | Type                     | Nullable | Default | Description                 |
|-----------------|--------------------------|----------|---------|-----------------------------|
| podcast_topic_id | INTEGER (PK)            | NO       | auto    | Primary key                 |
| podcast_id      | INTEGER (FK)             | NO       | -       | Foreign key to podcasts     |
| topic_name      | VARCHAR(200)             | NO       | -       | Topic name                  |
| topic_keywords  | TEXT                     | NO       | -       | Topic keywords              |
| topic_priority  | INTEGER                  | NO       | 0       | Topic priority              |
| created_date    | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp          |

**Indexes**:
- PRIMARY KEY: `pk_podcast_topics` on (podcast_topic_id)
- UNIQUE: `uq_podcast_topic_name` on (podcast_id, topic_name)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

---

#### Table: `scheduled_episodes`
- **Type**: Table
- **Description**: Scheduled episode generation configurations

**Fields**:
| Field                  | Type                     | Nullable | Default | Description                  |
|------------------------|--------------------------|----------|---------|------------------------------|
| schedule_id            | INTEGER (PK)             | NO       | auto    | Primary key                  |
| podcast_id             | INTEGER (FK)             | NO       | -       | Foreign key to podcasts      |
| schedule_type          | VARCHAR(20)              | NO       | -       | Schedule type                |
| schedule_interval_hours | INTEGER                 | YES      | NULL    | Interval in hours            |
| schedule_time          | VARCHAR(8)               | YES      | NULL    | Time of day (HH:MM:SS)       |
| schedule_days          | VARCHAR(50)              | YES      | NULL    | Days of week                 |
| is_active              | INTEGER                  | NO       | 1       | Active status (0/1)          |
| next_run_date          | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Next run timestamp           |
| created_date           | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp           |

**Indexes**:
- PRIMARY KEY: `pk_scheduled_episodes` on (schedule_id)

**Foreign Keys**:
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

---

#### Table: `episode_publishing_jobs`
- **Type**: Table
- **Description**: Episode publishing/distribution jobs

**Fields**:
| Field              | Type                     | Nullable | Default   | Description                  |
|--------------------|--------------------------|----------|-----------|------------------------------|
| job_id             | INTEGER (PK)             | NO       | auto      | Primary key                  |
| episode_id         | INTEGER (FK)             | NO       | -         | Foreign key to episodes      |
| publish_target     | VARCHAR(100)             | NO       | -         | Publishing target platform   |
| status             | VARCHAR(20)              | NO       | -         | Job status                   |
| published_url      | TEXT                     | YES      | NULL      | Published URL                |
| publishing_metadata | JSON                    | YES      | NULL      | Publishing metadata          |
| retry_count        | INTEGER                  | NO       | 0         | Retry attempts               |
| error_message      | TEXT                     | YES      | NULL      | Error message if failed      |
| started_at         | TIMESTAMP WITH TIME ZONE | YES      | NULL      | Start timestamp              |
| completed_at       | TIMESTAMP WITH TIME ZONE | YES      | NULL      | Completion timestamp         |
| created_date       | TIMESTAMP WITH TIME ZONE | NO       | now()     | Creation timestamp           |

**Indexes**:
- PRIMARY KEY: `pk_episode_publishing_jobs` on (job_id)

**Constraints**:
- CHECK: `ck_episode_publishing_jobs_ck_publishing_job_status` - status IN ('pending', 'uploading', 'completed', 'failed')

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE

---

## Key Schema Changes from Original Design

### Major Differences

1. **Casters Table**:
   - ❌ REMOVED: `podcast_id` foreign key (casters are now global, not podcast-specific)
   - ✅ ADDED: `caster_bio` (required field)
   - ✅ CHANGED: `voice_file` → `voice_provider` + `voice_id` (supports multiple TTS providers)
   - ✅ ADDED: `voice_speed`, `voice_pitch` for fine-grained voice control

2. **RSS Sources Table**:
   - ❌ REMOVED: `podcast_id` foreign key
   - ✅ ADDED: Junction table `podcast_rss_sources` for many-to-many relationship
   - ✅ CHANGED: Column names (`name` → `rss_name`, `url` → `feed_url`, `category` → `rss_areas`)
   - ✅ CHANGED: `rss_areas` is now an ARRAY instead of single string

3. **LLM Configurations Table**:
   - ✅ CHANGED: Column names (`name` → `config_name`, `provider` → `provider_name`)
   - ❌ REMOVED: `api_key` field (security: moved to environment variables)
   - ❌ REMOVED: `frequency_penalty`, `presence_penalty` (moved to optional configs)

4. **Podcasts Table**:
   - ✅ CHANGED: `topic_keywords` ARRAY → `topic_focus` TEXT (simplified)
   - ❌ REMOVED: `episode_duration_min`, `episode_duration_max`
   - ✅ ADDED: `target_duration_minutes` (single target instead of range)
   - ✅ ADDED: `eligible_host_casters`, `eligible_guest_casters` arrays

5. **Episode Segments Table**:
   - ✅ ADDED: `participating_casters` array (deprecated - use junction table)
   - ✅ ADDED: Junction table `episode_segment_casters` for proper many-to-many relationship
   - ✅ ADDED: `llm_attempts`, `llm_cost` for generation tracking

### Sequence Naming Convention

All sequences follow the pattern: `tablename_columnname_seq`

Examples:
- `podcasts_podcast_id_seq` (NOT `podcasts_id_seq`)
- `casters_caster_id_seq` (NOT `casters_id_seq`)
- `llm_configurations_llm_config_id_seq` (NOT `llm_configurations_id_seq`)

---

## Migration Status

**Current Revision**: `962d5e257b03` (Initial schema with 38 tables)
**Migration Status**: ✅ Complete
**Schema Sync**: ✅ Documentation aligned with database

To check current migration status:
```bash
alembic current
alembic history
```

To apply migrations:
```bash
cd backend
alembic upgrade head
```

---

## Related Documentation

- **Alembic Migrations**: `backend/alembic/versions/`
- **Seed Data**: `database/seed/seed_data.sql`
- **Setup Guide**: `SETUP_VENV.md`, `INSTALL.md`
- **Architecture**: `docs/architecture.md`
- **API Design**: `docs/api-design.md`

---

**Document End**
