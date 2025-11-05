# DD-06 Code Review Prompt: Episode State & Article Selection

## Role & Context

**Elite Code Review Agent** reviewing **Episode State Machine & Article Selection** for PodForger. Ensure correct state transitions, article scoring, and episode content assembly.

## Required Reading

1. `docs/design/DD-06-Episode-State-Article-Selection.md`
2. `docs/db_datamodel.md` - episodes, episode_articles, episode_topics tables
3. `docs/prompts/DD-06-Implementation-Prompt.md`

## Review Checklist

### 1. Episode State Machine (2 hours)

**Episode States** (CHECK constraint):
```python
VALID_STATES = [
    'pending',
    'generating_content',
    'generating_topics',
    'writing_script',
    'generating_audio',
    'processing_audio',
    'concatenating_audio',
    'completed',
    'failed'
]
```

**State Transitions** (`backend/services/episode_state_machine.py`):
- [ ] transition_to(episode_id, new_status) method
- [ ] Validates transitions: pending → generating_content → generating_topics → writing_script → generating_audio → processing_audio → concatenating_audio → completed
- [ ] Invalid transitions rejected with clear error
- [ ] State changes logged with timestamp
- [ ] Status change events emitted for observability

**Allowed Transitions**:
- [ ] pending → generating_content, failed
- [ ] generating_content → generating_topics, failed
- [ ] generating_topics → writing_script, failed
- [ ] writing_script → generating_audio, failed
- [ ] generating_audio → processing_audio, failed
- [ ] processing_audio → concatenating_audio, failed
- [ ] concatenating_audio → completed, failed
- [ ] failed → pending (retry)

**Tests**:
- [ ] test_valid_state_transition()
- [ ] test_invalid_state_transition_rejected()
- [ ] test_transition_to_failed_from_any_state()
- [ ] test_retry_from_failed_to_pending()
- [ ] test_state_change_logged()

### 2. Article Selection (2 hours)

**Article Scoring** (`backend/services/article_selector.py`):
- [ ] select_articles_for_episode(episode_id, target_duration_minutes) method
- [ ] Scoring algorithm combines:
  - Classification score (60% weight)
  - Recency bonus (30% weight)
  - Diversity penalty (10% weight)
- [ ] Estimated reading time calculation (words / 150 WPM)
- [ ] Fills target duration ±10%

**Recency Calculation**:
```python
days_old = (now - published_date).days
recency_score = max(0, 1.0 - (days_old / 30))  # Decay over 30 days
```

**Diversity Scoring**:
- [ ] Penalizes multiple articles from same source
- [ ] Penalizes topically similar articles
- [ ] Ensures variety in episode content

**Tests**:
- [ ] test_article_scoring_algorithm()
- [ ] test_recency_bonus_applied()
- [ ] test_diversity_penalty_applied()
- [ ] test_target_duration_respected()
- [ ] test_reading_time_estimation()

### 3. Topic Discovery (1.5 hours)

**Topic Discovery Service** (`backend/services/topic_discovery.py`):
- [ ] discover_topics(episode_id) method
- [ ] Uses LLM (context='topic_generation')
- [ ] Analyzes selected articles
- [ ] Generates 3-5 topics per episode
- [ ] Each topic has: name, description, estimated_duration_minutes

**LLM Prompt**:
- [ ] System prompt explains task
- [ ] User prompt includes article titles and summaries
- [ ] Output format: JSON array of topics
- [ ] Example: [{"name": "AI Safety", "description": "...", "duration": 5}]

**Topic Storage**:
- [ ] Creates topic entries in topics table
- [ ] Links to episode via episode_topics junction table
- [ ] Assigns estimated_duration_minutes

**Tests**:
- [ ] test_topic_discovery_success()
- [ ] test_topic_count_range() - 3 to 5 topics
- [ ] test_topic_duration_estimation()
- [ ] test_topic_episode_linking()

### 4. Episode Content Assembly (1.5 hours)

**Content Assembly Service** (`backend/services/episode_assembler.py`):
- [ ] assemble_episode_content(episode_id) method
- [ ] Selects articles based on scoring
- [ ] Discovers topics from articles
- [ ] Creates episode_articles entries
- [ ] Creates episode_topics entries
- [ ] Validates total duration ±10% of target

