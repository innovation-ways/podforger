# Automation Scripts

This directory contains automation scripts for the AI-driven development workflow.

## Overview

These scripts automate contract validation, type generation, and quality checks as defined in the AI Development Strategy (docs/AI_DEVELOPMENT_STRATEGY.md).

## Scripts

### 1. validate-and-generate-types.sh

**Purpose**: Automated contract validation and type generation (Phase 2 - Workflow A)

**What it does**:
- Validates all OpenAPI contracts in `api-contracts/v1/`
- Generates TypeScript types for frontend (`frontend/src/types/api.generated.ts`)
- Generates Pydantic models for backend (`backend/app/schemas/api.generated.py`)
- Verifies generated types compile correctly
- Creates validation report in `docs/reports/contract-validation-report.md`

**Usage**:
```bash
./scripts/validate-and-generate-types.sh
```

**Requirements**:
- Node.js and npm (for TypeScript generation)
- Python 3.11+ (for Pydantic generation)
- `openapi-spec-validator` (pip install openapi-spec-validator)
- `datamodel-code-generator` (pip install datamodel-code-generator)
- `openapi-typescript` (npm install -g openapi-typescript)

**Exit codes**:
- 0: Success
- 1: Contract validation failed
- 2: Type generation failed
- 3: Type compilation failed

**When to run**:
- After modifying OpenAPI contracts
- Before committing contract changes (via pre-commit hook)
- In CI/CD pipeline (via GitHub Actions)
- Phase 2 of Workflow A (automatic)

---

### 2. validate-db-schema-consistency.py

**Purpose**: Database schema consistency validation (Phase 6 - Workflow A)

**What it does**:
- Parses `docs/db_datamodel.md` for documented schema
- Connects to database and extracts actual schema
- Validates all documented tables exist in database
- Validates Alembic migrations are consistent
- Reports any schema drift

**Usage**:
```bash
# Use default database URL
python scripts/validate-db-schema-consistency.py

# Or override with environment variable
DATABASE_URL=postgresql://user:pass@localhost/db python scripts/validate-db-schema-consistency.py
```

**Requirements**:
- Python 3.11+
- SQLAlchemy (pip install sqlalchemy)
- Alembic (pip install alembic)
- PostgreSQL driver (pip install psycopg2-binary)
- Running database instance

**Exit codes**:
- 0: All validations passed
- 1: Schema inconsistencies found
- 2: Configuration or connection error

**When to run**:
- After database migrations
- Before deploying schema changes
- Phase 6 of Workflow A (Integration Validation)
- In CI/CD pipeline

---

### 3. pre-commit-type-generation.sh

**Purpose**: Git pre-commit hook for automatic type generation

**What it does**:
- Detects if OpenAPI contracts changed in staged files
- Automatically regenerates types if contracts changed
- Stages generated types for commit
- Prevents commit if type generation fails

**Installation**:
```bash
# Via copy
cp scripts/pre-commit-type-generation.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit

# Via symbolic link (recommended - auto-updates)
ln -sf ../../scripts/pre-commit-type-generation.sh .git/hooks/pre-commit
```

**Behavior**:
- If no contract changes: Skip type generation
- If contracts changed: Run validation and generation
- If generation succeeds: Stage types and proceed with commit
- If generation fails: Abort commit with error message

**Bypass** (emergency only):
```bash
git commit --no-verify -m "Emergency commit"
```

---

## GitHub Actions Workflows

### contract-validation.yml

**Location**: `.github/workflows/contract-validation.yml`

**Purpose**: Automated contract validation on pull requests

**Triggers**:
- Pull requests to main or develop branches
- Changes to `api-contracts/**/*.yaml`
- Changes to generated types
- Manual workflow dispatch

**Jobs**:

1. **validate-contracts**:
   - Validates all OpenAPI contracts
   - Generates TypeScript types and Pydantic models
   - Verifies generated types match committed versions
   - Fails PR if types out of sync
   - Uploads validation report as artifact
   - Comments on PR with fix instructions (if failed)

2. **validate-db-schema**:
   - Spins up PostgreSQL test database
   - Runs Alembic migrations
   - Validates schema consistency
   - Reports any schema drift

**Configuration**:
- Runs on Ubuntu latest
- Uses Python 3.11 and Node.js 18
- 30-day retention for validation reports

---

## Installation

### Quick Start

