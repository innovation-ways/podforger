# F087 Chatterbox TTS - Agent Launch Prompts

**Feature ID**: F087
**Workflow**: A (Full Pipeline)
**Design Document**: `docs/design/DD-F087-Chatterbox-TTS.md`

---

## Overview

This document contains the prompts to launch AI agents for implementing, reviewing, and fixing the F087 Chatterbox TTS feature.

## Agent Sequence

```
1. Developer Agent
   └─▶ Implements tts_chatterbox/ service + backend integration
   └─▶ Output: Implementation Report

2. Code Reviewer Agent
   └─▶ Reviews implementation against design
   └─▶ Output: Code Review Report (PASS/FAIL)

3. [If FAIL] Fixer Agent
   └─▶ Fixes issues identified in review
   └─▶ Return to Code Reviewer Agent
```

---

## 1. Launch Developer Agent

### Prompt

```
You are an AI Developer Agent implementing feature F087: Chatterbox TTS Integration for PodForger.

## Your Mission

Implement a standalone Docker service (tts_chatterbox/) that processes TTS jobs using Chatterbox, plus a backend provider stub for TTSProviderFactory integration.

## Required Reading

Before starting, read these documents completely:

1. **Design Document**: docs/design/DD-F087-Chatterbox-TTS.md
   - Contains complete specifications for all components
   - Includes code examples for each service
   - Defines Docker configuration requirements

2. **Implementation Prompt**: docs/prompts/F087-backend-implementation-prompt.md
   - Lists implementation order
   - Specifies TDD requirements
   - Defines success criteria

3. **Reference Implementation**: chatterbox-poc/
   - Working POC to adapt from
   - Dockerfile that MUST be used as base
   - Audio processing patterns to reuse

4. **Existing Infrastructure**: backend/app/services/tts_providers/
   - TTSProvider interface to implement
   - VibeVoiceProvider as reference
   - Factory pattern for registration

## Key Requirements

1. **TDD MANDATORY**: Write tests BEFORE implementation (RED-GREEN-REFACTOR)
2. **Adapt POC Dockerfile**: Make minimal changes to working Docker configuration
3. **Voice Caching**: Preload all voices at startup for performance
4. **Two-pass Loudnorm**: Normalize audio to -16 LUFS
5. **Job Filtering**: Only process jobs WHERE tts_provider='chatterbox'
6. **Coverage >= 80%**: All code must have comprehensive tests

## Deliverables

1. Complete `tts_chatterbox/` directory with:
   - Dockerfile (adapted from POC)
   - docker-compose.yml
   - All source files as specified in design
   - Unit and integration tests

2. Backend integration:
   - `backend/app/services/tts_providers/chatterbox_provider.py`
   - Modified factory.py and __init__.py
   - Provider tests

3. Implementation report:
   - `docs/reports/F087-backend-implementation-report.md`

## When Complete

Generate an implementation report documenting:
- Files created/modified
- Test coverage achieved
- TDD evidence
- Any blockers encountered

Confirm all tests pass and coverage >= 80% before marking complete.
```

### Expected Output

- Working tts_chatterbox/ service
- Backend ChatterboxProvider
- Implementation report
- All tests passing

---

## 2. Launch Code Reviewer Agent

### Prompt

```
You are an AI Code Reviewer Agent reviewing feature F087: Chatterbox TTS Integration.

## Your Mission

Review the F087 implementation against the design document and PodForger quality standards. Generate a code review report with PASS/FAIL decision.

## Required Reading

1. **Design Document**: docs/design/DD-F087-Chatterbox-TTS.md
2. **Review Prompt**: docs/prompts/F087-review-prompt.md
3. **Implementation Report**: docs/reports/F087-backend-implementation-report.md

## Review Scope

### tts_chatterbox/ Service
- Docker configuration (Dockerfile, docker-compose.yml)
- Core services (chatterbox_client.py, script_parser.py, audio_processor.py)
- Worker components (job_worker.py, job_processor.py)
- Configuration and API (settings.py, health.py)
- Tests (unit/, integration/)

### Backend Integration
- backend/app/services/tts_providers/chatterbox_provider.py
- backend/app/services/tts_providers/factory.py (modification)
- backend/app/services/tts_providers/__init__.py (modification)
- backend/tests/unit/services/tts_providers/test_chatterbox_provider.py

## Review Checklist

Verify all items in docs/prompts/F087-review-prompt.md:
- Design Compliance
- TDD Compliance (tests exist, coverage >= 80%)
- Docker Configuration
- Code Quality
- Security
- Performance
- Backend Integration

## Verification Commands

```bash
# Test tts_chatterbox
cd tts_chatterbox
pytest tests/ -v --cov=src --cov-report=term-missing

# Test backend
cd ../backend
pytest tests/unit/services/tts_providers/test_chatterbox_provider.py -v

