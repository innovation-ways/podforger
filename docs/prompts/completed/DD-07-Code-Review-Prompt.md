# DD-07 Code Review Prompt: Topic & Script Generation

## Role & Context

**Elite Code Review Agent** reviewing **Topic & Script Generation** for PodForger. Ensure LLM-powered script creation, multi-caster dialogue, segment types, and proper script versioning.

## Required Reading

1. `docs/design/DD-07-Topic-Script-Generation.md`
2. `docs/db_datamodel.md` - episode_scripts, script_revisions, episode_segments tables
3. `docs/prompts/DD-07-Implementation-Prompt.md`

## Review Checklist

### 1. Script Generation Service (2 hours)

**Script Generator** (`backend/services/script_generator.py`):
- [ ] generate_script(episode_id) method
- [ ] Uses LLM (context='script_generation')
- [ ] Generates intro, news segments, topic segments, outro
- [ ] Assigns casters (host/guest) to each segment
- [ ] Returns structured script with dialogue

**Segment Types** (CHECK constraint):
```python
SEGMENT_TYPES = ['intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro']
```

**Script Structure**:
```json
{
  "intro": {"caster_id": 1, "text": "Welcome to..."},
  "news_segments": [
    {"article_id": 123, "caster_id": 1, "text": "Today's news..."},
    {"article_id": 124, "caster_id": 2, "text": "In other news..."}
  ],
  "topic_segments": [
    {"topic_id": 10, "caster_ids": [1, 2], "dialogue": [
      {"caster_id": 1, "text": "Let's discuss..."},
      {"caster_id": 2, "text": "I think..."}
    ]}
  ],
  "outro": {"caster_id": 1, "text": "Thanks for listening..."}
}
```

**Tests**:
- [ ] test_generate_script_success()
- [ ] test_script_structure_validation()
- [ ] test_all_segment_types_present()
- [ ] test_caster_assignment()

### 2. LLM Script Prompt Engineering (1.5 hours)

**Prompt Construction** (`backend/services/script_prompt_builder.py`):
- [ ] build_script_prompt(episode, articles, topics, casters) method
- [ ] System prompt: "You are a professional podcast scriptwriter..."
- [ ] User prompt includes:
  - Podcast title, description, tone
  - Caster names and personalities
  - Article titles and summaries
  - Topic names and descriptions
  - Target duration in minutes
  - Output format specification (JSON)

**Output Format Specification**:
- [ ] JSON structure clearly defined
- [ ] Segment types specified
- [ ] Caster assignment rules
- [ ] Dialogue formatting

**Tests**:
- [ ] test_prompt_includes_all_elements()
- [ ] test_output_format_specified()
- [ ] test_caster_personalities_included()

### 3. Episode Segment Creation (1.5 hours)

**Segment Service** (`backend/services/segment_service.py`):
- [ ] create_segments_from_script(episode_id, script_json) method
- [ ] Parses script JSON
- [ ] Creates episode_segments entries in order
- [ ] Segment fields:
  - episode_id (FK)
  - segment_type (intro, news, main_transition, topic, quick_transition, outro)
  - segment_order (1, 2, 3, ...)
  - script_text (generated dialogue)
  - estimated_duration_seconds
  - caster_id (if single caster)
  - status ('pending')

**Segment Caster Assignment**:
- [ ] For multi-caster segments (topics), creates episode_segment_casters entries
- [ ] Tracks dialogue_order for each caster in segment

**Tests**:
- [ ] test_create_segments_from_script()
- [ ] test_segment_order_assigned()
- [ ] test_segment_types_validated()
- [ ] test_multi_caster_segments()

### 4. Script Versioning (1 hour)

**Script Storage** (`backend/models/episode_script.py`):
- [ ] episode_script_id: Integer primary key
- [ ] episode_id: FK to episodes
- [ ] script_content: JSONB (full script structure)
- [ ] version_number: Integer (1, 2, 3, ...)
- [ ] created_at: TIMESTAMP
- [ ] created_by_user_id: FK to users (if manual edit)
- [ ] is_active: Boolean (current version)

**Script Revisions** (`backend/models/script_revision.py`):
- [ ] revision_id: Integer primary key
- [ ] episode_script_id: FK to episode_scripts
- [ ] change_description: TEXT
- [ ] changed_at: TIMESTAMP
- [ ] changed_by_user_id: FK to users

**Versioning Logic**:
- [ ] First script: version_number=1, is_active=true
- [ ] Regenerate script: old version is_active=false, new version is_active=true
- [ ] Version history preserved

