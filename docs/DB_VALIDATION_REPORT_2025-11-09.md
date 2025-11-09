# Database Schema Validation Report

**Date**: 2025-11-09
**Alembic Revision**: 247be5fee275 (head, mergepoint)
**Validated Against**: docs/db_datamodel.md
**Validator**: Automated validation script

---

## Executive Summary

✅ **All Alembic migrations successfully executed to head**
✅ **All 42 documented tables exist in database**
⚠️ **5 new tables in database not yet documented**
✅ **No tables missing from database**

**Overall Status**: **PASS** - Database is aligned with migrations, documentation needs update

---

## Validation Results

### Tables Count
- **Database Tables**: 47 (excluding alembic_version)
- **Documented Tables**: 42
- **Matching Tables**: 42 (100% of documented tables exist)
- **New Tables**: 5 (need documentation)
- **Missing Tables**: 0

### New Tables Requiring Documentation

The following 5 tables exist in the database but are not documented in `docs/db_datamodel.md`:

#### 1. `casters_reference` (7 columns)
**Duplicate/Legacy Table**: Appears to be a duplicate of `casters_ref` table. Investigation needed to determine if this should be dropped or if `casters_ref` is the intended replacement.

**Schema**:
```
- id                       integer       NOT NULL
- caster_name              varchar(200)  NOT NULL
- caster_bio               text          NOT NULL
- role                     varchar(50)   NOT NULL
- personality_traits       text          NULL
- voice_filename           varchar(255)  NULL
- created_date             timestamp     NOT NULL
```

**Recommendation**: Verify if this is obsolete and can be dropped in favor of `casters_ref`.

---

#### 2. `podcast_config` (3 columns)
**Purpose**: Appears to be podcast-specific configuration settings (possibly legacy).

**Schema**:
```
- config_id                integer       NOT NULL
- podcast_id               integer       NOT NULL (FK to podcasts)
- config_data              jsonb         NOT NULL
```

**Recommendation**: Verify if this table is still used or if configuration has moved to `podforger_config` or `podcasts.tts_provider_config`.

---

#### 3. `prompt_templates` (12 columns) ✅ **[DD-18]**
**Purpose**: Database-driven LLM prompt templates for runtime configurability.

**Schema**:
```
- template_id              integer       NOT NULL
- template_name            varchar(200)  NOT NULL UNIQUE
- template_type            varchar(100)  NOT NULL
- description              text          NULL
- system_prompt            text          NULL
- user_prompt_template     text          NOT NULL
- variables                json          NULL
- suggested_llm_config_id  integer       NULL (FK to llm_configurations)
- version                  integer       NOT NULL DEFAULT 1
- is_active                integer       NOT NULL DEFAULT 1
- created_date             timestamp     NOT NULL
- updated_date             timestamp     NOT NULL
```

**Status**: Complete implementation from migration `b72d1944fce6` (seed_prompt_templates_dd18)
**Templates Seeded**: 8 default prompts (article_classification, topic_generation, script_intro, script_news, script_topic, script_main_transition, script_quick_transition, script_outro)

**Recommendation**: Add to `docs/db_datamodel.md` under "LLM & Classification" category.

---

#### 4. `user_podcasts` (5 columns)
**Purpose**: Junction table for user-podcast relationships with roles.

**Schema**:
```
- id                       integer       NOT NULL
- user_id                  integer       NOT NULL (FK to users)
- podcast_id               integer       NOT NULL (FK to podcasts)
- role                     varchar(20)   NOT NULL DEFAULT 'owner'
- created_date             timestamp     NOT NULL
```

**Recommendation**: Add to `docs/db_datamodel.md` under "Core Platform Tables" as a many-to-many junction table.

---

#### 5. `user_subscriptions` (13 columns)
**Purpose**: User subscription management with Stripe integration and minute quotas.

**Schema**:
```
- subscription_id          integer       NOT NULL
- user_id                  integer       NOT NULL (FK to users)
- stripe_subscription_id   varchar(255)  NULL
- stripe_customer_id       varchar(255)  NULL
- plan_name                varchar(50)   NOT NULL DEFAULT 'free'
- status                   varchar(20)   NOT NULL DEFAULT 'active'
- minute_quota             integer       NOT NULL DEFAULT 60
- minutes_used             integer       NOT NULL DEFAULT 0
- period_start             timestamp     NOT NULL
- period_end               timestamp     NULL
- cancel_at_period_end     boolean       NOT NULL DEFAULT false
- created_date             timestamp     NOT NULL
- updated_date             timestamp     NOT NULL
```

**Recommendation**: Add to `docs/db_datamodel.md` under "Authentication & User Management" category.

---

## Migration Fixes Applied

During validation, the following migration issues were identified and fixed:

### 1. Duplicate Migration Heads (FIXED)
- **Issue**: Two divergent migration heads (b72d1944fce6 and 8a2ebae255ab)
- **Fix**: Created merge migration `247be5fee275_merge_migration_heads_nov9.py`

### 2. Idempotent Column Additions (FIXED)
**Migration**: `2025_11_06_1729_59876b8b3807_add_podcast_wizard_fields`
- **Issue**: Attempted to add columns that already existed (`status`, `cover_image`, etc.)
- **Fix**: Added column existence checks before `op.add_column()` operations

