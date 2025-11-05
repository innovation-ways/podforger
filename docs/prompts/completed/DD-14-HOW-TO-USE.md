# DD-14: How to Use Implementation and Code Review Prompts

This guide explains how to engage AI developers and code reviewers for the TTS Service Extraction project.

---

## Phase 1: Implementation (AI Developer)

### When to Start
- After all design documents are reviewed and approved
- Database schema updates are ready (episode_segments table)
- VibeVoice models and voices are available on GPU server

### How to Call the AI Developer

**Initial Prompt**:
```
I need you to implement the TTS Service Extraction for PodForger following the implementation prompt.

READ THESE DOCUMENTS FIRST (in order):

1. CLAUDE.md - Project instructions, TDD requirements, quality standards
2. docs/db_datamodel.md - Database schema (focus on episode_segments table)
3. docs/design/DD-14-TTS-Service-Extraction.md - Complete technical specification (~3,500 lines)
4. docs/design/DD-14-Implementation-Checklist.md - TDD task breakdown
5. docs/prompts/DD-14-Implementation-Prompt.md - Your implementation guide

IMPORTANT RULES:
- Follow TDD strictly: Write tests FIRST, then implementation (RED-GREEN-REFACTOR)
- 80%+ test coverage is MANDATORY
- No TODO comments, no placeholder implementations, no stub functions
- Complete each phase fully before moving to the next
- Use the TodoWrite tool to track progress through all 16 phases

START HERE:
Begin with Phase 1 (Project Structure and Dependencies) from the implementation prompt.
Create the directory structure and install dependencies first.

Let me know when you're ready to proceed, and I'll monitor your progress.
```

### Monitoring Progress

Check in at key milestones:
- After Phase 2 (Tests written, all failing) - **CRITICAL CHECKPOINT**
- After Phase 3-5 (Core components implemented)
- After Phase 8 (Segment processor complete)
- After Phase 11 (Docker configuration)
- After Phase 12 (Integration tests passing)

**Milestone Check Prompt**:
```
Show me the current status:
1. Which phase are you currently on?
2. How many tests are passing vs failing?
3. What is the current test coverage percentage?
4. Are there any blockers or issues?

Run these commands and show me the output:
pytest tests/ -v --cov=tts_service --cov-report=term-missing
```

### Expected Timeline

- **Week 1**: Phases 1-5 (Core components: VibeVoice, AudioProcessor, Concatenator)
- **Week 2**: Phases 6-9 (Database, Storage, Segment Processor, Worker)
- **Week 3**: Phases 10-12 (Config, Docker, Integration Testing)
- **Week 4**: Phases 13-16 (Backend Migration, Security, Validation, Quality)

**Total**: 4 weeks at 7-9 hours/week

---

## Phase 2: Code Review (AI Code Reviewer)

### When to Start
- After implementation is complete (all 16 phases done)
- All tests passing (36 tests)
- Coverage ≥80%
- Docker builds successfully
- Manual testing completed

### How to Call the AI Code Reviewer

**Initial Prompt**:
```
I need you to perform a comprehensive code review of the TTS Service Extraction implementation.

READ THESE DOCUMENTS FIRST (in order):

1. CLAUDE.md - Quality standards, TDD requirements
2. docs/design/DD-14-TTS-Service-Extraction.md - Complete specification
3. docs/prompts/DD-14-Implementation-Prompt.md - What should have been implemented
4. docs/prompts/DD-14-Code-Review-Prompt.md - Your review checklist

YOUR TASK:
Follow the code review prompt systematically, checking each section:

1. VibeVoice Client (Section 1)
2. Audio Processor (Section 2)
3. Episode Concatenator (Section 3)
4. Database Layer (Section 4)
5. Segment Processor (Section 5)
6. Worker Main Loop (Section 6)
7. Docker Configuration (Section 7)
8. File Storage (Section 8)
9. Security (Section 9)
10. Observability (Section 10)
11. Integration Testing (Section 11)
12. Test Coverage (Section 12)
13. Code Quality (Section 13)

REVIEW PROCESS:
- Use the TodoWrite tool to track progress through all 13 review sections
- Mark issues as: CRITICAL (must fix), IMPORTANT (should fix), or NICE-TO-HAVE
- Run all automated checks and report results
- Perform manual testing scenarios from the prompt
- Provide a final summary with pass/fail status

START HERE:
Begin with Section 1 (VibeVoice Client Review) and work through systematically.
Report any CRITICAL issues immediately.
```

### Review Checkpoints

