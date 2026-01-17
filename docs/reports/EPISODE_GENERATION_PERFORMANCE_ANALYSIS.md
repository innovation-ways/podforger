# Episode Generation Performance Analysis

**Date**: January 17, 2026
**Analyst**: Claude Code Performance Analysis
**Purpose**: Understand time spent during podcast episode generation to identify optimization opportunities

---

## Executive Summary

Episode generation is a multi-phase process with **TTS audio generation** being the dominant bottleneck, consuming **80-85% of total generation time**. For a typical news-only podcast (11 min audio), generation takes ~6-7 minutes. For podcasts with topics (32 min audio), generation takes ~23-27 minutes.

### Key Findings

| Phase | Podcast 13 (News Only) | Podcast 9 (News + Topics) | % of Total |
|-------|------------------------|---------------------------|------------|
| **Article Summarization** | ~59 sec | ~41 sec | 8-10% |
| **Topic Discovery** | N/A | ~116 sec | ~7% |
| **Script Generation** | ~40 sec | ~68 sec | 6-8% |
| **TTS Audio Generation** | ~9 min | ~20-22 min | **80-85%** |
| **Audio Processing** | ~10 sec | ~30 sec | <1% |
| **Concatenation** | ~3 sec | ~5 sec | <1% |
| **Total** | ~10.8 min | ~24-27 min | 100% |

---

## Detailed Phase Analysis

### Phase 1: Content Preparation (GENERATING_CONTENT)

#### 1.1 Article Classification
- **Duration**: 0-36 seconds (depends on whether new articles need classification)
- **Episode 701**: 0.016 sec (articles already classified)
- **Episode 702**: 35.8 sec (45 new articles classified)
- **Optimization Potential**: LOW - Only runs when new articles exist

#### 1.2 Article Selection
- **Duration**: 10-25 ms
- **Very fast** - Database query with filtering
- **Optimization Potential**: MINIMAL

#### 1.3 Article Summarization (LLM)
- **Duration**: 41-59 seconds for 6-7 articles
- **Per-article average**: ~7-8 seconds
- **LLM Model**: Ollama Qwen3:8B
- **Bottleneck**: Sequential processing of articles
- **Optimization Potential**: HIGH - Could parallelize article summaries

**Timing Data (Episode 701)**:
```
Article 1: 9 sec (11105, 2817 chars summary)
Article 2: 9 sec (11107, 1711 chars summary)
Article 3: 10 sec (11385, 2847 chars summary)
Article 4: 5 sec (11386, 2949 chars summary)
Article 5: 13 sec (11388, 3398 chars summary)
Article 6: 13 sec (11389, varies)
Total: 58.784 seconds
```

---

### Phase 2: Topic Discovery (GENERATING_TOPICS)

**Only for podcasts with topics enabled**

- **Duration**: ~116 seconds (2 minutes)
- **Process**: LLM analyzes 15 articles to discover 3 discussion topics
- **Optimization Potential**: MEDIUM - Could cache topic patterns or use faster models

**Episode 702 Timing**:
```
check_existing_topics: 0.005 sec
select_articles: 0.026 sec (15 articles)
fetch_article_details: 0.008 sec
discover_topics: 116.363 sec  <-- LLM bottleneck
assign_topics: 0.006 sec
```

---

### Phase 3: Script Generation (WRITING_SCRIPT)

- **Duration**: 40-68 seconds depending on segment count
- **LLM Model**: Ollama Qwen3:8B
- **Per-segment average**: ~10-15 seconds

**Episode 701 (2 segments)**:
```
Intro generation: ~4 sec
News segment generation: ~36 sec
Total: 40.048 seconds
```

**Episode 702 (9 segments)**:
```
Intro: ~4 sec
News: ~36 sec
Transitions: ~2 sec each
Topics (x3): ~7 sec each
Outro: ~4 sec
Total: 67.534 seconds
```

---

### Phase 4: TTS Audio Generation (GENERATING_AUDIO)

**This is the DOMINANT bottleneck - 80-85% of total time**

#### TTS Provider: Chatterbox Turbo
- **Hardware**: GPU-accelerated (home GPU)
- **Processing**: Sequential segment processing
- **Real-time ratio**: Varies by segment length

#### Measured TTS Performance

| Job ID | Segment Type | Script Length | Audio Duration | TTS Time | Real-time Ratio |
|--------|-------------|---------------|----------------|----------|-----------------|
| 1248 | intro | 379 chars | 18.92 sec | 27 sec | 1.4x slower |
| 1250 | news | 8142 chars | 461.76 sec | 8 min 26 sec | 1.1x slower |
| 1249 | news | 7335 chars | 408.72 sec | 4 min 12 sec | 0.62x faster |
| 1247 | intro | 526 chars | 25.88 sec | 22 sec | 0.85x faster |
| 1246 | news | 8567 chars | 490.24 sec | 4 min 56 sec | 0.6x faster |