**Episode Articles**:
- [ ] episode_id, article_id foreign keys
- [ ] selection_order: Integer (1, 2, 3, ...)
- [ ] selection_score: Float (final score)
- [ ] selected_at: TIMESTAMP

**Episode Topics**:
- [ ] episode_id, topic_id foreign keys
- [ ] topic_order: Integer
- [ ] estimated_duration_minutes: Integer

**Tests**:
- [ ] test_assemble_episode_content_success()
- [ ] test_article_selection_order()
- [ ] test_topic_order_assignment()
- [ ] test_duration_target_validation()

### 5. Episode Generation Task (1 hour)

**Task Handler** (`backend/workers/episode_generation_handler.py`):
- [ ] episode_generation_handler(payload) function
- [ ] Payload: {"episode_id": 123}
- [ ] State machine integration:
  1. pending → generating_content
  2. Select articles
  3. generating_content → generating_topics
  4. Discover topics
  5. generating_topics → writing_script
- [ ] Error handling: transitions to 'failed' on exception

**Tests**:
- [ ] test_episode_generation_handler_success()
- [ ] test_episode_generation_state_transitions()
- [ ] test_episode_generation_failure_handling()

### 6. API Endpoints (30 minutes)

**Episode Content Endpoints**:
- [ ] POST /episodes - create episode (status='pending')
- [ ] POST /episodes/{id}/generate - trigger content generation
- [ ] GET /episodes/{id} - episode details with articles and topics
- [ ] GET /episodes/{id}/articles - list selected articles
- [ ] GET /episodes/{id}/topics - list discovered topics
- [ ] POST /episodes/{id}/retry - retry failed episode

**Validation**:
- [ ] Episode must belong to podcast
- [ ] User must have access to podcast
- [ ] Can't trigger generation if already running

### 7. Observability (30 minutes)

**Logging**:
- [ ] State transition: old_status → new_status
- [ ] Article selection: episode_id, article_count, total_score
- [ ] Topic discovery: episode_id, topic_count
- [ ] Content assembly: episode_id, duration_minutes, articles_selected

**Metrics**:
- [ ] episode_state_transitions_total{from_state, to_state}
- [ ] episode_articles_selected{podcast} (histogram)
- [ ] episode_topics_discovered{podcast} (histogram)
- [ ] episode_duration_minutes{podcast} (histogram)
- [ ] episode_generation_failures_total{podcast, state}

### 8. Error Handling (1 hour)

**Error Scenarios**:
- [ ] No articles meet minimum score threshold → Failed with message
- [ ] LLM topic discovery fails → Retry up to 3 times
- [ ] Insufficient articles for target duration → Use all available
- [ ] State transition validation fails → Clear error message

**Tests**:
- [ ] test_insufficient_articles_handling()
- [ ] test_topic_discovery_retry()
- [ ] test_invalid_state_transition_error()

### 9. Episode Retry Logic (1 hour)

**Retry Mechanism**:
- [ ] POST /episodes/{id}/retry endpoint
- [ ] Resets status: failed → pending
- [ ] Clears previous error_message
- [ ] Re-enqueues episode_generation task
- [ ] Preserves original episode configuration

**Tests**:
- [ ] test_retry_failed_episode()
- [ ] test_retry_resets_status()
- [ ] test_retry_reenqueues_task()

### 10. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_episode_state_machine.py - 12 tests
- [ ] tests/unit/test_article_selector.py - 15 tests
- [ ] tests/unit/test_topic_discovery.py - 10 tests
- [ ] tests/integration/test_episode_generation.py - 12 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_episode_state_machine.py -v
pytest tests/unit/test_article_selector.py -v
pytest --cov=backend/services/episode --cov-report=term-missing

# Functional test
# 1. Create episode
# 2. Trigger generation
# 3. Verify state transitions
# 4. Verify articles selected
# 5. Verify topics discovered
```

## Success Criteria

1. ✅ State machine enforces valid transitions
2. ✅ Article selection algorithm working
3. ✅ Topic discovery via LLM functional
4. ✅ Episode content assembled correctly
5. ✅ Test coverage ≥80%
6. ✅ Error handling and retry logic working

**Time**: 5-6 hours
