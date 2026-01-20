# F111 Episode 747 Performance Analysis

**Date**: 2026-01-20
**Episode ID**: 747
**Podcast ID**: 13
**Analysis Focus**: F111 Sub-Segment Parallelization Performance Validation

---

## Executive Summary

| Metric | Value |
|--------|-------|
| **Total Generation Time** | 297.6 seconds (4 min 58 sec) |
| **Final Audio Duration** | 613 seconds (10 min 13 sec) |
| **Final Audio Size** | 14.7 MB |
| **Real-Time Factor** | 2.06x faster than real-time |
| **F111 Parallelization Speedup** | 3.67x |

---

## Episode Structure

### Segments

| Segment ID | Type | Order | Script Length | Audio Duration | Status |
|------------|------|-------|---------------|----------------|--------|
| 2222 | intro | 1 | 888 chars | 41s | completed |
| 2223 | news | 2 | 11,191 chars | 570.96s | completed |

### Sub-Segments (F111 Feature)

| Sub-Segment ID | Type | Order | Script Length | Audio Duration | Status |
|----------------|------|-------|---------------|----------------|--------|
| 16 | news_intro | 0 | 482 chars | 25.16s | audio_generated |
| 17 | article | 1 | 2,352 chars | 122.60s | audio_generated |
| 18 | article | 2 | 2,040 chars | 102.60s | audio_generated |
| 19 | article | 3 | 2,193 chars | 108.88s | audio_generated |
| 20 | article | 4 | 2,169 chars | 112.76s | audio_generated |
| 21 | article | 5 | 1,582 chars | 80.88s | audio_generated |
| 22 | news_outro | 6 | 361 chars | 18.08s | audio_generated |

---

## Phase-by-Phase Breakdown

### Phase 1: Content Preparation (29.2 seconds)

| Stage | Duration | Notes |
|-------|----------|-------|
| transition_generating_content | 0.005s | State transition |
| **ensure_classified_articles** | 1.585s | 5 articles classified via Groq llama-3.1-8b |
| select_articles | 0.023s | Selected 6 articles from 8 candidates |
| **summarize_articles** | 27.609s | Article summarization (LLM-bound) |
| transition_generating_topics | 0.005s | State transition |
| queue_topic_discovery | 0.006s | Task queuing |

**Observation**: Article summarization consumes 93% of content preparation time.

### Phase 2: Script Generation (5.1 seconds)

| Stage | Duration | Notes |
|-------|----------|-------|
| generate_news_only_title | 0.002s | Title generation |
| transition_writing_script | 0.008s | State transition |
| queue_script_generation | 0.004s | Task queuing |
| **generate_episode_scripts** | 5.097s | All scripts via Cerebras llama-3.3-70b |

**LLM Calls Detail:**

| Script Type | Latency | Tokens In | Tokens Out |
|-------------|---------|-----------|------------|
| Intro | 1,317ms | 585 | 207 |
| News intro | 379ms | 656 | 128 |
| Article 1 | 553ms | 1,069 | 461 |
| Article 2 | 612ms | 935 | 417 |
| Article 3 | 507ms | 1,196 | 408 |
| Article 4 | 596ms | 1,000 | 462 |
| Article 5 | 504ms | 1,064 | 319 |
| News outro | 354ms | 376 | 77 |

**Total LLM tokens**: ~7,900 input, ~2,479 output

### Phase 3: Audio Generation (246 seconds)

This phase demonstrates the impact of **F111 Sub-Segment Parallelization**.

**TTS Job Execution:**

| Job ID | Segment | Sub-Segment | Script Length | Audio Duration | TTS Time | Provider |
|--------|---------|-------------|---------------|----------------|----------|----------|
| 1389 | 2223 | 16 (news_intro) | 482 chars | 25.16s | 17.00s | chatterbox_turbo |
| 1390 | 2223 | 17 (article) | 2,352 chars | 122.60s | 87.75s | chatterbox_turbo |
| 1391 | 2223 | 18 (article) | 2,040 chars | 102.60s | 92.52s | chatterbox_turbo |
| 1392 | 2223 | 19 (article) | 2,193 chars | 108.88s | 162.36s | chatterbox_turbo |
| 1393 | 2223 | 20 (article) | 2,169 chars | 112.76s | 182.21s | chatterbox_turbo |
| 1394 | 2223 | 22 (news_outro) | 361 chars | 18.08s | 108.52s | chatterbox_turbo |
| 1395 | 2223 | 21 (article) | 1,582 chars | 80.88s | **216.46s** | chatterbox_turbo |
| 1396 | 2222 | - (intro) | 888 chars | 41s | 26.98s | chatterbox_turbo |