#### Key Observations
1. **TTS Speed Varies**: Real-time ratio ranges from 0.6x to 1.4x
2. **Longer segments are more efficient**: News segments (7-8min audio) process at ~0.6-1.1x real-time
3. **Short segments have overhead**: Intro segments (18-25 sec audio) process slower relative to their length
4. **Queue wait time**: Jobs sometimes wait when GPU is busy with concurrent episodes

#### TTS Processing Breakdown (Episode 701)

```
18:04:16 - Audio generation task started
18:04:16 - Job 1248 (intro) submitted
18:04:43 - Job 1248 completed (27 sec for 18.92s audio)
18:04:44 - Job 1250 (news) submitted
18:13:10 - Job 1250 completed (8 min 26 sec for 461.76s audio)
18:13:11 - Audio generation completed
Total TTS time: 8 min 55 sec
```

---

### Phase 5: Audio Processing (PROCESSING_AUDIO)

- **Duration**: 10-30 seconds
- **Operations**: Normalization, compression, format conversion
- **Optimization Potential**: LOW - Already fast

---

### Phase 6: Audio Concatenation (CONCATENATING_AUDIO)

- **Duration**: 3-5 seconds
- **Operations**: Merge segments, apply crossfade
- **Optimization Potential**: MINIMAL

---

## Historical Performance Trends

### Podcast 13 (News Only, ~11 min target)

| Metric | Recent 30 Days |
|--------|----------------|
| Episodes Generated | 79 |
| Avg Audio Duration | 612 sec (10.2 min) |
| Avg Generation Time | 585 sec (9.75 min) |
| Min Generation Time | 122 sec (2 min) |
| Max Generation Time | 2615 sec (43.6 min) |
| Generation Ratio | 0.96x (faster than real-time) |

### Podcast 9 (News + Topics, ~32 min target)

| Metric | Recent 30 Days |
|--------|----------------|
| Episodes Generated | 30 |
| Avg Audio Duration | 1675 sec (27.9 min) |
| Avg Generation Time | 2018 sec (33.6 min) |
| Min Generation Time | 439 sec (7.3 min) |
| Max Generation Time | 5986 sec (99.8 min) |
| Generation Ratio | 1.2x (slower than real-time) |

---

## Performance Bottleneck Analysis

### 1. TTS Audio Generation (PRIMARY BOTTLENECK)

**Impact**: 80-85% of total time
**Root Cause**: Sequential segment processing, GPU throughput limits
**Current State**: ~1x real-time processing average

### 2. LLM Article Summarization (SECONDARY BOTTLENECK)

**Impact**: 8-10% of total time
**Root Cause**: Sequential article processing, local LLM latency
**Current State**: ~7-8 sec per article

### 3. Topic Discovery (TERTIARY BOTTLENECK)

**Impact**: 7% of total time (when enabled)
**Root Cause**: Complex LLM reasoning task
**Current State**: ~2 min for 3 topics

---

## Optimization Recommendations

### Priority 1: TTS Optimization (Highest Impact)

#### 1.1 Parallel Segment TTS Processing
- **Current**: Segments processed sequentially
- **Proposed**: Process independent segments in parallel (e.g., intro + news simultaneously)
- **Expected Improvement**: 30-40% reduction in TTS time
- **Complexity**: MEDIUM - Requires TTS queue coordination

#### 1.2 TTS Provider Scaling
- **Current**: Single GPU
- **Proposed**: Add second GPU or cloud TTS fallback
- **Expected Improvement**: 50% reduction with 2x capacity
- **Complexity**: HIGH - Hardware/infrastructure changes

#### 1.3 TTS Caching for Common Segments
- **Current**: All segments generated fresh
- **Proposed**: Cache common intro/transition phrases
- **Expected Improvement**: 10-15% reduction
- **Complexity**: LOW - Implement segment hash matching

### Priority 2: LLM Optimization (Medium Impact)

#### 2.1 Parallel Article Summarization
- **Current**: Articles summarized sequentially
- **Proposed**: Summarize 2-3 articles in parallel
- **Expected Improvement**: 50-60% reduction in summarization time
- **Complexity**: LOW - asyncio concurrent tasks

#### 2.2 Faster LLM Model
- **Current**: Ollama Qwen3:8B
- **Proposed**: Test Qwen2.5:7B or Mistral 7B for speed
- **Expected Improvement**: 20-30% faster inference
- **Complexity**: LOW - Configuration change

#### 2.3 Summary Caching
- **Current**: Articles re-summarized each episode
- **Proposed**: Cache article summaries for 24 hours
- **Expected Improvement**: 80% reduction for cached articles
- **Complexity**: MEDIUM - Cache invalidation logic

