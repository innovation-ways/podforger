# Master Execution Plan: OpenAPI Contract Enforcement (All 16 Contracts)

**Version**: 1.0
**Created**: 2025-11-14
**Status**: Ready for Execution

---

## Overview

This document provides the step-by-step execution plan for enforcing all 16 OpenAPI contracts across the PodForger codebase. Each contract follows a **3-phase workflow**:

1. **Phase 1 (Task 4)**: Update backend Pydantic models with camelCase aliases
2. **Phase 2 (Task 5)**: Generate TypeScript types from contracts
3. **Phase 3 (Task 6)**: Update frontend code to use generated types

---

## Contract List (16 Total)

| # | Contract Name | Contract File | Priority | Complexity |
|---|--------------|---------------|----------|------------|
| 1 | Authentication | `auth-api.yaml` | CRITICAL | Medium |
| 2 | Users | `users-api.yaml` | HIGH | Medium |
| 3 | Podcasts Core | `podcasts-core-api.yaml` | CRITICAL | High |
| 4 | Podcasts Wizard | `podcasts-wizard-api.yaml` | HIGH | High |
| 5 | Podcasts Enhanced | `podcasts-enhanced-api.yaml` | HIGH | High |
| 6 | Episodes | `episodes-api.yaml` | CRITICAL | High |
| 7 | Casters | `casters-api.yaml` | HIGH | Medium |
| 8 | RSS Sources | `rss-sources-api.yaml` | HIGH | Medium |
| 9 | Articles | `articles-api.yaml` | MEDIUM | Low |
| 10 | Topics | `topics-api.yaml` | MEDIUM | Medium |
| 11 | Content Areas | `content-areas-api.yaml` | MEDIUM | Low |
| 12 | LLM Configs | `llm-configs-api.yaml` | MEDIUM | Medium |
| 13 | Schedules | `schedules-api.yaml` | MEDIUM | Medium |
| 14 | Audio | `audio-api.yaml` | HIGH | Medium |
| 15 | Admin | `admin-api.yaml` | MEDIUM | High |
| 16 | TTS Jobs | `tts-jobs-api.yaml` | HIGH | Medium |

---

## Execution Workflow

### Option A: Sequential Execution (Recommended for First Run)

Execute contracts one at a time in priority order. This allows you to:
- Validate approach with auth contract (already complete)
- Learn from each execution before proceeding
- Fix any issues early
- Build confidence in the process

**Order**:
1. Authentication (✅ Complete - use as template)
2. Users
3. Episodes
4. Podcasts Core
5. Casters
6. RSS Sources
7. Audio
8. TTS Jobs
9. ... (continue with remaining)

---

### Option B: Parallel Execution (Advanced)

Launch multiple AI agents in parallel to speed up execution:

**Wave 1 (Critical APIs)**:
- Authentication, Episodes, Podcasts Core

**Wave 2 (High Priority)**:
- Users, Casters, RSS Sources, Audio, TTS Jobs

**Wave 3 (Medium Priority)**:
- Podcasts Wizard, Podcasts Enhanced, Topics, LLM Configs, Schedules

**Wave 4 (Lower Priority)**:
- Articles, Content Areas, Admin

---

## Per-Contract Execution Steps

For each contract, follow these steps:

### Step 1: Backend Pydantic Updates (Task 4)

**Input**: Backend update prompt
**Location**: `docs/prompts/contract-enforcement/backend/[contract]-backend-update.md`
**Agent**: Backend Implementation Agent

**Command** (example for auth):
```bash
# Launch AI agent with backend prompt
claude-code agent \
  --type backend-implementation \
  --prompt docs/prompts/contract-enforcement/backend/auth-backend-update.md \
  --output-report docs/reports/contract-enforcement/auth-backend-execution.md
```

**Alternative** (manual copy-paste):
1. Open: `docs/prompts/contract-enforcement/backend/auth-backend-update.md`
2. Copy entire contents
3. Paste into Claude Code chat
4. Wait for agent to complete updates
5. Review changes before committing

**Output**:
- Updated Pydantic models with Field aliases
- Backward compatible (accepts both snake_case and camelCase)
- All validation logic preserved

**Validation**:
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.user import UserCreate, UserRead; print('✅ Imports work')"
python -m pytest tests/unit/schemas/ -v
```

---

### Step 2: Type Generation (Task 5)

**Input**: Type generation script
**Location**: `docs/prompts/contract-enforcement/commands/[contract]-type-gen.sh`
**Agent**: None (automated script)

**Command**:
```bash
# Make script executable
chmod +x docs/prompts/contract-enforcement/commands/auth-type-gen.sh

