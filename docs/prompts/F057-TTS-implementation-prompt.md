# F057 - TTS Service Testing Restructure: Implementation Prompt

**For**: AI Developer Agent
**Task**: Implement TTS service test restructuring
**Parent Document**: `docs/design/F057-TTS-Testing-Restructure.md`

---

## Task Overview

Create TTS test structure separating unit tests (audio logic) from integration tests (file I/O) with proper audio mocking.

---

## Implementation Phases

### Phase 1: Setup Infrastructure (Day 1)

**Tasks**:
1. Create `tests/utils/` directory
2. Create `tests/utils/mocks.py` - Mock audio segments, TTS clients
3. Create `tests/utils/fixtures.py` - Test audio file generators
4. Create `tests/unit/conftest.py` - Mock fixtures
5. Create `tests/integration/conftest.py` - File I/O fixtures
6. Create `pytest.ini`

**Source**: Design doc Section 6 "Mock Utilities"

**Verification**:
```bash
python -c "from tests.utils.mocks import create_mock_audio_segment; print('✓')"
```

### Phase 2: Write Unit Tests (Day 2)

**Tasks**:
1. Test audio processing logic with mocked AudioSegment
2. Test voice format validation
3. Test TTS client logic with mocked API
4. Test API route validation

**Verification**:
```bash
pytest tests/unit/ -v
# All pass WITHOUT file I/O
```

### Phase 3: Write Integration Tests (Day 3)

**Tasks**:
1. Test TTS engine with real file generation
2. Test voice processing with real audio files
3. Test audio pipeline end-to-end

**Verification**:
```bash
pytest tests/integration/ -v
# All pass WITH file I/O
```

---

## Acceptance Criteria

- [ ] Unit tests use mocked audio
- [ ] Integration tests use real files
- [ ] 80%+ coverage
- [ ] Unit tests <10 seconds
- [ ] Integration tests <20 seconds

---

**Implementation Time**: 3 days
