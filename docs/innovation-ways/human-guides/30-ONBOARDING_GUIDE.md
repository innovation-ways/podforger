# Developer Onboarding Guide

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Human Developers (New Team Members)

---

## Welcome!

Welcome to Innovation Ways! This guide will help you get up to speed with our development environment, tools, and processes. By the end of Day 1, you'll have a working development environment and understand our workflow.

---

## Day 1: Environment Setup


### Step 1: Install Required Software

```bash
# macOS (using Homebrew)
brew install python@3.12 node@20 docker git

# Or Ubuntu/WSL2
sudo apt update
sudo apt install python3.12 python3.12-venv nodejs npm docker.io git

# Verify installations
python3 --version  # Should be 3.12+
node --version     # Should be 20+
docker --version   # Should be 24+
git --version      # Should be 2.40+
```

### Step 2: Install Development Tools

```bash
# Allure for test reports
npm install -g allure-commandline

# Install Playwright browsers (for E2E tests)
npx playwright install chromium

# Verify Allure
allure --version
```

### Step 3: Clone the Repository

```bash
# Clone with SSH (recommended)
git clone git@github.com:your-org/your-project.git
cd your-project

# Or HTTPS
git clone https://github.com/your-org/your-project.git
```

### Step 4: Set Up Backend

```bash
# Create virtual environment
python3.12 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt
pip install -r backend/requirements-test.txt

# Verify installation
python -c "import fastapi; print(fastapi.__version__)"
```

### Step 5: Set Up Frontend

```bash
cd frontend
npm install
cd ..

# Verify installation
cd frontend && npm run type-check && cd ..
```

### Step 6: Set Up Environment Variables

```bash
# Copy example environment files
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local

# Edit with your local settings
# Ask a team member for any secrets needed
```

### Step 7: Start Local Services

```bash
# Start database and other services
docker compose up -d

# Verify services are running
docker compose ps

# Run database migrations
cd backend
alembic upgrade head
cd ..
```

### Step 8: Verify Everything Works

```bash
# Run backend tests
make allure-unit

# Run frontend tests
cd frontend && npm run test && cd ..

# Start development servers (in separate terminals)
# Terminal 1: Backend
cd backend && uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend && npm run dev
```

Visit:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs
- Database Admin: http://localhost:5050 (if pgAdmin configured)

---

## Day 1: Verification Checklist

By end of Day 1, verify:

- [ ] Can run `make allure-unit` successfully
- [ ] Can run `make allure-integration` successfully
- [ ] Can access frontend at localhost:3000
- [ ] Can access API docs at localhost:8000/docs
- [ ] Can connect to database
- [ ] Git is configured with your email
- [ ] Can push to a test branch

---

## Week 1: Understanding the Codebase

### Day 2: Architecture Overview

1. **Read the documentation**:
   - `docs/innovation-ways/core/01-PHILOSOPHY_PRINCIPLES.md`
   - `docs/innovation-ways/core/02-TECHNOLOGY_STACK.md`
   - `docs/innovation-ways/core/03-ARCHITECTURE_PATTERNS.md`

2. **Explore the codebase structure**:
   ```
   project/
   ├── backend/
   │   ├── app/
   │   │   ├── api/v1/          # API endpoints
   │   │   ├── models/          # Database models
   │   │   ├── schemas/         # Pydantic schemas
   │   │   ├── services/        # Business logic
   │   │   └── core/            # Configuration, utilities
   │   └── tests/
   ├── frontend/
   │   ├── app/                 # Next.js pages
   │   ├── components/          # React components
   │   ├── lib/                 # Utilities, hooks, API clients
   │   └── tests/
   └── docs/
   ```

3. **Trace a feature end-to-end**:
   - Pick a simple feature (e.g., user profile)
   - Follow the code from frontend → API → service → database
   - Understand how data flows

### Day 3: Development Workflow

1. **Read the workflow documentation**:
   - `docs/innovation-ways/process/10-DEVELOPMENT_WORKFLOW.md`
   - `docs/innovation-ways/process/14-CODE_REVIEW_PROCESS.md`

2. **Understand the workflows**:
   - **Workflow A** (Full Pipeline): For complex features
   - **Workflow B** (Fast Track): For bug fixes

3. **Practice the git workflow**:
   ```bash
   # Create a feature branch
   git checkout -b feature/onboarding-practice

   # Make a small change (e.g., fix a typo in comments)
   # Commit with conventional commit message
   git commit -m "docs: fix typo in user service comments"

   # Push and create PR (for practice)
   git push -u origin feature/onboarding-practice
   ```

### Day 4: Testing

1. **Read testing documentation**:
   - `docs/innovation-ways/process/12-TESTING_STRATEGY.md`
   - `docs/innovation-ways/process/15-TESTING_TOOLING_GUIDE.md`

2. **Run different test types**:
   ```bash
   # Unit tests
   make allure-unit

   # Integration tests
   make allure-integration

   # View test report
   make allure-serve

   # E2E tests
   make e2e-headed  # Watch tests run
   ```