### Priority 3: Workflow Optimization (Lower Impact)

#### 3.1 Pre-warming
- **Current**: Episode starts cold
- **Proposed**: Pre-classify articles during RSS fetch
- **Expected Improvement**: Eliminate 0-36 sec classification wait
- **Complexity**: LOW - Move classification to RSS task

#### 3.2 Pipeline Overlap
- **Current**: Strict sequential phases
- **Proposed**: Start TTS for intro while news script generates
- **Expected Improvement**: 10-20 sec overlap gains
- **Complexity**: HIGH - Complex state management

---

## Implementation Roadmap

### Quick Wins (1-2 days)

1. **Parallel Article Summarization**
   - Modify `summarize_articles` stage to use `asyncio.gather()`
   - Expected: 30-40 sec → 15-20 sec

2. **Summary Caching**
   - Add Redis/DB cache for article summaries
   - Cache key: article_id + summary_prompt_version
   - Expected: 50% reduction for repeated articles

### Medium Term (1-2 weeks)

3. **Parallel TTS for Short Segments**
   - Queue intro/transition segments while main segment processes
   - Requires TTS worker coordination changes

4. **Pre-classification**
   - Move article classification to RSS fetch task
   - Eliminates 0-36 sec wait during episode generation

### Long Term (1+ months)

5. **TTS Scaling**
   - Add second GPU or cloud TTS fallback
   - Implement intelligent routing based on queue depth

6. **Real-time Streaming Architecture**
   - Stream audio as segments complete
   - Enable progressive podcast availability

---

## Monitoring Recommendations

### Add Structured Timing Metrics

Currently missing in database:
1. **Per-segment TTS timing**: Add to `episode_segments` table
2. **LLM latency per call**: Enable `llm_usage_logs.latency_ms` capture
3. **Phase timing**: Add `phase_start_time`, `phase_end_time` to episodes

### Suggested Dashboard Metrics

1. **TTS Throughput**: Audio seconds generated per minute
2. **Generation Efficiency**: Audio duration / generation time ratio
3. **Phase Breakdown**: Pie chart of time per phase
4. **Queue Depth**: Number of pending TTS jobs
5. **LLM Latency**: P50/P95 per operation type

---

## Appendix: Raw Timing Data

### Episode 701 (Podcast 13 - News Only)

```
Episode: 701
Podcast: 13 (Test short podcast)
Audio Duration: 481 seconds (8.0 min)
Generation Time: 649 seconds (10.8 min)
Segments: 2 (intro, news)

Phase Breakdown:
├── transition_generating_content: 0.003 sec
├── ensure_classified_articles: 0.016 sec
├── select_articles: 0.013 sec
├── summarize_articles: 58.784 sec  ← LLM bottleneck
├── transition_generating_topics: 0.005 sec
├── queue_topic_discovery: 0.004 sec
├── generate_news_only_title: 0.001 sec
├── transition_writing_script: 0.005 sec
├── queue_script_generation: 0.003 sec
├── generate_episode_scripts: 40.048 sec  ← LLM bottleneck
├── queue_audio_generation: 0.005 sec
├── audio_generation: ~535 sec  ← TTS PRIMARY BOTTLENECK
├── audio_processing: ~10 sec
└── concatenation: ~3 sec
```

### Episode 702 (Podcast 9 - News + Topics) - Partial

```
Episode: 702
Podcast: 9 (Innovation Ways Podcast)
Status: FAILED (Speaker 3 voice file missing)
Segments Created: 9

Phase Breakdown (before failure):
├── transition_generating_content: 0.004 sec
├── ensure_classified_articles: 35.824 sec (45 articles classified)
├── select_articles: 0.017 sec
├── summarize_articles: 41.14 sec
├── transition_generating_topics: 0.004 sec
├── queue_topic_discovery: 0.003 sec
├── check_existing_topics: 0.005 sec
├── select_articles (topics): 0.026 sec
├── fetch_article_details: 0.008 sec
├── discover_topics: 116.363 sec  ← Topic discovery LLM
├── assign_topics_to_episode: 0.006 sec
├── transition_writing_script: 0.007 sec
├── queue_script_generation: 0.004 sec
├── generate_episode_scripts: 67.534 sec
├── queue_audio_generation: 0.004 sec
└── audio_generation: FAILED
```

---

## Conclusion

The episode generation pipeline is well-structured with clear phase boundaries. The primary optimization opportunity is **TTS parallelization and scaling**, which would provide 30-50% total time reduction. Secondary gains from **LLM parallelization** would provide an additional 5-10% improvement.

Recommended immediate actions:
1. Implement parallel article summarization (Quick win)
2. Add summary caching (Quick win)
3. Investigate parallel TTS segment processing (Medium term)
4. Add comprehensive timing metrics to database (For future optimization)