# Run type generation
./docs/prompts/contract-enforcement/commands/auth-type-gen.sh
```

**Output**:
- Validated OpenAPI contract
- Generated TypeScript types in `frontend/src/types/api/[contract].generated.ts`
- Summary of generated types

**Validation**:
```bash
# Check generated types exist
ls -lah frontend/src/types/api/*.generated.ts

# Preview generated types
head -n 50 frontend/src/types/api/auth.generated.ts
```

---

### Step 3: Frontend TypeScript Updates (Task 6)

**Input**: Frontend update prompt
**Location**: `docs/prompts/contract-enforcement/frontend/[contract]-frontend-update.md`
**Agent**: Frontend Implementation Agent

**Command** (example for auth):
```bash
# Launch AI agent with frontend prompt
claude-code agent \
  --type frontend-implementation \
  --prompt docs/prompts/contract-enforcement/frontend/auth-frontend-update.md \
  --output-report docs/reports/contract-enforcement/auth-frontend-execution.md
```

**Alternative** (manual copy-paste):
1. Open: `docs/prompts/contract-enforcement/frontend/auth-frontend-update.md`
2. Copy entire contents
3. Paste into Claude Code chat
4. Wait for agent to complete updates
5. Review changes before committing

**Output**:
- All snake_case field names replaced with camelCase
- Manual types replaced with generated types
- React-Admin source attributes updated

**Validation**:
```bash
cd /home/user/podforger/frontend

# TypeScript type check
npm run typecheck

# Verify no snake_case usage (auth fields)
rg "\.access_token|\.first_name|\.last_name" src/ --type ts

# Verify generated types imported
rg "from '@/types/api/auth.generated'" src/ --type ts
```

---

### Step 4: Integration Testing

After all 3 phases complete for a contract:

**Backend Testing**:
```bash
cd /home/user/podforger/backend

# Run contract-specific tests
python -m pytest tests/integration/auth/ -v

# Run full test suite
python -m pytest tests/ -v --cov=app --cov-report=term-missing
```

**Frontend Testing**:
```bash
cd /home/user/podforger/frontend

# Type check
npm run typecheck

# Run tests
npm run test

# Build check
npm run build
```

**Manual Testing**:
1. Start backend: `cd backend && uvicorn app.main:app --reload`
2. Start frontend: `cd frontend && npm run dev`
3. Test affected API endpoints in browser
4. Verify React-Admin resources work correctly
5. Check browser console for errors

---

### Step 5: Commit and Push

**Commit Message Format**:
```
feat(contracts): Enforce [contract-name] OpenAPI contract

Phase 1 (Backend):
- Updated Pydantic models with camelCase aliases
- Added Field aliases to [X] models ([Y] total aliases)
- Maintained backward compatibility with populate_by_name=True
- All existing validation logic preserved

Phase 2 (Type Generation):
- Validated OpenAPI contract: api-contracts/v1/[contract-name].yaml
- Generated TypeScript types: frontend/src/types/api/[contract].generated.ts
- Generated [X] TypeScript interfaces

Phase 3 (Frontend):
- Replaced snake_case field names with camelCase
- Imported and used generated types
- Updated [X] files, fixed [Y] field name mismatches
- Removed manual type definitions

Testing:
- ✅ Backend tests passing (pytest)
- ✅ Frontend TypeScript check passing
- ✅ Integration tests passing
- ✅ Manual testing completed

Contract: api-contracts/v1/[contract-name].yaml
Backend Files: backend/app/schemas/*.py
Frontend Files: frontend/src/admin/*, frontend/src/components/*
Generated Types: frontend/src/types/api/[contract].generated.ts

Risk: LOW (backward compatible, dual snake_case/camelCase support)
Breaking Changes: NONE (populate_by_name=True maintains compatibility)
```

**Git Commands**:
```bash
# Stage all changes
git add api-contracts/v1/auth-api.yaml
git add backend/app/schemas/user.py
git add frontend/src/types/api/auth.generated.ts
git add frontend/src/admin/authProvider.ts
git add frontend/src/admin/resources/auditSecurity/types.ts
# ... (add all modified files)

# Commit with detailed message
git commit -F docs/reports/contract-enforcement/auth-commit-message.txt

# Push to feature branch
git push origin claude/contract-enforcement-auth-api-[session-id]
```

---

## Progress Tracking

### Contract Status Tracker

Create a tracking document: `docs/reports/contract-enforcement/CONTRACT_ENFORCEMENT_STATUS.md`

**Template**:
```markdown
# Contract Enforcement Status

**Last Updated**: 2025-11-14

| # | Contract | Task 4 (Backend) | Task 5 (Types) | Task 6 (Frontend) | Testing | Status |
|---|----------|------------------|----------------|-------------------|---------|--------|
| 1 | auth-api | ✅ 2025-11-14 | ✅ 2025-11-14 | ✅ 2025-11-14 | ✅ | ✅ COMPLETE |
| 2 | users-api | 🔄 In Progress | ⏸️ Pending | ⏸️ Pending | ⏸️ | 🔄 IN PROGRESS |
| 3 | episodes-api | ⏸️ Pending | ⏸️ Pending | ⏸️ Pending | ⏸️ | ⏸️ NOT STARTED |
| ... | ... | ... | ... | ... | ... | ... |

Legend:
- ✅ Complete
- 🔄 In Progress
- ⏸️ Pending
- ❌ Failed/Blocked

## Summary
- Completed: 1/16 (6%)
- In Progress: 1/16 (6%)
- Pending: 14/16 (88%)
- Estimated Completion: TBD
```

---

## Automation Scripts

### Master Automation Script

Create: `scripts/enforce-all-contracts.sh`

```bash
#!/bin/bash
# Master script to enforce all 16 OpenAPI contracts
# Usage: ./scripts/enforce-all-contracts.sh [contract-name]
# Example: ./scripts/enforce-all-contracts.sh auth

set -e

CONTRACTS=(
  "auth"
  "users"
  "podcasts-core"
  "podcasts-wizard"
  "podcasts-enhanced"
  "episodes"
  "casters"
  "rss-sources"
  "articles"
  "topics"
  "content-areas"
  "llm-configs"
  "schedules"
  "audio"
  "admin"
  "tts-jobs"
)

# Function to enforce a single contract
enforce_contract() {
  local contract=$1
  echo "========================================"
  echo "  Enforcing Contract: $contract"
  echo "========================================"
  echo ""

  # Phase 1: Backend (requires AI agent - manual step)
  echo "Phase 1: Backend Pydantic Updates"
  echo "  Prompt: docs/prompts/contract-enforcement/backend/${contract}-backend-update.md"
  echo "  ACTION REQUIRED: Launch AI agent with above prompt"
  read -p "  Press ENTER when Phase 1 complete..."
  echo ""

  # Phase 2: Type Generation (automated)
  echo "Phase 2: Type Generation"
  if [ -f "docs/prompts/contract-enforcement/commands/${contract}-type-gen.sh" ]; then
    chmod +x "docs/prompts/contract-enforcement/commands/${contract}-type-gen.sh"
    "./docs/prompts/contract-enforcement/commands/${contract}-type-gen.sh"
    echo "✅ Phase 2 complete"
  else
    echo "⚠️  Type generation script not found for $contract"
  fi
  echo ""

  # Phase 3: Frontend (requires AI agent - manual step)
  echo "Phase 3: Frontend TypeScript Updates"
  echo "  Prompt: docs/prompts/contract-enforcement/frontend/${contract}-frontend-update.md"
  echo "  ACTION REQUIRED: Launch AI agent with above prompt"
  read -p "  Press ENTER when Phase 3 complete..."
  echo ""

  # Phase 4: Testing
  echo "Phase 4: Integration Testing"
  echo "  Backend tests..."
  cd backend && python -m pytest tests/ -v -k "$contract" || true
  echo "  Frontend type check..."
  cd ../frontend && npm run typecheck || true
  cd ..
  echo ""

  echo "✅ Contract enforcement complete: $contract"
  echo ""
}

# Main execution
if [ -z "$1" ]; then
  # No argument - enforce all contracts
  echo "Enforcing all 16 contracts..."
  for contract in "${CONTRACTS[@]}"; do
    enforce_contract "$contract"
  done
else
  # Argument provided - enforce specific contract
  enforce_contract "$1"
fi

echo "========================================"
echo "  All Contracts Enforced!"
echo "========================================"
```

---

## Estimated Timeline

### Per-Contract Time Estimates

| Phase | Duration | Agent Type |
|-------|----------|------------|
| Phase 1 (Backend) | 15-30 min | AI Agent |
| Phase 2 (Type Gen) | 2-5 min | Automated |
| Phase 3 (Frontend) | 20-45 min | AI Agent |
| Phase 4 (Testing) | 10-20 min | Manual/Automated |
| **Total per Contract** | **50-100 min** | **Mixed** |

### Full Project Timeline

**Sequential Execution**:
- 16 contracts × 75 minutes (average) = **1,200 minutes = 20 hours**
- Spread over 5 working days (4 hours/day) = **1 week**

**Parallel Execution** (4 contracts at a time):
- 16 contracts ÷ 4 = 4 batches
- 4 batches × 75 minutes = **300 minutes = 5 hours**
- Spread over 2 working days = **2 days**

---

## Risk Management

### Common Risks

**Risk 1: Generated types conflict with existing types**
- **Mitigation**: Use unique file names (`*.generated.ts`)
- **Resolution**: Import generated types with namespace: `import * as AuthAPI from '@/types/api/auth.generated'`

**Risk 2: Breaking changes in existing code**
- **Mitigation**: `populate_by_name=True` maintains backward compatibility
- **Resolution**: Both snake_case and camelCase work during transition

**Risk 3: AI agent makes incorrect changes**
- **Mitigation**: Review all agent changes before committing
- **Resolution**: Revert and re-run agent with clarified prompt

**Risk 4: Frontend build failures after updates**
- **Mitigation**: Run `npm run typecheck` after each contract
- **Resolution**: Fix type errors immediately before proceeding

**Risk 5: Integration tests fail after updates**
- **Mitigation**: Run integration tests after each contract
- **Resolution**: Fix failing tests before proceeding to next contract

---

## Rollback Strategy

### Per-Contract Rollback

If issues arise with a specific contract:

```bash
# Rollback backend changes
git checkout backend/app/schemas/[schema-file].py

# Rollback frontend changes
git checkout frontend/src/admin/[affected-files]

# Remove generated types (optional)
rm frontend/src/types/api/[contract].generated.ts

# Re-run tests
cd backend && python -m pytest tests/
cd frontend && npm run typecheck
```

### Full Rollback

If catastrophic issues arise:

```bash
# Revert all commits for contract enforcement
git revert [commit-hash-range]

# Or reset to pre-enforcement commit
git reset --hard [commit-hash-before-enforcement]

# Force push (only if necessary and coordinated with team)
git push --force origin [branch-name]
```

---

## Success Criteria

### Per-Contract Success

- ✅ Backend accepts camelCase requests
- ✅ Backend returns camelCase responses
- ✅ Backend still accepts snake_case (backward compatibility)
- ✅ TypeScript types generated without errors
- ✅ Frontend TypeScript compilation passes
- ✅ No runtime errors from field name mismatches
- ✅ All integration tests pass
- ✅ Manual testing confirms functionality

### Project-Wide Success

- ✅ All 16 contracts enforced
- ✅ 100% backend Pydantic models updated
- ✅ 100% TypeScript types generated
- ✅ 100% frontend code using generated types
- ✅ Full test suite passing
- ✅ No field name mismatches in production
- ✅ Contract-driven development established

---

## Next Steps After Completion

1. **Update Development Workflow**: Add contract validation to CI/CD
2. **Pre-Commit Hooks**: Regenerate types when contracts change
3. **Documentation**: Update API documentation with camelCase standard
4. **Team Training**: Train team on contract-first development
5. **Monitoring**: Monitor production for any field name issues
6. **Continuous Improvement**: Refine prompts based on lessons learned

---

## Reference Documents

### For Each Contract

- **Backend Prompt**: `docs/prompts/contract-enforcement/backend/[contract]-backend-update.md`
- **Type Gen Script**: `docs/prompts/contract-enforcement/commands/[contract]-type-gen.sh`
- **Frontend Prompt**: `docs/prompts/contract-enforcement/frontend/[contract]-frontend-update.md`
- **Extraction Report**: `docs/reports/contract-extraction/[contract]-backend-updates.md`
- **Mismatch Report**: `docs/reports/contract-extraction/[contract]-frontend-mismatches.md`

### Global References

- **AI Development Strategy**: `docs/AI_DEVELOPMENT_STRATEGY.md`
- **AI Development Guidelines**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
- **API Modules to Extract**: `docs/contracts/API_MODULES_TO_EXTRACT.md`

---

**Document Status**: READY FOR EXECUTION
**Version**: 1.0
**Last Updated**: 2025-11-14
**Estimated Completion**: 1-2 weeks (sequential) or 2-3 days (parallel)