3. **Write a simple test**:
   - Pick an untested utility function
   - Write a unit test following existing patterns
   - Verify it passes

### Day 5: First Contribution

1. **Pick a "good first issue"** from the issue tracker
2. **Follow Workflow B** for a small fix:
   - Analyze the issue
   - Write a failing test
   - Implement the fix
   - Verify tests pass
   - Create a PR

---

## Week 2: Going Deeper

### Database & Migrations

1. **Read**: `docs/innovation-ways/process/11-DATABASE_MANAGEMENT.md`
2. **Review**: `docs/db_datamodel.md` (schema documentation)
3. **Practice**:
   ```bash
   # View migration history
   alembic history

   # Create a practice migration (don't commit)
   alembic revision -m "practice migration"

   # View the generated file
   # Delete it when done practicing
   ```

### Quality Standards

1. **Read**: `docs/innovation-ways/core/04-QUALITY_STANDARDS.md`
2. **Understand**:
   - Definition of Done checklist
   - Code quality metrics
   - Security requirements

### CI/CD Pipeline

1. **Read**: `docs/innovation-ways/process/13-CICD_PIPELINE.md`
2. **Review** a recent PR to see CI results
3. **Understand** the deployment process

---

## Key Commands Reference

```bash
# Development
docker compose up -d           # Start services
docker compose down            # Stop services
docker compose logs -f         # View logs

# Backend
cd backend
source ../.venv/bin/activate   # Activate virtualenv
uvicorn app.main:app --reload  # Start dev server
alembic upgrade head           # Run migrations
alembic downgrade -1           # Rollback migration

# Frontend
cd frontend
npm run dev                    # Start dev server
npm run build                  # Build for production
npm run type-check             # TypeScript check

# Testing
make allure-unit               # Backend unit tests
make allure-integration        # Backend integration tests
make allure-all                # All backend tests
make allure-serve              # View test report
make e2e                       # E2E tests (headless)
make e2e-headed                # E2E tests (visible browser)

# Quality
make lint                      # Run linting
make format                    # Auto-format code
make security                  # Security scan
```

---

## Getting Help

### Documentation

| Topic | Location |
|-------|----------|
| Architecture | `docs/innovation-ways/core/` |
| Workflows | `docs/innovation-ways/process/` |
| Database schema | `docs/db_datamodel.md` |
| API documentation | http://localhost:8000/docs |

### People

| Question | Who to Ask |
|----------|------------|
| Architecture decisions | Tech Lead |
| Frontend questions | Frontend Lead |
| Backend questions | Backend Lead |
| DevOps/deployment | DevOps Engineer |
| General onboarding | Your Buddy |

### Channels

| Channel | Purpose |
|---------|---------|
| #dev-general | General development discussion |
| #dev-help | Questions and troubleshooting |
| #deployments | Deployment notifications |
| #code-review | PR review requests |

---

## Common Onboarding Issues

### "Docker containers won't start"

```bash
# Check if Docker is running
docker info

# Check if ports are in use
lsof -i :5432  # PostgreSQL
lsof -i :6379  # Redis

# Try stopping and starting fresh
docker compose down -v
docker compose up -d
```

### "Tests fail locally but pass in CI"

```bash
# Ensure clean state
docker compose down -v
docker compose up -d

# Wait for services to be ready
sleep 10

# Run migrations
cd backend && alembic upgrade head && cd ..

# Try again
make allure-integration
```

### "Can't connect to database"

```bash
# Check if PostgreSQL is running
docker compose ps

# Check connection
docker compose exec postgres psql -U <username> -d <database>

# Verify .env has correct DATABASE_URL
cat backend/.env | grep DATABASE
```

### "Frontend build fails"

```bash
# Clear caches
cd frontend
rm -rf .next node_modules
npm install
npm run build
```

---

## First Week Checklist

### Day 1
- [ ] Environment fully set up
- [ ] All tests pass locally
- [ ] Can access dev servers

### Day 2
- [ ] Read core documentation
- [ ] Understand project structure
- [ ] Traced a feature end-to-end

### Day 3
- [ ] Understand Workflow A and B
- [ ] Practiced git workflow
- [ ] Created a practice PR

### Day 4
- [ ] Run all test types
- [ ] View Allure report
- [ ] Written a simple test

### Day 5
- [ ] Completed first contribution
- [ ] PR reviewed and merged
- [ ] Celebrated! 🎉

---

## Resources

### Internal

- Innovation Ways Documentation: `docs/innovation-ways/`
- Project README: `README.md`
- Backend specifics: `backend/CLAUDE.md`
- Frontend specifics: `frontend/CLAUDE.md`

### External

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Next.js Documentation](https://nextjs.org/docs)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/)
- [Playwright Documentation](https://playwright.dev/)

---

**Welcome aboard! We're excited to have you on the team!**

---

**Document End**
