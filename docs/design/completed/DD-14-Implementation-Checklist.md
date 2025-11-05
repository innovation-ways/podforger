# DD-14 Implementation Checklist

**Related Document**: DD-14-TTS-Service-Extraction.md
**Methodology**: Test-Driven Development (TDD) with RED-GREEN-REFACTOR
**Coverage Target**: 80%+ for all new code
**Implementation Timeline**: 4 weeks (4 phases)

---

## Implementation Phases

### Phase 1: Core TTS Service Development (Week 1)
**Goal**: Implement core TTS service components with full test coverage

### Phase 2: Worker and Database Integration (Week 2)
**Goal**: Implement worker loop, database integration, and segment processing

### Phase 3: Backend Migration (Week 3)
**Goal**: Remove TTS code from backend, update dependencies

### Phase 4: Production Validation (Week 4)
**Goal**: Deploy to production, monitor, and validate

---

## Phase 1: Core TTS Service Development

### Task 1.1: Project Structure and Configuration
**Estimated Time**: 2 hours
**TDD Stage**: SETUP

#### 🔴 RED - Write Failing Tests
```python
# tests/unit/test_settings.py
def test_settings_loads_from_env():
    """Settings should load from environment variables"""
    os.environ['DATABASE_URL'] = 'postgresql://test'
    settings = Settings()
    assert settings.DATABASE_URL == 'postgresql://test'

def test_settings_validates_required_fields():
    """Settings should raise error if required fields missing"""
    with pytest.raises(ValidationError):
        Settings(DATABASE_URL=None)
```

#### 🟢 GREEN - Implement
```bash
# 1. Create directory structure
mkdir -p tts_service/{core,worker,db,storage,config,utils,tests/{unit,integration}}

# 2. Create files
touch tts_service/{core,worker,db,storage,config,utils,tests}/__init__.py
touch tts_service/config/settings.py
touch tts_service/requirements.txt
touch tts_service/Dockerfile
touch tts_service/docker-compose.yml

# 3. Implement config/settings.py
# (See DD-14 for implementation details)

# 4. Run tests
pytest tests/unit/test_settings.py
```

#### 🔵 REFACTOR - Clean Up
- Add type hints
- Add docstrings
- Validate all required fields

#### ✅ Acceptance Criteria
- [ ] Directory structure matches DD-14 specification
- [ ] Settings class loads from environment variables
- [ ] Settings validates required fields
- [ ] Tests pass with 100% coverage

---

### Task 1.2: VibeVoice Client
**Estimated Time**: 8 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# tests/unit/test_vibevoice_client.py

@pytest.mark.asyncio
async def test_vibevoice_client_initialization():
    """VibeVoice client should initialize and load models"""
    client = VibeVoiceClient(models_dir='/models', voices_dir='/voices')
    await client.initialize()

    assert client.is_initialized
    assert client.model is not None
    assert client.processor is not None
    assert len(client.available_voices) > 0

@pytest.mark.asyncio
async def test_vibevoice_generate_single_speaker():
    """Should generate audio for single-speaker script"""
    client = VibeVoiceClient(models_dir='/models', voices_dir='/voices')
    await client.initialize()

    script = "Speaker 0: Hello, this is a test."
    audio_path, metadata = await client.generate(
        script=script,
        voice_files=['test_voice'],
        num_speakers=1
    )

    assert Path(audio_path).exists()
    assert metadata['duration'] > 0
    assert metadata['num_speakers'] == 1
    assert audio_path.endswith('.wav')

@pytest.mark.asyncio
async def test_vibevoice_generate_multi_speaker():
    """Should generate audio for multi-speaker script"""
    client = VibeVoiceClient(models_dir='/models', voices_dir='/voices')
    await client.initialize()

    script = """
    Speaker 0: Hello!
    Speaker 1: Hi there!
    Speaker 0: How are you?
    """
    audio_path, metadata = await client.generate(
        script=script,
        voice_files=['voice1', 'voice2'],
        num_speakers=2
    )

    assert Path(audio_path).exists()
    assert metadata['duration'] > 0
    assert metadata['num_speakers'] == 2

@pytest.mark.asyncio
async def test_vibevoice_voice_not_found():
    """Should raise error if voice file not found"""
    client = VibeVoiceClient(models_dir='/models', voices_dir='/voices')
    await client.initialize()

    with pytest.raises(ValueError, match="Voice .* not found"):
        await client.generate(
            script="Speaker 0: Test",
            voice_files=['nonexistent_voice'],
            num_speakers=1
        )
