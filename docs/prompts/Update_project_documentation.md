 Prompt Template

  # Documentation Sync Task

  **Objective**: Update all core project documentation to reflect the current state of the codebase.

  ## Files to Update

  1. **README.md** - Public-facing project overview
  2. **CLAUDE.md** - AI agent guidelines and project context
  3. **podforger.md** - Comprehensive project documentation
  4. **docs/project_roadmap.md** - Task tracking and phase completion
  5. **docs/architecture.md** - System architecture and components
  6. **docs/infrastructure.md** - Deployment and infrastructure details

  ## Update Process

  ### Step 1: Gather Current State
  Run these commands to assess the actual codebase state:

  ```bash
  # Backend stats
  find backend/app/api -name "*.py" | wc -l
  find backend/app/services -name "*.py" | wc -l
  find backend/app/models -name "*.py" | wc -l
  find backend/tests -name "*.py" | wc -l
  ls backend/alembic/versions/*.py | wc -l

  # Frontend stats
  find frontend/app -name "*.tsx" -o -name "*.ts" | wc -l
  find frontend/components -name "*.tsx" | wc -l
  find frontend/tests -name "*.spec.ts" -o -name "*.test.tsx" | wc -l

  # Database tables
  # Check docs/db_datamodel.md header for table count

  # Recent migrations
  ls -la backend/alembic/versions/ | tail -10

  Step 2: Update Each File

  For each file, verify and update:

  README.md

  - Project status and completion percentages
  - Quick start instructions still work
  - Technology versions are current
  - Feature list reflects implemented features

  CLAUDE.md

  - Phase completion status (Phase 1-5 percentages)
  - Go-live blockers list
  - Recent features implemented (F080+)
  - Codebase statistics (API files, services, models, tests)
  - Last Updated date

  podforger.md

  - Executive summary accuracy
  - Feature status table (Complete/In Progress)
  - Project status percentages
  - Codebase statistics match actual counts
  - Recent features section

  docs/project_roadmap.md

  - Phase completion percentages
  - Task status (✅/🔄/⏸️) accuracy
  - Recent milestones section
  - Go-live blockers current status
  - Last Updated date

  docs/architecture.md

  - Component diagram accuracy
  - Technology versions current
  - Service counts match codebase
  - Integration patterns still valid

  docs/infrastructure.md

  - Component status table
  - Docker configuration current
  - Environment variables complete
  - Deployment procedures accurate

  Step 3: Consistency Checks

  Ensure these values are IDENTICAL across all docs:
  - Phase completion percentages
  - Codebase statistics (API files, services, models, tests, tables, migrations)
  - Go-live blockers list
  - Recent features list
  - Technology versions

  Step 4: Update Metadata

  In each file, update:
  - Last Updated: YYYY-MM-DD (use today's date)
  - Version numbers if applicable

  Output Format

  For each file changed, provide:
  1. Summary of changes made
  2. Any discrepancies found between docs and actual codebase
  3. Recommendations for future updates

  Important Rules

  - DO NOT change functionality descriptions without verifying code
  - DO NOT invent statistics - verify with actual file counts
  - DO NOT update dates without making substantive changes
  - ALWAYS maintain consistent numbers across all files
  - ALWAYS preserve existing formatting and structure

  ---

  ## Quick Version (Copy-Paste Ready)

  Update project documentation to reflect current codebase state.

  Files: README.md, CLAUDE.md, podforger.md, docs/project_roadmap.md, docs/architecture.md, docs/infrastructure.md

  Tasks:
  1. Run file counts to get actual backend/frontend/test statistics
  2. Check recent alembic migrations for new features
  3. Update phase completion percentages consistently across ALL files
  4. Update codebase statistics (API files, services, models, tests, tables, migrations)
  5. Verify go-live blockers list is current
  6. Update "Last Updated" dates
  7. Ensure all numbers match between documents

  Report any discrepancies found between documentation and actual codebase.

  ---

  ## Slash Command Version

  If you want to create a custom slash command, save this to `.claude/commands/sync-docs.md`:

  ```markdown
  Update all core project documentation to reflect current codebase state.

  Files to sync:
  - README.md
  - CLAUDE.md
  - podforger.md
  - docs/project_roadmap.md
  - docs/architecture.md
  - docs/infrastructure.md

  Process:
  1. Gather actual statistics from codebase (file counts, migration count, table count)
  2. Compare documented values against actual values
  3. Update all inconsistent values
  4. Ensure cross-document consistency
  5. Update Last Updated dates
  6. Report changes made and any issues found

  Focus: Accuracy and consistency over comprehensiveness.

  Then use with: /project:sync-docs