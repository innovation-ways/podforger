# F057 - TTS Service Testing Restructure: Code Review Prompt

**For**: AI Code Reviewer Agent
**Task**: Review TTS service test restructuring implementation
**Parent Document**: `docs/design/F057-TTS-Testing-Restructure.md`

---

## Review Checklist

### 1. Audio Mocking ✅

**Check**: `tests/utils/mocks.py` provides audio mocks

**Expected**:
- `create_mock_audio_segment()` function
- `create_mock_tts_client()` function
- Mock audio data generators

**Severity**: 🔴 CRITICAL

---

### 2. Unit Test Independence ✅

**Check**:
```bash
pytest tests/unit/ -v
```

**Expected**: All tests pass WITHOUT file I/O

**Severity**: 🔴 CRITICAL

---

### 3. Integration Tests ✅

**Check**:
```bash
pytest tests/integration/ -v
```

**Expected**: Tests create real audio files in tmp_path

**Severity**: 🟡 MAJOR

---

### 4. Coverage ✅

**Check**:
```bash
pytest tests/ --cov=app --cov-report=term
```

**Expected**: Coverage >= 80%

**Severity**: 🟡 MAJOR

---

## Pass/Fail Criteria

### ✅ PASS if:
- [ ] Audio mocking works
- [ ] Unit tests no file I/O
- [ ] Integration tests use files
- [ ] Coverage >= 80%

### ❌ FAIL if:
- [ ] Unit tests use files
- [ ] Mocks broken
- [ ] Coverage < 80%

---

**Review Time**: 1 hour