```

#### 🟢 GREEN - Implement
```python
# tts_service/core/vibevoice_client.py
# (Implement based on POC code and DD-14 specifications)
```

#### 🔵 REFACTOR - Clean Up
- Extract audio reading to utility function
- Add proper error messages
- Optimize GPU memory usage

#### ✅ Acceptance Criteria
- [ ] VibeVoice client initializes successfully
- [ ] Single-speaker generation works
- [ ] Multi-speaker generation works
- [ ] Handles missing voice files gracefully
- [ ] Tests pass with 85%+ coverage
- [ ] GPU memory usage is reasonable (<50% for 1.5B model)

---

### Task 1.3: Audio Processor (FFmpeg)
**Estimated Time**: 4 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# tests/unit/test_audio_processor.py

def test_audio_processor_normalize(tmp_path):
    """Should normalize audio loudness"""
    processor = AudioProcessor()

    # Create test WAV file
    test_wav = create_test_audio_file(tmp_path / "test.wav")

    # Process
    output_mp3 = processor.process(
        input_file=str(test_wav),
        normalize=True,
        target_loudness=-16.0,
        bitrate='192k'
    )

    assert Path(output_mp3).exists()
    assert output_mp3.endswith('.mp3')

    # Verify loudness (requires ffmpeg-python or subprocess check)
    loudness = get_audio_loudness(output_mp3)
    assert -17.0 < loudness < -15.0  # Within 1 LUFS of target

def test_audio_processor_convert_to_mp3(tmp_path):
    """Should convert WAV to MP3"""
    processor = AudioProcessor()
    test_wav = create_test_audio_file(tmp_path / "test.wav")

    output_mp3 = processor.process(
        input_file=str(test_wav),
        normalize=False,
        format='mp3',
        bitrate='128k'
    )

    assert Path(output_mp3).exists()
    assert output_mp3.endswith('.mp3')

def test_audio_processor_get_duration(tmp_path):
    """Should get audio duration correctly"""
    processor = AudioProcessor()
    test_wav = create_test_audio_file(tmp_path / "test.wav", duration_sec=5.0)

    duration = processor.get_duration(str(test_wav))

    assert 4.9 < duration < 5.1  # Allow small variance

def test_audio_processor_ffmpeg_not_installed():
    """Should raise clear error if FFmpeg not installed"""
    processor = AudioProcessor()

    with patch('subprocess.run', side_effect=FileNotFoundError):
        with pytest.raises(RuntimeError, match="FFmpeg not found"):
            processor.process(input_file='test.wav')
```

#### 🟢 GREEN - Implement
```python
# tts_service/core/audio_processor.py
# (Implement based on DD-14 specifications)
```

#### 🔵 REFACTOR - Clean Up
- Extract FFmpeg command building to separate method
- Add timeout handling
- Improve error messages

#### ✅ Acceptance Criteria
- [ ] Audio normalization works correctly (within ±1 LUFS)
- [ ] WAV to MP3 conversion works
- [ ] Duration calculation is accurate
- [ ] Handles FFmpeg errors gracefully
- [ ] Tests pass with 80%+ coverage

---

### Task 1.4: Episode Concatenator
**Estimated Time**: 6 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# tests/unit/test_episode_concatenator.py

def test_concatenate_single_segment(tmp_path):
    """Should copy single segment without crossfade"""
    concatenator = EpisodeConcatenator()

    segment_mp3 = create_test_audio_file(tmp_path / "segment1.mp3", duration_sec=10.0)
    output_path = str(tmp_path / "final.mp3")

    segments = [
        {'audio_file_path': str(segment_mp3), 'crossfade_duration_ms': 500}
    ]

    final_path, duration = concatenator.concatenate(
        episode_id=1,
        segments=segments,
        output_path=output_path
    )

    assert Path(final_path).exists()
    assert 9.5 < duration < 10.5

def test_concatenate_multiple_segments_with_crossfade(tmp_path):
    """Should concatenate multiple segments with crossfades"""
    concatenator = EpisodeConcatenator()

    # Create 3 test segments
    segment1 = create_test_audio_file(tmp_path / "seg1.mp3", duration_sec=5.0)
    segment2 = create_test_audio_file(tmp_path / "seg2.mp3", duration_sec=5.0)
    segment3 = create_test_audio_file(tmp_path / "seg3.mp3", duration_sec=5.0)

    output_path = str(tmp_path / "final.mp3")

    segments = [
        {'audio_file_path': str(segment1), 'crossfade_duration_ms': 500},
        {'audio_file_path': str(segment2), 'crossfade_duration_ms': 500},
        {'audio_file_path': str(segment3), 'crossfade_duration_ms': 500},
    ]

    final_path, duration = concatenator.concatenate(
        episode_id=1,
        segments=segments,
        output_path=output_path
    )

    assert Path(final_path).exists()
    # Duration should be ~14s (15s total - 1s crossfades)
    assert 13.5 < duration < 14.5

def test_concatenate_with_different_crossfade_durations(tmp_path):
    """Should support different crossfade durations per segment"""
    concatenator = EpisodeConcatenator()

    segment1 = create_test_audio_file(tmp_path / "seg1.mp3", duration_sec=5.0)
    segment2 = create_test_audio_file(tmp_path / "seg2.mp3", duration_sec=5.0)
    segment3 = create_test_audio_file(tmp_path / "seg3.mp3", duration_sec=5.0)

    output_path = str(tmp_path / "final.mp3")

    segments = [
        {'audio_file_path': str(segment1), 'crossfade_duration_ms': 300},  # 0.3s
        {'audio_file_path': str(segment2), 'crossfade_duration_ms': 700},  # 0.7s
        {'audio_file_path': str(segment3), 'crossfade_duration_ms': 500},  # 0.5s
    ]

    final_path, duration = concatenator.concatenate(
        episode_id=1,
        segments=segments,
        output_path=output_path
    )

    assert Path(final_path).exists()
    # Duration should be ~13.5s (15s - 1.5s crossfades)
    assert 13.0 < duration < 14.0

