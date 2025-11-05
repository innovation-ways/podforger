# DD-08 Code Review Prompt: Audio Generation & Processing

## Role & Context

**Elite Code Review Agent** reviewing **Audio Generation & Processing** for PodForger. Ensure robust TTS integration (VibeVoice), audio post-processing, concatenation, and S3 storage.

## Required Reading

1. `docs/design/DD-08-Audio-Generation-Processing.md`
2. `docs/db_datamodel.md` - audio_generation_jobs, segment_audio_files, episode_audio_files, audio_processing_jobs
3. `docs/prompts/DD-08-Implementation-Prompt.md`

## Review Checklist

### 1. TTS Integration - VibeVoice (2 hours)

**TTS Service** (`backend/services/tts_service.py`):
- [ ] generate_audio(text, voice_file_path, output_path) method
- [ ] Uses VibeVoice TTS engine
- [ ] Voice file: WAV format from casters table
- [ ] Output: WAV file (44.1kHz, 16-bit)
- [ ] Timeout: 60 seconds per segment

**VibeVoice Client**:
- [ ] HTTP API integration or local SDK
- [ ] Authentication (API key from environment)
- [ ] Error handling for API failures
- [ ] Retry logic (max 3 attempts)

**Tests**:
- [ ] test_generate_audio_success()
- [ ] test_tts_timeout_handling()
- [ ] test_tts_api_error_retry()
- [ ] test_voice_file_validation()

### 2. Audio Generation Jobs (1.5 hours)

**Audio Generation Service** (`backend/services/audio_generation_service.py`):
- [ ] generate_segment_audio(segment_id) method
- [ ] Creates audio_generation_job with status='running'
- [ ] Retrieves caster voice file from S3
- [ ] Calls TTS service
- [ ] Uploads generated WAV to S3
- [ ] Creates segment_audio_files entry
- [ ] Updates job status to 'completed'

**Audio Generation Job Tracking**:
- [ ] job_id, segment_id, status, created_at, completed_at
- [ ] generation_duration_seconds
- [ ] audio_duration_seconds (actual audio length)
- [ ] error_message on failure

**Tests**:
- [ ] test_generate_segment_audio()
- [ ] test_audio_job_tracking()
- [ ] test_audio_uploaded_to_s3()
- [ ] test_generation_failure_handling()

### 3. S3 Storage Integration (1.5 hours)

**S3 Service** (`backend/services/s3_service.py`):
- [ ] upload_audio(file_path, s3_key) method
- [ ] download_audio(s3_key, local_path) method
- [ ] generate_presigned_url(s3_key, expiration=86400) method
- [ ] Uses boto3 library
- [ ] Bucket: configured via environment variable
- [ ] Error handling for S3 failures

**S3 Key Structure**:
```
episodes/{episode_id}/segments/{segment_id}.wav
episodes/{episode_id}/final/episode_{episode_id}.wav
voices/{caster_id}_{timestamp}.wav
```

**Tests**:
- [ ] test_upload_audio_to_s3()
- [ ] test_download_audio_from_s3()
- [ ] test_presigned_url_generation()
- [ ] test_s3_error_handling()

### 4. Audio Post-Processing (1.5 hours)

**Audio Processing Service** (`backend/services/audio_processor.py`):
- [ ] process_segment_audio(segment_audio_file_id) method
- [ ] Applies normalization (loudness leveling)
- [ ] Applies noise reduction (if needed)
- [ ] Applies fade in/out for smooth transitions
- [ ] Uses pydub or ffmpeg

**Processing Steps**:
1. Download audio from S3
2. Normalize loudness (-16 LUFS)
3. Apply fade in (0.5 seconds)
4. Apply fade out (0.5 seconds)
5. Export processed WAV
6. Upload back to S3

**Processing Job Tracking**:
- [ ] Creates audio_processing_job with status='running'
- [ ] Tracks processing_duration_seconds
- [ ] Updates segment_audio_files with processed path

**Tests**:
- [ ] test_audio_normalization()
- [ ] test_fade_in_out_applied()
- [ ] test_processing_job_tracking()
- [ ] test_processed_audio_uploaded()

### 5. Audio Concatenation (2 hours)

**Concatenation Service** (`backend/services/audio_concatenator.py`):
- [ ] concatenate_episode_audio(episode_id) method
- [ ] Retrieves all segment audio files in segment_order
- [ ] Downloads all segments from S3
- [ ] Concatenates in order using pydub or ffmpeg
- [ ] Exports final episode WAV
- [ ] Uploads to S3
- [ ] Creates episode_audio_files entry

**Concatenation Logic**:
```python
from pydub import AudioSegment

final_audio = AudioSegment.empty()
for segment in segments_ordered:
    audio = AudioSegment.from_wav(segment.file_path)
    final_audio += audio

final_audio.export("episode.wav", format="wav")
```

**Episode Audio File**:
- [ ] episode_audio_file_id, episode_id
- [ ] audio_file_path (S3 key)
- [ ] total_duration_seconds
- [ ] file_size_bytes
- [ ] format (WAV)
- [ ] created_at