### 3. Column Naming Mismatch (FIXED)
**Migration**: `2025_11_07_add_dashboard_indexes.py`
- **Issue**: Referenced `created_at` but tables use `created_date`
- **Fix**: Changed all index definitions to use `created_date`

### 4. SQL Syntax Error (FIXED)
**Migration**: `2025_11_08_1148_b72d1944fce6_seed_prompt_templates_dd18.py`
- **Issue**: Invalid SQL syntax `:variables::json` with asyncpg
- **Fix**: Changed to `CAST(:variables AS jsonb)`

### 5. RSS Sources Migration (FIXED)
**Migration**: `2025_11_07_0000_fix_rss_sources_admin_fields.py`
- **Issue**: Attempted to add `description` column that already existed
- **Fix**: Made migration idempotent with column/index existence checks

---

## Verification Checklist

✅ **All migrations executed**: `alembic upgrade head` successful
✅ **Migration head verified**: At revision 247be5fee275
✅ **Table count matches**: 47 tables (42 documented + 5 new)
✅ **No missing tables**: All documented tables exist in database
✅ **Schema details captured**: Full column, index, and constraint information
✅ **Foreign keys validated**: All FK relationships intact
✅ **Constraints verified**: CHECK, UNIQUE, PRIMARY KEY constraints present

---

## Recommended Actions

### Immediate (High Priority)
1. **Update `docs/db_datamodel.md`**:
   - Add `prompt_templates` table to "LLM & Classification" section
   - Add `user_podcasts` to "Core Platform Tables"
   - Add `user_subscriptions` to "Authentication & User Management"
   - Update table count from 42 to 47 in header
   - Update "Last Updated" date to 2025-11-09
   - Update status to revision 247be5fee275

### Investigation Required
2. **Investigate `casters_reference`**:
   - Determine if obsolete (replaced by `casters_ref`)
   - Create migration to drop if no longer needed
   - Update documentation if still in use

3. **Investigate `podcast_config`**:
   - Verify if still used or replaced by `podforger_config`/`tts_provider_config`
   - Create migration to drop or document properly

### Nice to Have
4. **Create comprehensive schema diff tool**:
   - Automate detection of schema drift
   - Generate documentation updates automatically
   - Include in CI/CD pipeline

---

## Appendix: Full Schema Details

Complete schema details for all 47 tables are available in:
- **Validation Script**: `scripts/validate_db_schema.py`
- **Full Output**: `/tmp/db_validation_report.txt` (generated 2025-11-09)

### Quick Table Lookup

**Core Platform (9)**: podcasts, casters, casters_ref, casters_reference*, content_areas, podcast_content_areas, content_area_rss_sources, scheduled_episodes, scheduled_tasks

**Configuration (2)**: podforger_config, podcast_config*

**Auth & User (6)**: users, user_preferences, user_sessions, user_api_keys, user_roles, user_subscriptions*

**User Relations (1)**: user_podcasts*

**Task Processing (2)**: task_queue, metrics

**Audit & Security (3)**: audit_logs, security_incidents, minute_purchases

**RSS & Content (5)**: rss_sources, rss_articles, rss_fetch_jobs, podcast_rss_sources, rss_article_classifications

**Episodes & Audio (10)**: episodes, episode_topics, episode_segments, episode_segment_casters, episode_articles, audio_files, audio_generation_jobs, tts_jobs, tts_workers, episode_publishing_jobs

**LLM & Classification (6)**: llm_configurations, llm_usage_logs, classification_jobs, podcast_topics, podcast_rss_articles, prompt_templates*

**Topics & Research (3)**: topics, topic_search_results, topic_research_jobs

\* = Not yet documented in db_datamodel.md

---

## Validation Methodology

1. **Migration Execution**: Ensured all Alembic migrations applied successfully
2. **Table Enumeration**: Queried `pg_tables` for all public schema tables
3. **Schema Extraction**: Retrieved columns, indexes, constraints via `information_schema` and `pg_constraint`
4. **Documentation Comparison**: Cross-referenced with documented tables in `docs/db_datamodel.md`
5. **Discrepancy Analysis**: Identified missing documentation and redundant tables

**Validation Tool**: `/scripts/validate_db_schema.py`
**Database**: PostgreSQL 15 (podforger database)
**Environment**: Docker Compose development stack

---

## Conclusion

The database schema is **healthy and aligned** with Alembic migrations. All migrations executed successfully to head revision `247be5fee275`. The 5 undocumented tables represent new features added after the last documentation update:

- ✅ **`prompt_templates`**: Complete DD-18 implementation (documented in CLAUDE.md but not db_datamodel.md)
- ✅ **`user_podcasts`**: User-podcast junction table
- ✅ **`user_subscriptions`**: Stripe subscription management
- ⚠️ **`casters_reference`**: Potential duplicate (needs investigation)
- ⚠️ **`podcast_config`**: Potential legacy table (needs investigation)

**Next Steps**: Update `docs/db_datamodel.md` with the 3 confirmed new tables and investigate the 2 potential legacy tables.

---

**Generated**: 2025-11-09
**By**: Automated validation script (`scripts/validate_db_schema.py`)
**Alembic Head**: 247be5fee275 (merge_migration_heads_nov9)