def test_concatenate_missing_segment_file():
    """Should raise error if segment file missing"""
    concatenator = EpisodeConcatenator()

    segments = [
        {'audio_file_path': '/nonexistent/file.mp3', 'crossfade_duration_ms': 500}
    ]

    with pytest.raises(RuntimeError, match="Segment file not found"):
        concatenator.concatenate(
            episode_id=1,
            segments=segments,
            output_path='/tmp/final.mp3'
        )
```

#### 🟢 GREEN - Implement
```python
# tts_service/core/episode_concatenator.py
# (Implement based on DD-14 specifications)
```

#### 🔵 REFACTOR - Clean Up
- Extract FFmpeg filter building to method
- Add progress callbacks (optional)
- Optimize for large episode counts

#### ✅ Acceptance Criteria
- [ ] Single segment concatenation works (copy)
- [ ] Multi-segment concatenation with crossfades works
- [ ] Different crossfade durations per segment supported
- [ ] Handles missing files gracefully
- [ ] Tests pass with 80%+ coverage
- [ ] Duration calculations are accurate

---

### Task 1.5: File Storage (Local)
**Estimated Time**: 3 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# tests/unit/test_file_storage.py

def test_file_storage_save(tmp_path):
    """Should save file to correct location"""
    storage = FileStorage(output_dir=tmp_path)

    # Create source file
    source_file = tmp_path / "source.mp3"
    source_file.write_text("test content")

    # Save with relative path
    relative_path = "podcast_1/episode_123/segment_456.mp3"
    saved_path = storage.save(str(source_file), relative_path)

    assert Path(saved_path).exists()
    assert "podcast_1/episode_123/segment_456.mp3" in saved_path

def test_file_storage_creates_directories(tmp_path):
    """Should create nested directories if they don't exist"""
    storage = FileStorage(output_dir=tmp_path)

    source_file = tmp_path / "source.mp3"
    source_file.write_text("test")

    relative_path = "deep/nested/path/file.mp3"
    saved_path = storage.save(str(source_file), relative_path)

    assert Path(saved_path).exists()
    assert Path(saved_path).parent.name == "path"

def test_file_storage_get_url():
    """Should generate correct URL for file"""
    storage = FileStorage(output_dir=Path("/output"))

    url = storage.get_url("podcast_1/episode_123/final.mp3")

    assert "podcast_1/episode_123/final.mp3" in url
    assert url.startswith("http://") or url.startswith("file://")

def test_file_storage_source_file_not_found(tmp_path):
    """Should raise error if source file doesn't exist"""
    storage = FileStorage(output_dir=tmp_path)

    with pytest.raises(FileNotFoundError):
        storage.save("/nonexistent/file.mp3", "output.mp3")
```

#### 🟢 GREEN - Implement
```python
# tts_service/storage/file_storage.py
# (Implement based on DD-14 specifications)
```

#### 🔵 REFACTOR - Clean Up
- Add file copy progress for large files (optional)
- Add file existence checks
- Validate paths to prevent directory traversal

#### ✅ Acceptance Criteria
- [ ] File saving works correctly
- [ ] Creates nested directories automatically
- [ ] URL generation works
- [ ] Handles missing source files gracefully
- [ ] Tests pass with 80%+ coverage

---

## Phase 2: Worker and Database Integration

### Task 2.1: Database Connection and Models
**Estimated Time**: 4 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# tests/unit/test_database.py

@pytest.mark.asyncio
async def test_database_connection():
    """Should connect to database successfully"""
    db = Database(database_url="postgresql://test:test@localhost/test_db")

    is_connected = await db.check_connection()

    assert is_connected

@pytest.mark.asyncio
async def test_database_fetch_one(test_db):
    """Should fetch single row"""
    result = await test_db.fetch_one("SELECT 1 as num")

    assert result['num'] == 1

@pytest.mark.asyncio
async def test_database_fetch_all(test_db):
    """Should fetch multiple rows"""
    results = await test_db.fetch_all("""
        SELECT * FROM (VALUES (1, 'a'), (2, 'b')) AS t(id, name)
    """)

    assert len(results) == 2
    assert results[0]['id'] == 1

@pytest.mark.asyncio
async def test_database_execute(test_db):
    """Should execute write query"""
    await test_db.execute("""
        CREATE TEMP TABLE test_table (id INT, name TEXT)
    """)

    await test_db.execute("""
        INSERT INTO test_table VALUES (1, 'test')
    """)

    result = await test_db.fetch_one("SELECT * FROM test_table")
    assert result['name'] == 'test'

@pytest.mark.asyncio
async def test_database_transaction(test_db):
    """Should support transactions"""
    async with test_db.transaction() as tx:
        await tx.execute("CREATE TEMP TABLE test (id INT)")
        await tx.execute("INSERT INTO test VALUES (1)")
        await tx.commit()

    result = await test_db.fetch_one("SELECT * FROM test")
    assert result['id'] == 1