**Tests**:
- [ ] test_concatenate_episode_audio()
- [ ] test_segment_order_respected()
- [ ] test_final_duration_calculated()
- [ ] test_episode_audio_uploaded()

### 6. Background Processing Workflow (1 hour)

**Workflow Integration**:
1. Episode script completed → Trigger audio generation
2. For each segment: enqueue audio_generation task
3. Each task:
   - Generate TTS audio
   - Upload raw audio to S3
   - Enqueue audio_processing task
4. Processing tasks:
   - Download, process, upload
5. When all segments processed → Enqueue concatenation task
6. Concatenation task:
   - Download all processed segments
   - Concatenate
   - Upload final episode
7. Update episode status → 'completed'

**State Transitions**:
- [ ] writing_script → generating_audio (all segments)
- [ ] generating_audio → processing_audio (when all TTS done)
- [ ] processing_audio → concatenating_audio
- [ ] concatenating_audio → completed

**Tests**:
- [ ] test_audio_generation_workflow()
- [ ] test_parallel_segment_processing()
- [ ] test_concatenation_triggered_after_all_segments()
- [ ] test_state_transitions()

### 7. Error Handling & Retry (1 hour)

**Error Scenarios**:
- [ ] TTS API failure → Retry up to 3 times
- [ ] S3 upload failure → Retry with exponential backoff
- [ ] Processing failure → Mark job as failed, don't retry (manual fix)
- [ ] Concatenation failure → Retry once

**Orphan Detection**:
- [ ] Detect segments in 'running' state for >10 minutes
- [ ] Re-enqueue orphaned audio generation tasks

**Tests**:
- [ ] test_tts_failure_retry()
- [ ] test_s3_upload_retry()
- [ ] test_orphaned_job_detection()

### 8. API Endpoints (30 minutes)

**Audio Endpoints**:
- [ ] POST /episodes/{id}/generate-audio - trigger audio generation
- [ ] GET /episodes/{id}/audio - final episode audio details
- [ ] GET /episodes/{id}/audio/download - presigned URL for download
- [ ] GET /segments/{id}/audio - segment audio details
- [ ] GET /segments/{id}/audio/download - presigned URL

**Job Monitoring Endpoints**:
- [ ] GET /admin/audio-jobs - list audio generation jobs
- [ ] GET /admin/audio-jobs/{id} - job details
- [ ] GET /admin/processing-jobs - list audio processing jobs

### 9. Observability (30 minutes)

**Logging**:
- [ ] TTS generation started: segment_id, text_length, voice_file
- [ ] TTS generation completed: audio_duration_seconds, file_size_bytes
- [ ] Processing started: segment_audio_file_id
- [ ] Processing completed: duration
- [ ] Concatenation started: episode_id, segment_count
- [ ] Concatenation completed: total_duration_seconds, file_size_bytes

**Metrics**:
- [ ] audio_generation_total{caster, status}
- [ ] audio_generation_duration_seconds{caster} (histogram)
- [ ] audio_processing_total{status}
- [ ] audio_concatenation_total{podcast, status}
- [ ] audio_file_size_bytes{type} (histogram)
- [ ] tts_api_errors_total{error_type}

### 10. Audio Quality Validation (1 hour)

**Quality Checks**:
- [ ] Audio duration > 0 seconds
- [ ] File size reasonable (not corrupted)
- [ ] Sample rate: 44.1kHz
- [ ] Bit depth: 16-bit
- [ ] No silent segments (except transitions)

**Validation Service**:
- [ ] validate_audio_file(file_path) method
- [ ] Checks format, duration, size
- [ ] Returns quality report

**Tests**:
- [ ] test_audio_quality_validation()
- [ ] test_corrupted_file_detection()
- [ ] test_silent_segment_detection()

### 11. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_tts_service.py - 10 tests
- [ ] tests/unit/test_audio_processor.py - 12 tests
- [ ] tests/unit/test_audio_concatenator.py - 10 tests
- [ ] tests/unit/test_s3_service.py - 8 tests
- [ ] tests/integration/test_audio_workflow.py - 15 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_tts_service.py -v
pytest tests/unit/test_audio_processor.py -v
pytest tests/integration/test_audio_workflow.py -v
pytest --cov=backend/services/tts --cov=backend/services/audio --cov-report=term-missing

# Functional test
# 1. Generate audio for single segment
# 2. Verify WAV uploaded to S3
# 3. Process audio (normalization)
# 4. Concatenate all segments
# 5. Download final episode audio
# 6. Verify audio playable and quality
```

## Success Criteria

1. ✅ TTS integration (VibeVoice) working
2. ✅ Audio uploaded to S3 successfully
3. ✅ Post-processing (normalization, fades) applied
4. ✅ Concatenation produces valid episode audio
5. ✅ Error handling and retry logic working
6. ✅ Test coverage ≥80%

**Time**: 5-6 hours