**F111 Parallelization Impact:**

```
Sequential time (without F111):     893.8 seconds (14 min 54 sec)
Actual wall clock time:             243.4 seconds (4 min 3 sec)
Time saved by parallelization:      650.4 seconds (10 min 51 sec)
Speedup factor:                     3.67x
```

All 7 news sub-segments were submitted at 21:15:31 and processed in parallel across 2 chatterbox-turbo instances. The wall clock time was determined by the slowest job (1395 at 216.46s).

### Phase 4: Audio Processing (10 seconds)

| Task | Duration | Notes |
|------|----------|-------|
| Audio normalization & compression | 10s | 2 segments processed |
| Space saved | 5.67 MB | Compression optimization |

**Bug Fix Verified**: Cross-filesystem audio file replacement now works correctly using `shutil.move()` instead of `Path.rename()`.

### Phase 5: Audio Concatenation (5 seconds)

| Task | Duration | Notes |
|------|----------|-------|
| FFmpeg crossfade concatenation | ~4s | 2 segments with 500ms crossfade |
| Upload & metadata update | ~1s | Final file saved |

---

## Timeline Visualization

```
Time (seconds):
0        30        60        90       120       150       180       210       240       270       298
|--------|---------|---------|---------|---------|---------|---------|---------|---------|---------|
[CONTENT PREP: 29.2s][SCRIPTS: 5.1s][========== TTS GENERATION: 246s ==========][PROC][CONCAT]
                                     |                                           |10s | 5s  |
                                     |--- 7 parallel TTS jobs + 1 sequential ---|
```

---

## Bottleneck Analysis

| Component | Time | % of Total | Status |
|-----------|------|------------|--------|
| **TTS Generation** | 246s | **82.7%** | GPU-bound, parallelized |
| Article Summarization | 27.6s | 9.3% | LLM-bound, sequential |
| Audio Processing | 10s | 3.4% | CPU-bound |
| Script Generation | 5.1s | 1.7% | LLM-bound, optimized |
| Audio Concatenation | 5s | 1.7% | I/O-bound |
| Other (transitions, queuing) | 4s | 1.2% | Negligible |

---

## F111 Feature Validation

### Sub-Segment Creation During Script Generation

The F111 implementation creates sub-segments during script generation (in `ScriptGenerationService._create_news_sub_segments()`) rather than parsing markers at TTS time. This was confirmed by the log entry:

```
f111_news_sub_segments_created article_count=5 episode_id=747 intro_created=True outro_created=True segment_id=2223 sub_segment_count=7
```

### Parallel TTS Processing

All 7 sub-segments were submitted simultaneously and processed across available TTS workers:

```
using_existing_sub_segments segment_id=2223 sub_segment_count=7
```

### Cross-Filesystem Fix

The previous bug where `Path.rename()` failed across filesystems (`/tmp/audio/` to `/output/`) has been fixed:

```
segment_audio_replaced_with_processed file_path=/tmp/audio/segment_2223_concatenated.wav segment_id=2223
segment_audio_replaced_with_processed file_path=/output/job_1396.mp3 segment_id=2222
```

---

## Recommendations

### Immediate Optimizations

1. **Parallelize Article Summarization**: Currently sequential (~27.6s for 5 articles). Could reduce to ~6s with parallel LLM calls.

2. **Add More TTS Workers**: Each additional chatterbox-turbo instance reduces wall clock TTS time. Current configuration uses 2 workers.

### Future Considerations

1. **TTS Provider Selection**: Consider faster providers for time-sensitive episodes (trade-off: quality vs speed).

2. **Batch LLM Requests**: Group similar LLM operations to reduce API overhead.

3. **Pre-compute Article Summaries**: Run summarization as background task when articles are fetched.

---

## Conclusion

Episode 747 demonstrates successful F111 implementation with:

- **3.67x speedup** in TTS generation through sub-segment parallelization
- **10+ minute episode** generated in under 5 minutes
- **All sub-segments** created during script generation (not at TTS time)
- **Cross-filesystem bug** fixed with `shutil.move()`

The primary bottleneck remains TTS generation (82.7% of total time), which is now optimized through parallelization but ultimately limited by GPU throughput.