```

#### 🟢 GREEN - Implement
```python
# tts_service/db/database.py
# (Implement using asyncpg or SQLAlchemy async)
```

#### 🔵 REFACTOR - Clean Up
- Add connection pooling
- Add retry logic for transient failures
- Add query logging (debug mode)

#### ✅ Acceptance Criteria
- [ ] Database connection works
- [ ] Fetch operations work (single row, multiple rows)
- [ ] Execute operations work
- [ ] Transactions work correctly
- [ ] Tests pass with 80%+ coverage
- [ ] Connection pooling is configured

---

### Task 2.2: Database Migration (Progress Tracking Columns)
**Estimated Time**: 2 hours
**TDD Stage**: MIGRATION

#### Migration Script
```python
# backend/database/migrations/versions/014_add_segment_progress.py

"""Add progress tracking to episode_segments

Revision ID: 014
Revises: 013
Create Date: 2025-10-28
"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Add new columns
    op.add_column('episode_segments',
        sa.Column('processing_stage', sa.String(50), server_default='queued')
    )
    op.add_column('episode_segments',
        sa.Column('progress_percent', sa.Integer, server_default='0')
    )
    op.add_column('episode_segments',
        sa.Column('retry_count', sa.Integer, server_default='0')
    )
    op.add_column('episode_segments',
        sa.Column('last_updated', sa.TIMESTAMP, server_default=sa.func.now())
    )

    # Add check constraint
    op.create_check_constraint(
        'progress_percent_range',
        'episode_segments',
        'progress_percent >= 0 AND progress_percent <= 100'
    )

    # Add indexes
    op.create_index(
        'idx_episode_segments_pending',
        'episode_segments',
        ['status', 'episode_id', 'sequence_number'],
        postgresql_where=sa.text("status = 'pending'")
    )

    op.create_index(
        'idx_episode_segments_episode_status',
        'episode_segments',
        ['episode_id', 'status']
    )

def downgrade():
    op.drop_index('idx_episode_segments_episode_status')
    op.drop_index('idx_episode_segments_pending')
    op.drop_constraint('progress_percent_range', 'episode_segments')
    op.drop_column('episode_segments', 'last_updated')
    op.drop_column('episode_segments', 'retry_count')
    op.drop_column('episode_segments', 'progress_percent')
    op.drop_column('episode_segments', 'processing_stage')
```

#### Test Migration
```bash
# Apply migration
alembic upgrade head

# Verify columns exist
psql podforger -c "\d episode_segments"

# Test downgrade
alembic downgrade -1

# Re-apply
alembic upgrade head
```

#### ✅ Acceptance Criteria
- [ ] Migration applies successfully
- [ ] All columns created with correct types
- [ ] Check constraint works (progress_percent 0-100)
- [ ] Indexes created
- [ ] Downgrade works correctly
- [ ] Existing data not affected

---

### Task 2.3: Segment Processor
**Estimated Time**: 10 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# tests/integration/test_segment_processor.py

@pytest.mark.asyncio
async def test_poll_for_work_no_segments(test_db):
    """Should return None when no pending segments"""
    processor = SegmentProcessor(
        vibevoice=mock_vibevoice,
        audio_processor=mock_audio_processor,
        concatenator=mock_concatenator,
        storage=mock_storage,
        db=test_db
    )

    segment = await processor.poll_for_work()

    assert segment is None

@pytest.mark.asyncio
async def test_poll_for_work_pending_segment(test_db):
    """Should return pending segment and update status"""
    # Create test segment
    await test_db.execute("""
        INSERT INTO episode_segments (
            episode_id, segment_type, script_content, sequence_number,
            participating_casters, status
        ) VALUES (1, 'intro', 'Speaker 0: Test', 1, '{"CASTER_1": 1}', 'pending')
    """)

    processor = SegmentProcessor(...)
    segment = await processor.poll_for_work()

    assert segment is not None
    assert segment['status'] == 'pending'  # Before commit

    # Check database was updated
    updated = await test_db.fetch_one("""
        SELECT status, processing_stage FROM episode_segments WHERE id = %s
    """, segment['id'])

    assert updated['status'] == 'generating'
    assert updated['processing_stage'] == 'vibevoice_generation'

@pytest.mark.asyncio
async def test_process_segment_complete_pipeline(test_db, tmp_path):
    """Should process segment through complete pipeline"""
    # Setup test segment
    segment = await create_test_segment(test_db, episode_id=1)

    # Setup mocks
    vibevoice_mock = AsyncMock()
    vibevoice_mock.generate.return_value = (
        str(tmp_path / "audio.wav"),
        {"duration": 10.5}
    )

    audio_processor_mock = Mock()
    audio_processor_mock.process.return_value = str(tmp_path / "audio.mp3")
    audio_processor_mock.get_duration.return_value = 10.5

    storage_mock = Mock()
    storage_mock.save.return_value = "/output/podcast_1/episode_1/segment_intro_1.mp3"

    processor = SegmentProcessor(
        vibevoice=vibevoice_mock,
        audio_processor=audio_processor_mock,
        concatenator=mock_concatenator,
        storage=storage_mock,
        db=test_db
    )

    await processor.process_segment(segment)

    # Verify database updated
    result = await test_db.fetch_one("""
        SELECT status, progress_percent, audio_file_path, audio_duration_seconds
        FROM episode_segments WHERE id = %s
    """, segment['id'])

    assert result['status'] == 'completed'
    assert result['progress_percent'] == 100
    assert result['audio_file_path'] == "/output/podcast_1/episode_1/segment_intro_1.mp3"
    assert result['audio_duration_seconds'] == 10.5

@pytest.mark.asyncio
async def test_process_segment_vibevoice_error(test_db):
    """Should handle VibeVoice errors with retry logic"""
    segment = await create_test_segment(test_db)

    vibevoice_mock = AsyncMock()
    vibevoice_mock.generate.side_effect = RuntimeError("VibeVoice failed")

    processor = SegmentProcessor(
        vibevoice=vibevoice_mock,
        audio_processor=mock_audio_processor,
        concatenator=mock_concatenator,
        storage=mock_storage,
        db=test_db
    )

    with pytest.raises(RuntimeError):
        await processor.process_segment(segment)

    # Verify retry logic was invoked
    result = await test_db.fetch_one("""
        SELECT status, retry_count, error_message
        FROM episode_segments WHERE id = %s
    """, segment['id'])

    # Should reset to pending for retry
    assert result['status'] == 'pending'
    assert result['retry_count'] == 1
    assert "VibeVoice failed" in result['error_message']

@pytest.mark.asyncio
async def test_check_episode_completion_triggers_concatenation(test_db):
    """Should trigger episode concatenation when all segments done"""
    episode_id = 1

    # Create episode with 3 segments
    await create_test_episode(test_db, episode_id=episode_id, num_segments=3)

    # Mark all segments as completed
    await test_db.execute("""
        UPDATE episode_segments
        SET status = 'completed',
            audio_file_path = 'test.mp3',
            audio_duration_seconds = 10.0
        WHERE episode_id = %s
    """, episode_id)

    concatenator_mock = Mock()
    concatenator_mock.concatenate.return_value = ("/output/final.mp3", 30.0)

    processor = SegmentProcessor(
        vibevoice=mock_vibevoice,
        audio_processor=mock_audio_processor,
        concatenator=concatenator_mock,
        storage=mock_storage,
        db=test_db
    )

    await processor._check_episode_completion(episode_id)

    # Verify concatenation was called
    concatenator_mock.concatenate.assert_called_once()

    # Verify episode updated
    episode = await test_db.fetch_one("""
        SELECT status, audio_file_path, total_duration_seconds
        FROM episodes WHERE id = %s
    """, episode_id)

    assert episode['status'] == 'completed'
    assert episode['audio_file_path'] == "/output/final.mp3"
    assert episode['total_duration_seconds'] == 30.0
```

#### 🟢 GREEN - Implement
```python
# tts_service/worker/segment_processor.py
# (Implement based on DD-14 specifications)
```

#### 🔵 REFACTOR - Clean Up
- Extract database queries to separate methods
- Add progress update batching (optional)
- Add detailed logging

#### ✅ Acceptance Criteria
- [ ] Poll for work returns pending segments
- [ ] Complete pipeline works (generate → process → save → update DB)
- [ ] Error handling with retry logic works
- [ ] Episode concatenation triggers when all segments done
- [ ] Tests pass with 80%+ coverage
- [ ] Database transactions are handled correctly

---

### Task 2.4: Worker Main Loop
**Estimated Time**: 4 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# tests/integration/test_worker_main.py

@pytest.mark.asyncio
async def test_worker_loop_processes_segment(test_db):
    """Worker loop should pick up and process pending segment"""
    # Create pending segment
    await create_test_segment(test_db, status='pending')

    # Run worker for 1 iteration
    worker = create_test_worker(test_db, iterations=1)
    await worker.run_once()

    # Verify segment was processed
    result = await test_db.fetch_one("""
        SELECT status FROM episode_segments LIMIT 1
    """)

    assert result['status'] == 'completed'

@pytest.mark.asyncio
async def test_worker_loop_sleeps_when_no_work(test_db):
    """Worker should sleep when no pending segments"""
    worker = create_test_worker(test_db)

    start_time = time.time()
    await worker.run_once()  # No segments
    elapsed = time.time() - start_time

    # Should sleep for ~5 seconds
    assert 4 < elapsed < 6

@pytest.mark.asyncio
async def test_worker_handles_errors_gracefully(test_db):
    """Worker should handle errors without crashing"""
    # Create segment that will fail
    await create_test_segment(test_db, status='pending')

    # Mock VibeVoice to fail
    worker = create_test_worker(test_db, vibevoice_should_fail=True)

    # Should not raise exception
    await worker.run_once()

    # Segment should be marked for retry
    result = await test_db.fetch_one("""
        SELECT status, retry_count FROM episode_segments LIMIT 1
    """)

    assert result['status'] == 'pending'
    assert result['retry_count'] == 1
```

#### 🟢 GREEN - Implement
```python
# tts_service/worker/main.py
# (Implement based on DD-14 specifications)
```

#### 🔵 REFACTOR - Clean Up
- Add graceful shutdown handling
- Add metrics tracking
- Add health check endpoint

#### ✅ Acceptance Criteria
- [ ] Worker loop runs continuously
- [ ] Processes pending segments
- [ ] Sleeps when no work available
- [ ] Handles errors gracefully without crashing
- [ ] Tests pass with 80%+ coverage
- [ ] Graceful shutdown works

---

### Task 2.5: Docker Configuration
**Estimated Time**: 4 hours
**TDD Stage**: SETUP

#### Dockerfile Testing
```bash
# Test Dockerfile builds
docker build -t podforger-tts:test .

# Test image runs
docker run --rm podforger-tts:test python3 -c "import torch; print(torch.cuda.is_available())"

# Test with GPU
docker run --rm --gpus all podforger-tts:test nvidia-smi
```

#### docker-compose Testing
```bash
# Test docker-compose builds
docker-compose build

# Test services start
docker-compose up -d

# Check logs
docker-compose logs tts-service

# Test database connection
docker-compose exec tts-service python3 -c "
from db.database import Database
db = Database('postgresql://podforger:dev_password@postgres:5432/podforger')
print('Connection test: OK')
"

# Cleanup
docker-compose down
```

#### ✅ Acceptance Criteria
- [ ] Dockerfile builds successfully
- [ ] Image contains all dependencies
- [ ] GPU is accessible in container
- [ ] docker-compose starts all services
- [ ] TTS service can connect to PostgreSQL
- [ ] Volume mounts work (/models, /voices, /output)

---

## Phase 3: Backend Migration

### Task 3.1: Remove TTS Code from Backend
**Estimated Time**: 4 hours
**TDD Stage**: DELETION

#### Files to Delete
```bash
# Delete TTS-related service files
rm backend/app/services/vibevoice_client.py
rm backend/app/services/audio_storage_service.py
rm backend/app/services/audio_generation_service.py
rm backend/app/services/audio_processing_service.py
rm backend/app/services/audio_concatenation_service.py

# Delete TTS API endpoints
rm backend/app/api/v1/audio.py

# Delete TTS tasks
rm backend/app/tasks/audio_tasks.py
```

#### Update Dependencies
```bash
# backend/requirements.txt
# Remove:
# - VibeVoice dependencies
# - librosa
# - soundfile
# - pydub

# backend/Dockerfile
# Remove FFmpeg installation
```

#### Test Backend Still Works
```bash
# Run backend tests (should pass without TTS code)
pytest backend/tests/

# Start backend server
uvicorn backend.app.main:app --reload

# Test episode creation (should write status='pending')
curl -X POST http://localhost:8000/api/episodes \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1, "date": "2025-10-28"}'
```

#### ✅ Acceptance Criteria
- [ ] All TTS files removed from backend
- [ ] Backend tests pass
- [ ] Backend starts without errors
- [ ] Episode creation works (writes status='pending')
- [ ] No TTS-related imports remain in backend code

---

### Task 3.2: Add Progress Query Endpoint to Backend
**Estimated Time**: 3 hours
**TDD Stage**: RED → GREEN → REFACTOR

#### 🔴 RED - Write Failing Tests
```python
# backend/tests/api/test_episodes.py

@pytest.mark.asyncio
async def test_get_episode_progress(client, test_db):
    """Should return episode progress with segment details"""
    # Create episode with 3 segments
    episode_id = await create_test_episode(test_db, num_segments=3)

    # Mark first 2 segments as completed
    await test_db.execute("""
        UPDATE episode_segments
        SET status = 'completed', progress_percent = 100
        WHERE episode_id = %s AND sequence_number <= 2
    """, episode_id)

    # Third segment is generating
    await test_db.execute("""
        UPDATE episode_segments
        SET status = 'generating', processing_stage = 'vibevoice_generation',
            progress_percent = 45
        WHERE episode_id = %s AND sequence_number = 3
    """, episode_id)

    response = await client.get(f"/api/episodes/{episode_id}/progress")

    assert response.status_code == 200
    data = response.json()

    assert data['episode_id'] == episode_id
    assert data['overall_progress'] == pytest.approx(66.7, abs=0.1)  # 2/3 completed
    assert data['total_segments'] == 3
    assert data['completed_segments'] == 2

    # Check segment details
    segments = data['segments']
    assert len(segments) == 3
    assert segments[0]['status'] == 'completed'
    assert segments[2]['status'] == 'generating'
    assert segments[2]['processing_stage'] == 'vibevoice_generation'
    assert segments[2]['progress_percent'] == 45
```

#### 🟢 GREEN - Implement
```python
# backend/app/api/v1/episodes.py

@router.get("/{episode_id}/progress")
async def get_episode_progress(episode_id: int, db: Database = Depends(get_db)):
    """Get episode generation progress"""
    segments = await db.fetch_all("""
        SELECT
            id, segment_type, sequence_number, status,
            processing_stage, progress_percent,
            audio_duration_seconds, error_message
        FROM episode_segments
        WHERE episode_id = %s
        ORDER BY sequence_number
    """, episode_id)

    total_segments = len(segments)
    completed_segments = sum(1 for s in segments if s['status'] == 'completed')
    overall_progress = (completed_segments / total_segments * 100) if total_segments > 0 else 0

    return {
        "episode_id": episode_id,
        "overall_progress": overall_progress,
        "total_segments": total_segments,
        "completed_segments": completed_segments,
        "segments": segments
    }
```

#### 🔵 REFACTOR - Clean Up
- Add caching for progress queries
- Add WebSocket support for real-time updates (optional)

#### ✅ Acceptance Criteria
- [ ] Progress endpoint returns correct data
- [ ] Overall progress calculation is accurate
- [ ] Segment details include all relevant fields
- [ ] Tests pass with 80%+ coverage

---

## Phase 4: Production Validation

### Task 4.1: End-to-End Testing
**Estimated Time**: 6 hours
**TDD Stage**: E2E

#### Test Scenarios

**Scenario 1: Single Episode Generation**
```python
@pytest.mark.e2e
@pytest.mark.slow
async def test_full_episode_generation():
    """Complete episode generation from start to finish"""
    # 1. Create episode via backend API
    response = await backend_client.post("/api/episodes", json={
        "podcast_id": 1,
        "date": "2025-10-28",
        "segments": [
            {"type": "intro", "script": "Speaker 0: Welcome..."},
            {"type": "news", "script": "Speaker 0: Today's news..."},
            {"type": "outro", "script": "Speaker 0: Thanks..."},
        ]
    })
    episode_id = response.json()['id']

    # 2. Wait for TTS service to process
    await wait_for_episode_completion(episode_id, timeout=600)

    # 3. Verify episode completed
    episode = await db.fetch_one("""
        SELECT * FROM episodes WHERE id = %s
    """, episode_id)

    assert episode['status'] == 'completed'
    assert episode['audio_file_path'] is not None
    assert Path(episode['audio_file_path']).exists()

    # 4. Verify all segments completed
    segments = await db.fetch_all("""
        SELECT * FROM episode_segments WHERE episode_id = %s
    """, episode_id)

    assert all(s['status'] == 'completed' for s in segments)

    # 5. Verify audio quality
    audio_duration = get_audio_duration(episode['audio_file_path'])
    assert audio_duration > 0

    # 6. Verify audio is playable
    assert is_valid_mp3(episode['audio_file_path'])
```

**Scenario 2: Multiple Episodes in Parallel**
```python
@pytest.mark.e2e
async def test_multiple_episodes_parallel():
    """Process multiple episodes concurrently"""
    episode_ids = []

    # Create 3 episodes
    for i in range(3):
        response = await backend_client.post("/api/episodes", json={
            "podcast_id": 1,
            "date": f"2025-10-{28+i}"
        })
        episode_ids.append(response.json()['id'])

    # Wait for all to complete
    await asyncio.gather(*[
        wait_for_episode_completion(eid, timeout=900)
        for eid in episode_ids
    ])

    # Verify all completed
    for eid in episode_ids:
        episode = await db.fetch_one("SELECT * FROM episodes WHERE id = %s", eid)
        assert episode['status'] == 'completed'
```

**Scenario 3: Error Recovery**
```python
@pytest.mark.e2e
async def test_segment_retry_on_failure():
    """Segment should retry on failure"""
    # Create episode
    episode_id = await create_test_episode()

    # Kill TTS service mid-generation
    docker_kill_tts_service()

    # Wait 30 seconds
    await asyncio.sleep(30)

    # Restart TTS service
    docker_start_tts_service()

    # Episode should eventually complete
    await wait_for_episode_completion(episode_id, timeout=1200)

    episode = await db.fetch_one("SELECT * FROM episodes WHERE id = %s", episode_id)
    assert episode['status'] == 'completed'
```

#### ✅ Acceptance Criteria
- [ ] Single episode generation completes successfully
- [ ] Multiple episodes process in parallel
- [ ] Failure recovery works (service restart)
- [ ] Audio quality is acceptable
- [ ] All tests pass

---

### Task 4.2: Performance Testing
**Estimated Time**: 4 hours
**TDD Stage**: PERFORMANCE

#### Performance Benchmarks

```python
@pytest.mark.performance
async def test_segment_generation_performance():
    """Measure segment generation time"""
    times = []

    for i in range(10):
        segment = create_test_segment(script_length=500)  # ~500 words

        start_time = time.time()
        await process_segment(segment)
        elapsed = time.time() - start_time

        times.append(elapsed)

    avg_time = sum(times) / len(times)

    # Should complete in under 2 minutes per segment
    assert avg_time < 120

    print(f"Average segment generation time: {avg_time:.2f}s")

@pytest.mark.performance
async def test_episode_concatenation_performance():
    """Measure episode concatenation time"""
    # Create episode with 10 segments
    segments = [create_test_segment() for _ in range(10)]

    start_time = time.time()
    await concatenate_episode(segments)
    elapsed = time.time() - start_time

    # Should complete in under 1 minute
    assert elapsed < 60

    print(f"Concatenation time for 10 segments: {elapsed:.2f}s")
```

#### ✅ Acceptance Criteria
- [ ] Segment generation: < 2 minutes per segment (500 words)
- [ ] Episode concatenation: < 1 minute for 10 segments
- [ ] GPU memory usage: < 80% during generation
- [ ] No memory leaks over 50 episodes

---

### Task 4.3: Production Deployment
**Estimated Time**: 6 hours
**TDD Stage**: DEPLOYMENT

#### Deployment Steps

```bash
# 1. Set up Tailscale VPN (production only)
# On cloud VPS
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up
tailscale ip -4  # Note this IP (e.g., 100.64.1.5)

# On home server
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up
tailscale ip -4  # Note this IP (e.g., 100.64.1.10)

# 2. Configure PostgreSQL on cloud VPS
# Edit /etc/postgresql/15/main/postgresql.conf
listen_addresses = 'localhost,100.64.1.5'

# Edit /etc/postgresql/15/main/pg_hba.conf
host    podforger    tts_service    100.64.1.10/32    scram-sha-256

sudo systemctl restart postgresql

# 3. Create TTS database user
psql podforger -c "
CREATE USER tts_service WITH PASSWORD 'secure_password';
GRANT SELECT ON casters, episodes, episode_segments TO tts_service;
GRANT UPDATE (status, processing_stage, progress_percent, retry_count,
              last_updated, audio_file_path, audio_duration_seconds,
              error_message) ON episode_segments TO tts_service;
GRANT UPDATE (status, audio_file_path, total_duration_seconds,
              final_audio_url, error_message) ON episodes TO tts_service;
"

# 4. Deploy TTS service on home server
cd /path/to/tts_service

# Create production env file
cat > .env.production <<EOF
DATABASE_URL=postgresql://tts_service:secure_password@100.64.1.5:5432/podforger
STORAGE_TYPE=s3
S3_ENDPOINT=https://s3.your-cloud.com
S3_ACCESS_KEY=${S3_ACCESS_KEY}
S3_SECRET_KEY=${S3_SECRET_KEY}
S3_BUCKET=podforger-audio
LOG_LEVEL=INFO
EOF

# Build and start
docker-compose -f docker-compose.prod.yml --env-file .env.production up -d

# 5. Verify deployment
docker-compose logs -f tts-service

# Test database connection
docker-compose exec tts-service python3 -c "
from db.database import Database
db = Database()
print('Database connection: OK')
"

# 6. Run health check
curl http://localhost:8001/health

# 7. Create test episode and monitor
curl -X POST https://your-backend.com/api/episodes \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1, "date": "2025-10-28"}'

# Watch logs
docker-compose logs -f tts-service
```

#### ✅ Acceptance Criteria
- [ ] Tailscale VPN established
- [ ] TTS service connects to database via VPN
- [ ] TTS service processes test episode successfully
- [ ] Audio files uploaded to S3
- [ ] Backend can query progress
- [ ] No errors in logs for 24 hours

---

### Task 4.4: Monitoring Setup
**Estimated Time**: 4 hours
**TDD Stage**: MONITORING

#### Setup Monitoring

```bash
# 1. Set up Prometheus (optional)
# docker-compose.monitoring.yml

# 2. Configure alerting
# alertmanager/config.yml

# 3. Set up log aggregation
# - Forward logs to cloud logging service
# - Or use local log rotation

# 4. Create monitoring dashboard
# - Grafana dashboard for TTS metrics
# - Show: segments/hour, error rate, GPU usage, queue depth
```

#### Health Monitoring Script

```bash
#!/bin/bash
# monitor_tts.sh - Run every 5 minutes via cron

# Check if service is running
if ! docker ps | grep -q podforger-tts; then
    echo "TTS service not running!" | mail -s "TTS Alert" admin@example.com
    docker-compose up -d
fi

# Check database connection
if ! docker-compose exec -T tts-service python3 -c "from db.database import Database; Database().check_connection()" 2>/dev/null; then
    echo "TTS service cannot connect to database!" | mail -s "TTS Alert" admin@example.com
fi

# Check for stuck segments (over 30 min in generating)
stuck_count=$(psql -t podforger -c "
    SELECT COUNT(*) FROM episode_segments
    WHERE status = 'generating'
    AND last_updated < NOW() - INTERVAL '30 minutes'
")

if [ "$stuck_count" -gt 0 ]; then
    echo "Found $stuck_count stuck segments!" | mail -s "TTS Alert" admin@example.com
fi
```

#### ✅ Acceptance Criteria
- [ ] Health check endpoint responding
- [ ] Metrics being collected
- [ ] Alerts configured
- [ ] Monitoring dashboard created
- [ ] Log rotation configured

---

## Summary

### Phase Completion Checklist

**Phase 1: Core TTS Service Development**
- [ ] VibeVoice client implemented and tested
- [ ] Audio processor implemented and tested
- [ ] Episode concatenator implemented and tested
- [ ] File storage implemented and tested
- [ ] All tests pass with 80%+ coverage

**Phase 2: Worker and Database Integration**
- [ ] Database connection implemented
- [ ] Database migration completed
- [ ] Segment processor implemented and tested
- [ ] Worker loop implemented and tested
- [ ] Docker configuration working
- [ ] Integration tests pass

**Phase 3: Backend Migration**
- [ ] TTS code removed from backend
- [ ] Progress query endpoint added
- [ ] Backend tests pass
- [ ] Backend deploys successfully

**Phase 4: Production Validation**
- [ ] End-to-end tests pass
- [ ] Performance benchmarks met
- [ ] Production deployment successful
- [ ] Monitoring configured
- [ ] 48-hour stability validated

### Estimated Timeline

- **Week 1**: Phase 1 (40 hours)
- **Week 2**: Phase 2 (40 hours)
- **Week 3**: Phase 3 (20 hours)
- **Week 4**: Phase 4 (20 hours)

**Total**: 120 hours (4 weeks)

### Success Criteria

- ✅ TTS service operational and independent
- ✅ Backend has no TTS code
- ✅ Audio quality maintained
- ✅ Performance ≥ previous implementation
- ✅ Error rate < 5%
- ✅ Test coverage ≥ 80%
- ✅ Zero critical incidents in first month

---

**END OF IMPLEMENTATION CHECKLIST**

For design specifications, see `DD-14-TTS-Service-Extraction.md`.
