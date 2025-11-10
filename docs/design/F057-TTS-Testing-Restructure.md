# F057 - TTS Service Testing Restructure

**Module**: TTS Service (Python/pytest)
**Status**: Draft
**Created**: 2025-11-10
**Parent Document**: F057-Testing-Overall-Master.md

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Current State Analysis](#current-state-analysis)
3. [Target Architecture](#target-architecture)
4. [Test Type Definitions](#test-type-definitions)
5. [Directory Structure Redesign](#directory-structure-redesign)
6. [Mock Utilities](#mock-utilities)
7. [Test Migration Plan](#test-migration-plan)
8. [Verification Procedures](#verification-procedures)

---

## Executive Summary

The TTS (Text-to-Speech) service needs a clear test structure separating unit tests (audio processing logic) from integration tests (file I/O, API calls) with proper mocking of audio generation and file system operations.

**Goals:**
1. Separate unit and integration tests
2. Mock audio processing functions
3. Mock file system I/O
4. Enable running unit tests without audio files
5. Maintain test coverage

**Estimated Effort:** 3 days

---

## Current State Analysis

### Current Directory Structure

```
tts_service/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── models/
│   ├── services/
│   │   ├── tts_engine.py
│   │   ├── voice_processor.py
│   │   └── audio_utils.py
│   └── api/
│       └── routes.py
├── tests/
│   └── (structure TBD)
├── voices/               # Voice sample directory
└── requirements.txt
```

### Technology Stack

- **Framework**: FastAPI (similar to backend)
- **Testing**: pytest + pytest-asyncio
- **Audio**: pydub, ffmpeg-python
- **TTS Engine**: VibeVoice or similar

---

## Problems and Pain Points

### 1. No Defined Test Structure ❌

- Test directory structure undefined
- No separation between unit and integration tests
- No clear patterns for audio testing

### 2. Audio File Dependencies ❌

- Tests may depend on actual audio files
- No mocking strategy for audio processing
- File I/O not isolated from logic

### 3. External TTS Engine Dependency ❌

- Tests may require real TTS engine running
- No clear mocking pattern for TTS calls

---

## Target Architecture

### Test Pyramid

```
         /\
        / 5\      Integration Tests
       /____\     - File I/O, TTS API calls
      /      \
     /  50    \   Unit Tests
    /__________\  - Audio processing logic
```

### Test Distribution (Target)

```
Unit Tests (90%):        50 tests   | ~10 seconds  | Mocked I/O
Integration Tests (10%): 5 tests    | ~20 seconds  | Real file I/O
```

---

## Test Type Definitions

### Unit Tests ✅

**Definition:** Tests audio processing logic with mocked I/O.

**Characteristics:**
- ✅ No file system access
- ✅ No TTS API calls
- ✅ Mocked audio data
- ✅ Fast execution (<100ms per test)

**Examples:**

```python
# ✅ GOOD UNIT TEST - Audio processing logic
import pytest
from unittest.mock import Mock, patch
from tts_service.app.services.audio_utils import normalize_audio

def test_normalize_audio_adjusts_volume():
    """Test audio normalization logic."""
    # Mock audio segment
    mock_audio = Mock()
    mock_audio.dBFS = -20.0
    mock_audio.apply_gain = Mock(return_value=mock_audio)

    result = normalize_audio(mock_audio, target_dBFS=-10.0)

    mock_audio.apply_gain.assert_called_once_with(10.0)
    assert result == mock_audio


# ✅ GOOD UNIT TEST - Voice processor
async def test_voice_processor_validates_format():
    """Test voice format validation."""
    from tts_service.app.services.voice_processor import VoiceProcessor

    processor = VoiceProcessor()

    # Valid formats
    assert processor.is_valid_format("test.wav") is True
    assert processor.is_valid_format("test.mp3") is True

    # Invalid formats
    assert processor.is_valid_format("test.txt") is False
    assert processor.is_valid_format("test.exe") is False
```

### Integration Tests ✅

**Definition:** Tests with real file I/O and TTS API integration.

**Characteristics:**
- ✅ Real file system operations
- ✅ Real or mocked TTS API
- ✅ Test file creation/deletion
- ✅ Slower execution (~1-5 seconds per test)

**Examples:**

```python
# ✅ GOOD INTEGRATION TEST - File I/O
import pytest
from pathlib import Path
from tts_service.app.services.tts_engine import TTSEngine

@pytest.mark.asyncio
async def test_generate_audio_creates_file(tmp_path):
    """Test audio generation creates actual file."""
    engine = TTSEngine(output_dir=tmp_path)

    output_file = await engine.generate_speech(
        text="Hello, world!",
        voice_id="en-US-Standard-A"
    )

    assert output_file.exists()
    assert output_file.suffix == ".wav"
    assert output_file.stat().st_size > 0


# ✅ GOOD INTEGRATION TEST - TTS API
@pytest.mark.asyncio
async def test_tts_engine_with_mock_api(mock_tts_api, tmp_path):
    """Test TTS engine with mocked API."""
    engine = TTSEngine(api_url=mock_tts_api.url, output_dir=tmp_path)

    audio_file = await engine.generate_speech(
        text="Test speech",
        voice_id="test-voice"
    )

    assert audio_file.exists()
    # Verify API was called correctly
    assert mock_tts_api.was_called_with(text="Test speech")
```

---

## Directory Structure Redesign

### Target Structure

```
tts_service/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── models/
│   ├── services/
│   │   ├── tts_engine.py
│   │   ├── voice_processor.py
│   │   └── audio_utils.py
│   └── api/
│       └── routes.py
│
├── tests/
│   ├── conftest.py              # Shared fixtures
│   ├── utils/                   # Test utilities (NEW)
│   │   ├── mocks.py            # Mock audio data
│   │   ├── fixtures.py         # Test audio files
│   │   └── helpers.py          # Test helpers
│   │
│   ├── unit/                    # Pure unit tests (NO I/O)
│   │   ├── conftest.py         # Mock fixtures only
│   │   ├── services/
│   │   │   ├── test_audio_utils.py
│   │   │   ├── test_voice_processor_logic.py
│   │   │   └── test_tts_engine_logic.py
│   │   └── api/
│   │       └── test_routes_validation.py
│   │
│   └── integration/             # Integration tests (FILE I/O)
│       ├── conftest.py         # File I/O fixtures
│       ├── test_tts_engine.py
│       ├── test_voice_processing.py
│       └── test_audio_pipeline.py
│
├── voices/                      # Voice sample directory
├── pytest.ini                   # Pytest configuration
└── requirements.txt
```

---

## Mock Utilities

### tests/utils/mocks.py

```python
# tts_service/tests/utils/mocks.py
"""
Mock utilities for TTS tests.
"""

from unittest.mock import Mock, AsyncMock
from io import BytesIO


def create_mock_audio_segment(duration_ms=1000, sample_rate=44100):
    """Create mock AudioSegment."""
    mock_audio = Mock()
    mock_audio.duration_seconds = duration_ms / 1000
    mock_audio.frame_rate = sample_rate
    mock_audio.channels = 2
    mock_audio.sample_width = 2
    mock_audio.dBFS = -20.0
    mock_audio.max_dBFS = -10.0
    mock_audio.rms = 1000.0
    mock_audio.export = Mock(return_value=BytesIO(b"fake audio data"))
    mock_audio.apply_gain = Mock(return_value=mock_audio)
    mock_audio.__add__ = Mock(return_value=mock_audio)
    mock_audio.__len__ = Mock(return_value=duration_ms)
    return mock_audio


def create_mock_tts_client():
    """Create mock TTS client."""
    client = AsyncMock()
    client.synthesize = AsyncMock(return_value=b"WAV audio data")
    client.list_voices = AsyncMock(return_value=[
        {"voice_id": "en-US-Standard-A", "language": "en-US"},
        {"voice_id": "en-US-Standard-B", "language": "en-US"},
    ])
    client.get_voice_info = AsyncMock(return_value={
        "voice_id": "en-US-Standard-A",
        "language": "en-US",
        "gender": "female"
    })
    return client


def create_mock_audio_file(size_bytes=1024):
    """Create mock audio file data."""
    # Create fake WAV header + data
    header = b'RIFF' + (size_bytes - 8).to_bytes(4, 'little') + b'WAVE'
    data = b'data' + (size_bytes - 44).to_bytes(4, 'little') + b'\x00' * (size_bytes - 44)
    return header + data
```

### tests/utils/fixtures.py

```python
# tts_service/tests/utils/fixtures.py
"""
Test data fixtures for TTS tests.
"""

from pathlib import Path


def create_test_voice_file(tmp_path: Path, name="test_voice.wav"):
    """Create a test voice file."""
    voice_file = tmp_path / name

    # Create minimal WAV file (44-byte header + data)
    wav_header = b'RIFF'
    wav_header += (1024).to_bytes(4, 'little')  # File size
    wav_header += b'WAVE'
    wav_header += b'fmt '
    wav_header += (16).to_bytes(4, 'little')  # Format chunk size
    wav_header += (1).to_bytes(2, 'little')   # Audio format (PCM)
    wav_header += (2).to_bytes(2, 'little')   # Channels
    wav_header += (44100).to_bytes(4, 'little')  # Sample rate
    wav_header += (176400).to_bytes(4, 'little')  # Byte rate
    wav_header += (4).to_bytes(2, 'little')   # Block align
    wav_header += (16).to_bytes(2, 'little')  # Bits per sample
    wav_header += b'data'
    wav_header += (1000).to_bytes(4, 'little')  # Data size

    voice_file.write_bytes(wav_header + b'\x00' * 1000)
    return voice_file


TEST_VOICE_SAMPLES = {
    "male_us": "en-US-Male-Standard-A",
    "female_us": "en-US-Female-Standard-B",
    "male_uk": "en-GB-Male-Standard-A",
}
```

---

## Conftest Architecture

### Root conftest.py

```python
# tts_service/tests/conftest.py
"""
Shared pytest configuration and fixtures for TTS tests.
"""

import pytest
from pathlib import Path
from tempfile import TemporaryDirectory


@pytest.fixture
def test_output_dir():
    """Provide temporary directory for test outputs."""
    with TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_text():
    """Provide sample text for TTS testing."""
    return "This is a test sentence for text-to-speech generation."


@pytest.fixture
def long_text():
    """Provide long text for TTS testing."""
    return " ".join(["This is sentence number {}.".format(i) for i in range(100)])


def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no I/O)")
    config.addinivalue_line("markers", "integration: Integration tests (requires file I/O)")
    config.addinivalue_line("markers", "slow: Slow tests (>5 seconds)")
```

### Unit Tests conftest.py

```python
# tts_service/tests/unit/conftest.py
"""
Unit test fixtures - NO FILE I/O.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from tests.utils.mocks import create_mock_audio_segment, create_mock_tts_client


@pytest.fixture
def mock_audio_segment():
    """Mock AudioSegment for unit tests."""
    return create_mock_audio_segment()


@pytest.fixture
def mock_tts_client():
    """Mock TTS client for unit tests."""
    return create_mock_tts_client()


@pytest.fixture
def mock_file_system():
    """Mock file system operations."""
    mock_fs = Mock()
    mock_fs.exists = Mock(return_value=True)
    mock_fs.read_bytes = Mock(return_value=b"fake audio data")
    mock_fs.write_bytes = Mock()
    return mock_fs


pytestmark = pytest.mark.unit
```

### Integration Tests conftest.py

```python
# tts_service/tests/integration/conftest.py
"""
Integration test fixtures - WITH FILE I/O.
"""

import pytest
from pathlib import Path
from tests.utils.fixtures import create_test_voice_file


@pytest.fixture
def test_voice_file(tmp_path):
    """Create test voice file."""
    return create_test_voice_file(tmp_path)


@pytest.fixture
def audio_output_dir(tmp_path):
    """Provide temporary directory for audio outputs."""
    output_dir = tmp_path / "audio_output"
    output_dir.mkdir()
    return output_dir


pytestmark = pytest.mark.integration
```

---

## Test Migration Plan

### Phase 1: Setup Infrastructure (Day 1)

**Tasks:**
- [ ] Create `tests/utils/` directory
- [ ] Create `tests/utils/mocks.py`
- [ ] Create `tests/utils/fixtures.py`
- [ ] Create `tests/unit/conftest.py`
- [ ] Create `tests/integration/conftest.py`
- [ ] Create `pytest.ini`

**Deliverables:**
- Test infrastructure ready
- Mock utilities available

### Phase 2: Write Unit Tests (Day 2)

**Tasks:**
- [ ] Write unit tests for `audio_utils.py`
- [ ] Write unit tests for `voice_processor.py` logic
- [ ] Write unit tests for `tts_engine.py` logic
- [ ] Write unit tests for API validation

**Verification:**
```bash
# Unit tests should run without file I/O
pytest tests/unit/ -v
```

### Phase 3: Write Integration Tests (Day 3)

**Tasks:**
- [ ] Write integration test for TTS engine
- [ ] Write integration test for voice processing
- [ ] Write integration test for audio pipeline

**Verification:**
```bash
# Integration tests with real file I/O
pytest tests/integration/ -v
```

---

## Pytest Configuration

### pytest.ini

```ini
# tts_service/pytest.ini
[pytest]
python_files = test_*.py
python_classes = Test*
python_functions = test_*

testpaths = tests

console_output_style = progress
addopts =
    --strict-markers
    --verbose
    --tb=short

asyncio_mode = auto

markers =
    unit: Unit tests (fast, no I/O)
    integration: Integration tests (requires file I/O)
    slow: Slow tests (>5 seconds)
```

---

## Verification Procedures

### Unit Test Verification

```bash
# Run unit tests (no file I/O)
pytest tests/unit/ -v -m unit

# Expected: All tests pass in <10 seconds
```

### Integration Test Verification

```bash
# Run integration tests (with file I/O)
pytest tests/integration/ -v -m integration

# Expected: All tests pass in <20 seconds
```

### Coverage Verification

```bash
# Run all tests with coverage
pytest tests/ -v --cov=app --cov-report=html --cov-report=term

# Expected: 80%+ coverage
```

---

## Success Criteria

- [ ] All TTS tests organized
- [ ] Unit tests use mocked audio data
- [ ] Integration tests use real file I/O
- [ ] 80%+ coverage maintained
- [ ] Unit tests run in <10 seconds
- [ ] Integration tests run in <20 seconds

---

**Document Version:** 1.0
**Last Updated:** 2025-11-10