**After Automated Checks** (~1 hour):
```
Show me the results of all automated checks:

1. Test results:
   pytest tests/ -v --cov=tts_service --cov-report=term-missing

2. Linting results:
   cd tts_service
   ruff check .
   black --check .
   mypy .

3. Docker build:
   docker build -t podforger-tts:latest tts_service/

Report any failures immediately before proceeding with manual review.
```

**Mid-Review Checkpoint** (~6 hours in):
```
Provide a mid-review status report:

1. Sections completed: [List completed sections]
2. Sections remaining: [List remaining sections]
3. Critical issues found: [Count and brief description]
4. Important issues found: [Count and brief description]
5. Test coverage: [Percentage]
6. Overall assessment so far: [On track / Issues found / Major concerns]
```

**Final Review Summary**:
```
Provide the final code review summary:

PASS/FAIL STATUS:
- [ ] All 36 tests passing
- [ ] Coverage ≥80%
- [ ] No critical issues
- [ ] Security requirements met
- [ ] Docker works correctly
- [ ] Integration tests pass
- [ ] Code quality standards met

CRITICAL ISSUES (must fix before approval): [List or "None"]
IMPORTANT ISSUES (should fix): [List or "None"]
NICE-TO-HAVE IMPROVEMENTS: [List or "None"]

OVERALL VERDICT: [APPROVED / APPROVED WITH CONDITIONS / REJECTED]

NEXT STEPS: [What needs to be done]
```

### Expected Timeline

- **Day 1** (4 hours): Sections 1-6 (Core components)
- **Day 2** (4 hours): Sections 7-10 (Infrastructure and security)
- **Day 3** (4-7 hours): Sections 11-13 (Testing and quality) + Final summary

**Total**: 12-15 hours over 3 days

---

## Phase 3: Issue Resolution (If Needed)

### If Code Review Finds Issues

**For CRITICAL Issues**:
```
The code review identified CRITICAL issues that must be fixed:

[Paste list of critical issues]

Please fix these issues following TDD principles:
1. Write tests that demonstrate the issue (tests should fail)
2. Fix the implementation to make tests pass
3. Verify no regression in existing tests
4. Update documentation if needed

After fixing, run:
pytest tests/ -v --cov=tts_service --cov-report=term-missing

Report when all critical issues are resolved.
```

**For IMPORTANT Issues**:
```
The code review identified important issues that should be fixed:

[Paste list of important issues]

Please address these issues in order of priority.
For each issue:
1. Fix the implementation
2. Add tests if missing
3. Verify linting passes
4. Document any changes

Report when complete.
```

---

## Phase 4: Final Approval and Deployment

### After All Issues Resolved

**Final Verification Prompt**:
```
Perform final verification before deployment:

1. Run complete test suite:
   pytest tests/ -v --cov=tts_service --cov-report=term-missing
   Expected: 36 passed, ≥80% coverage

2. Run linting:
   cd tts_service
   ruff check .
   black --check .
   mypy .
   Expected: No errors

3. Test Docker build and startup:
   docker-compose up -d tts-service
   docker-compose logs -f tts-service
   Expected: Service starts, polls database

4. Run manual end-to-end test:
   [Follow manual test from code review prompt]
   Expected: Complete workflow works

If all checks pass, provide deployment readiness confirmation.
```

### Deployment Steps

**Development Deployment**:
```bash
# On GPU server (development)
cd /path/to/podforger
git pull origin main
docker-compose up -d tts-service
docker-compose logs -f tts-service

# Verify service is working
docker-compose exec tts-service python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

**Production Deployment**:
```bash
# 1. Setup Tailscale VPN (one-time)
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up

# 2. Configure environment variables
cat > .env.prod << EOF
DATABASE_URL=postgresql://tts_service_user:password@100.x.x.x:5432/podforger
STORAGE_BACKEND=local
VIBEVOICE_MODELS_DIR=/app/models
VIBEVOICE_VOICES_DIR=/app/voices
EOF

# 3. Deploy service
docker-compose -f docker-compose.prod.yml up -d tts-service

# 4. Monitor startup
docker-compose -f docker-compose.prod.yml logs -f tts-service

# 5. Verify VPN connectivity
docker-compose -f docker-compose.prod.yml exec tts-service psql $DATABASE_URL -c "SELECT 1;"
```

---

## Common Issues and Solutions

### Issue: Tests Failing During Implementation

**Diagnosis Prompt**:
```
Tests are failing. Help me debug:

1. Show the test output:
   pytest tests/unit/test_[failing_component].py -v

2. Which tests are failing?
3. What are the error messages?
4. Is this expected (RED phase) or unexpected?