```bash
# 1. Install Python dependencies
pip install openapi-spec-validator datamodel-code-generator mypy sqlalchemy alembic psycopg2-binary

# 2. Install Node.js dependencies
npm install -g openapi-typescript

# 3. Make scripts executable
chmod +x scripts/validate-and-generate-types.sh
chmod +x scripts/pre-commit-type-generation.sh
chmod +x scripts/validate-db-schema-consistency.py

# 4. Install pre-commit hook (optional but recommended)
ln -sf ../../scripts/pre-commit-type-generation.sh .git/hooks/pre-commit

# 5. Test type generation
./scripts/validate-and-generate-types.sh
```

### Verify Installation

```bash
# Test contract validation
./scripts/validate-and-generate-types.sh

# Test database validation (requires running database)
DATABASE_URL=postgresql://user:pass@localhost/db python scripts/validate-db-schema-consistency.py

# Test pre-commit hook
# (Make a change to api-contracts/v1/*.yaml and try to commit)
```

---

## Integration with Workflows

### Workflow A (Full Pipeline)

**Phase 2: Contract Validation & Code Generation**
- Agent: Contract Validator Agent
- Script: `validate-and-generate-types.sh`
- Automated: 95%

**Phase 6: Integration Validation**
- Agent: Validation Gate (automated)
- Scripts:
  - `validate-and-generate-types.sh` (re-run)
  - `validate-db-schema-consistency.py`
- Automated: 100%

### Workflow B (Fast Track)

**Not used** - Workflow B doesn't modify contracts or schema

### CI/CD Integration

**Pre-Commit** (Local):
- Hook: `pre-commit-type-generation.sh`
- Runs: On every commit with contract changes

**GitHub Actions** (CI):
- Workflow: `contract-validation.yml`
- Runs: On every pull request
- Ensures: Types stay synchronized with contracts

---

## Troubleshooting

### "openapi-spec-validator not found"

```bash
pip install openapi-spec-validator
```

### "datamodel-codegen command not found"

```bash
pip install datamodel-code-generator
```

### "npx: command not found"

Install Node.js and npm:
```bash
# Ubuntu/Debian
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# macOS
brew install node
```

### "Database connection failed"

Check database is running:
```bash
docker-compose ps  # If using Docker
psql -U podforger -d podforger -c "SELECT version();"  # Direct connection
```

Set correct DATABASE_URL:
```bash
export DATABASE_URL=postgresql://user:password@host:port/database
```

### Pre-commit hook not running

Ensure hook is executable:
```bash
chmod +x .git/hooks/pre-commit
```

Check hook is installed:
```bash
ls -la .git/hooks/pre-commit
```

### Type generation fails with "Invalid YAML"

Validate contract manually:
```bash
openapi-spec-validator api-contracts/v1/your-contract.yaml
```

Fix YAML syntax errors before running type generation.

---

## Best Practices

1. **Run type generation before committing**:
   ```bash
   ./scripts/validate-and-generate-types.sh
   git add frontend/src/types/api.generated.ts backend/app/schemas/api.generated.py
   git commit -m "Update types from contract changes"
   ```

2. **Never manually edit generated files**:
   - `frontend/src/types/api.generated.ts` - Auto-generated
   - `backend/app/schemas/api.generated.py` - Auto-generated
   - Always modify OpenAPI contracts, then regenerate

3. **Update db_datamodel.md before schema changes**:
   ```bash
   # 1. Update docs/db_datamodel.md
   # 2. Create Alembic migration
   # 3. Run validation
   python scripts/validate-db-schema-consistency.py
   ```

4. **Use pre-commit hook in development**:
   - Prevents committing out-of-sync types
   - Catches contract errors early
   - Saves time in code review

5. **Monitor GitHub Actions**:
   - Review validation reports
   - Fix failures before merging PRs
   - Don't bypass checks

---

## Future Enhancements

Potential additions:
- Contract breaking change detection
- Schema migration validation (up/down tests)
- Contract versioning automation
- Performance regression detection
- Security vulnerability scanning

---

## Support

For issues or questions:
1. Check troubleshooting section above
2. Review workflow documentation in `docs/workflows/`
3. Consult AI_DEVELOPMENT_STRATEGY.md
4. Create GitHub issue

---

**Last Updated**: 2025-11-14
**Version**: 1.0
**Maintained by**: PodForger Development Team