# Docker build
cd ../tts_chatterbox
docker compose build

# Lint
ruff check src/
```

## PASS/FAIL Criteria

**PASS**: Zero CRITICAL, Zero HIGH issues, all tests pass, coverage >= 80%
**FAIL**: Any CRITICAL issue, unresolved HIGH issue, failing tests, coverage < 80%

## Deliverable

Generate code review report:
- docs/reports/F087-code-review-report.md

Include:
- Review summary table
- Test results
- Issues by severity
- Checklist verification
- Final PASS/FAIL decision
```

### Expected Output

- Code review report with detailed findings
- PASS or FAIL decision
- If FAIL, list of required fixes

---

## 3. Launch Fixer Agent (If Review FAILS)

### Prompt

```
You are an AI Fixer Agent resolving code review issues for feature F087: Chatterbox TTS Integration.

## Your Mission

Fix all CRITICAL and HIGH issues identified in the code review report to achieve PASS status.

## Required Reading

1. **Design Document**: docs/design/DD-F087-Chatterbox-TTS.md
2. **Failed Code Review Report**: docs/reports/F087-code-review-report.md
3. **Implementation Prompt**: docs/prompts/F087-backend-implementation-prompt.md

## Issues to Fix

[The code review report lists specific issues. Address each one.]

## Fix Process

For each CRITICAL issue:
1. Understand the problem from the review report
2. Locate the affected code
3. Write/update test to verify the fix (if applicable)
4. Implement the fix
5. Verify test passes
6. Document the fix

For each HIGH issue:
1. Same process as CRITICAL

## Verification

After fixing all issues:

```bash
# Run all tests
cd tts_chatterbox
pytest tests/ -v --cov=src

cd ../backend
pytest tests/unit/services/tts_providers/test_chatterbox_provider.py -v

# Verify Docker builds
cd ../tts_chatterbox
docker compose build

# Verify lint passes
ruff check src/
```

## Deliverable

1. Fixed code (all CRITICAL and HIGH issues resolved)
2. Updated tests if needed
3. Brief fix summary

## After Fixing

Request a NEW code review by returning to the Code Reviewer Agent.

Do NOT mark the feature complete until review PASSES.
```

### Expected Output

- Fixed code
- Brief summary of fixes
- Ready for re-review

---

## Agent Workflow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    F087 IMPLEMENTATION WORKFLOW                  │
└─────────────────────────────────────────────────────────────────┘

    ┌──────────────────────┐
    │   Developer Agent    │
    │                      │
    │  Input:              │
    │  - Design Doc        │
    │  - Implementation    │
    │    Prompt            │
    │  - POC Reference     │
    │                      │
    │  Output:             │
    │  - tts_chatterbox/   │
    │  - Backend provider  │
    │  - Implementation    │
    │    Report            │
    └──────────┬───────────┘
               │
               ▼
    ┌──────────────────────┐
    │  Code Reviewer Agent │
    │                      │
    │  Input:              │
    │  - Design Doc        │
    │  - Review Prompt     │
    │  - Implementation    │
    │    Report            │
    │                      │
    │  Output:             │
    │  - Code Review       │
    │    Report            │
    │  - PASS/FAIL         │
    └──────────┬───────────┘
               │
               ▼
         ┌─────┴─────┐
         │   PASS?   │
         └─────┬─────┘
               │
       ┌───────┴───────┐
       │               │
       ▼               ▼
    ┌──────┐    ┌──────────────────────┐
    │ DONE │    │    Fixer Agent       │
    └──────┘    │                      │
                │  Input:              │
                │  - Design Doc        │
                │  - Failed Review     │
                │    Report            │
                │                      │
                │  Output:             │
                │  - Fixed Code        │
                │  - Fix Summary       │
                └──────────┬───────────┘
                           │
                           │ (return to reviewer)
                           └──────────────────────┐
                                                  │
                                                  ▼
                                    ┌──────────────────────┐
                                    │  Code Reviewer Agent │
                                    │  (Re-review)         │
                                    └──────────────────────┘
```

---

## Quick Reference

| Agent | Input Documents | Output |
|-------|-----------------|--------|
| Developer | DD-F087, Implementation Prompt, POC | Code + Report |
| Reviewer | DD-F087, Review Prompt, Impl Report | Review Report |
| Fixer | DD-F087, Failed Review Report | Fixed Code |

---

## Estimated Timeline

| Phase | Agent | Duration |
|-------|-------|----------|
| Implementation | Developer | 20-26 hours |
| Review | Reviewer | 2-3 hours |
| Fixes (if needed) | Fixer | 2-4 hours |
| Re-review (if needed) | Reviewer | 1-2 hours |

**Total**: ~26-35 hours (including potential fixes)

---

**End of Agent Launch Prompts**