If unexpected, let's debug the implementation step by step.
```

### Issue: Coverage Below 80%

**Coverage Improvement Prompt**:
```
Test coverage is below 80%. Help me improve it:

1. Show coverage report:
   pytest tests/ --cov=tts_service --cov-report=term-missing

2. Identify untested code:
   Which files/functions have <80% coverage?

3. For each untested area:
   - Write tests to cover missing lines
   - Focus on critical paths and error handling
   - Aim for 90%+ coverage on core components

Run coverage again after adding tests.
```

### Issue: Docker Build Fails

**Docker Debug Prompt**:
```
Docker build is failing. Help me debug:

1. Show the full build output
2. Which step is failing?
3. What is the error message?

Common issues to check:
- Is FFmpeg being installed correctly?
- Are requirements.txt dependencies valid?
- Is the base image correct?
- Are file paths correct in Dockerfile?

Fix the issue and rebuild:
docker build -t podforger-tts:latest tts_service/
```

### Issue: VPN Connection Problems

**VPN Debug Prompt**:
```
TTS service cannot connect to database via VPN:

1. Check Tailscale status:
   tailscale status

2. Check if both machines are connected:
   - Home server: [IP]
   - Cloud VPS: [IP]

3. Test database connection:
   psql -h 100.x.x.x -U tts_service_user -d podforger -c "SELECT 1;"

4. Check PostgreSQL allows VPN connections:
   # In postgresql.conf:
   listen_addresses = '*'

   # In pg_hba.conf:
   host podforger tts_service_user 100.64.0.0/10 md5

Fix configuration and restart PostgreSQL if needed.
```

---

## Quality Gates

### Gate 1: TDD Compliance (Phase 2)
- ✅ All tests written BEFORE implementation
- ✅ Tests fail initially (RED phase)
- ✅ Tests pass after implementation (GREEN phase)

### Gate 2: Core Functionality (Phase 8)
- ✅ VibeVoice generates audio correctly
- ✅ Audio processor normalizes and converts
- ✅ Segment processor handles complete pipeline

### Gate 3: Integration (Phase 12)
- ✅ Database polling works
- ✅ End-to-end workflow completes
- ✅ Episode concatenation triggers correctly

### Gate 4: Quality (Phase 16)
- ✅ 80%+ test coverage
- ✅ All linting passes
- ✅ No critical code review issues

### Gate 5: Security (Code Review)
- ✅ Restricted database permissions
- ✅ VPN configured correctly
- ✅ No sensitive data in logs

### Gate 6: Production Readiness (Final Verification)
- ✅ Docker deployment works
- ✅ Manual testing successful
- ✅ Monitoring and logging operational

---

## Success Metrics

**Implementation Success**:
- 36 tests passing
- 80%+ code coverage
- Docker builds successfully
- All phases completed in 4 weeks

**Code Review Success**:
- No critical issues
- <5 important issues
- Security requirements met
- All automated checks pass

**Deployment Success**:
- Service runs continuously without crashes
- Processes segments correctly
- Concatenates episodes automatically
- No database lock issues
- VPN connection stable

---

## Documentation References

**For Implementation**:
- Primary: `docs/prompts/DD-14-Implementation-Prompt.md`
- Specification: `docs/design/DD-14-TTS-Service-Extraction.md`
- Checklist: `docs/design/DD-14-Implementation-Checklist.md`
- Standards: `CLAUDE.md`

**For Code Review**:
- Primary: `docs/prompts/DD-14-Code-Review-Prompt.md`
- Specification: `docs/design/DD-14-TTS-Service-Extraction.md`
- Standards: `CLAUDE.md`
- Database: `docs/db_datamodel.md`

**For Deployment**:
- Architecture: `docs/architecture.md`
- Infrastructure: `docs/infrastructure.md`
- Docker: `tts_service/docker-compose.yml`, `tts_service/docker-compose.prod.yml`

---

## Contact Points

If you encounter issues beyond the AI developer/reviewer's scope:

1. **Database Schema Issues**: Review `docs/db_datamodel.md`, check migrations
2. **VibeVoice API Issues**: Reference POC in `tts_service/examples_only_TO_DELETE/` (for patterns only)
3. **Docker/GPU Issues**: Check NVIDIA Container Toolkit installation
4. **VPN Issues**: Tailscale documentation at https://tailscale.com/kb/
5. **Architecture Questions**: Review `docs/architecture.md`

---

**Remember**: The AI developer and AI code reviewer are separate roles. Complete implementation fully before starting code review. This ensures comprehensive validation and prevents premature optimization.