**Tests**:
- [ ] test_script_versioning()
- [ ] test_active_version_toggling()
- [ ] test_revision_history_tracked()

### 5. Script Regeneration (1 hour)

**Regenerate Endpoint**:
- [ ] POST /episodes/{id}/regenerate-script
- [ ] Creates new script version
- [ ] Marks old version as inactive
- [ ] Recreates episode_segments with new script
- [ ] Preserves old segments for audit

**Regeneration Logic**:
- [ ] Delete old segments (or mark as inactive)
- [ ] Generate new script via LLM
- [ ] Create new segments
- [ ] Update episode status if needed

**Tests**:
- [ ] test_regenerate_script()
- [ ] test_old_version_preserved()
- [ ] test_segments_recreated()

### 6. Caster Selection for Segments (1 hour)

**Caster Assignment Logic**:
- [ ] Intro: Primary host (first in eligible_host_casters)
- [ ] News segments: Alternates between hosts
- [ ] Topic segments: Mix of hosts and guests
- [ ] Outro: Primary host

**Personality-Based Selection**:
- [ ] Reads caster personality traits from casters table
- [ ] Matches caster traits to segment type
- [ ] Example: Analytical topics → analytical caster

**Tests**:
- [ ] test_intro_outro_use_primary_host()
- [ ] test_news_segments_alternate_casters()
- [ ] test_topic_segments_include_guests()
- [ ] test_personality_matching()

### 7. Duration Estimation (1 hour)

**Estimation Algorithm**:
- [ ] Words to duration: 150 words/minute (WPM)
- [ ] Script text word count per segment
- [ ] estimated_duration_seconds = (word_count / 150) * 60

**Validation**:
- [ ] Total episode duration ±10% of target
- [ ] Warning if over/under target
- [ ] Regenerate option if far off

**Tests**:
- [ ] test_duration_estimation_accuracy()
- [ ] test_total_duration_within_target()
- [ ] test_duration_warning_triggered()

### 8. API Endpoints (30 minutes)

**Script Endpoints**:
- [ ] POST /episodes/{id}/generate-script - trigger script generation
- [ ] GET /episodes/{id}/script - get active script
- [ ] GET /episodes/{id}/scripts - list all versions
- [ ] GET /episodes/{id}/scripts/{version} - get specific version
- [ ] POST /episodes/{id}/regenerate-script - create new version
- [ ] PUT /episodes/{id}/script - manual script edit

**Segment Endpoints**:
- [ ] GET /episodes/{id}/segments - list segments in order
- [ ] GET /segments/{id} - segment details
- [ ] PUT /segments/{id} - update segment (manual edit)

### 9. Observability (30 minutes)

**Logging**:
- [ ] Script generation started: episode_id, target_duration
- [ ] Script generation completed: version_number, total_segments, duration
- [ ] Script generation failed: error_message
- [ ] Segment creation: segment_count, total_duration

**Metrics**:
- [ ] script_generation_total{podcast, status}
- [ ] script_generation_duration_seconds{podcast} (histogram)
- [ ] script_segments_created{podcast, segment_type}
- [ ] script_versions{episode} (gauge)

### 10. Error Handling (1 hour)

**Error Scenarios**:
- [ ] LLM returns invalid JSON → Retry with clearer format instruction
- [ ] Missing segment types → Regenerate script
- [ ] Duration far from target → Warning, allow manual adjustment
- [ ] Caster assignment fails → Use default host

**Tests**:
- [ ] test_invalid_json_response_retry()
- [ ] test_missing_segment_type_handling()
- [ ] test_duration_mismatch_warning()

### 11. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_script_generator.py - 15 tests
- [ ] tests/unit/test_segment_service.py - 12 tests
- [ ] tests/unit/test_script_versioning.py - 8 tests
- [ ] tests/integration/test_script_api.py - 10 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_script_generator.py -v
pytest tests/unit/test_segment_service.py -v
pytest --cov=backend/services/script_generator --cov=backend/services/segment_service --cov-report=term-missing

# Functional test
# 1. Generate script for episode
# 2. Verify all segment types present
# 3. Verify casters assigned
# 4. Verify duration estimation
# 5. Regenerate script
# 6. Verify new version created
```

## Success Criteria

1. ✅ Script generation via LLM working
2. ✅ All segment types created correctly
3. ✅ Caster assignment logical
4. ✅ Script versioning functional
5. ✅ Duration estimation accurate
6. ✅ Test coverage ≥80%

**Time**: 5-6 hours
