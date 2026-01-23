# Quick Reference

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Human Developers

---

## Commands Cheat Sheet

### Docker & Services

```bash
# Start all services
docker compose up -d

# Stop all services
docker compose down

# Stop and remove volumes (fresh start)
docker compose down -v

# View logs
docker compose logs -f              # All services
docker compose logs -f postgres     # Specific service

# Check service status
docker compose ps

# Execute command in container
docker compose exec postgres psql -U podforger -d podforger
```

### Backend Development

```bash
# Activate virtual environment
source .venv/bin/activate           # Linux/Mac
.venv\Scripts\activate              # Windows

# Start development server
cd backend
uvicorn app.main:app --reload --port 8000

# Run with different settings
ENVIRONMENT=testing uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend

# Start development server
npm run dev

# Build for production
npm run build

# Start production server
npm start

# Type checking
npm run type-check

# Linting
npm run lint
npm run lint:fix
```

### Database & Migrations

```bash
cd backend

# Check current migration
alembic current

# View migration history
alembic history

# Apply all pending migrations
alembic upgrade head

# Apply specific migration
alembic upgrade <revision_id>

# Rollback one migration
alembic downgrade -1

# Rollback to specific migration
alembic downgrade <revision_id>

# Rollback all migrations
alembic downgrade base

# Create new migration (auto-generate)
alembic revision --autogenerate -m "description"

# Create new migration (manual)
alembic revision -m "description"

# Show SQL without executing
alembic upgrade head --sql
```

### Testing

```bash
# Backend tests (with Allure)
make allure-unit                    # Unit tests only
make allure-integration             # Integration tests only
make allure-all                     # All backend tests

# With filter
make allure-unit FILTER="auth"      # Tests matching "auth"
make allure-integration FILTER="api"

# Single file
make test-file FILE=tests/unit/services/test_user_service.py

# View Allure report
make allure-serve                   # Opens at localhost:9999

# Generate static report
make allure-report

# Frontend tests
cd frontend
npm run test                        # Run all tests
npm run test -- --watch             # Watch mode
npm run test -- --coverage          # With coverage

# E2E tests
make e2e                            # Headless
make e2e-headed                     # With browser
make e2e-debug                      # Debug mode
make e2e-ui                         # Playwright UI

# E2E selective
make e2e-file FILE=tests/e2e/specs/auth.spec.ts
make e2e-grep PATTERN="login"
```

### Quality & Linting

```bash
# Backend
make lint                           # Check linting
make format                         # Auto-format
make type-check                     # Run mypy
make quality                        # All quality checks

# Security scan
make security                       # Quick scan
make security-all                   # Full scan

# Frontend
cd frontend
npm run lint                        # ESLint
npm run lint:fix                    # ESLint with auto-fix
npm run type-check                  # TypeScript check
```

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/my-feature

# Create fix branch
git checkout -b fix/bug-description

# Check status
git status

# Stage changes
git add <file>                      # Specific file
git add -p                          # Interactive staging

# Commit (conventional commits)
git commit -m "feat(scope): description"
git commit -m "fix(scope): description"

# Push and set upstream
git push -u origin feature/my-feature

# Update from main
git fetch origin
git rebase origin/main

# Interactive rebase (squash commits)
git rebase -i HEAD~3               # Last 3 commits

# Amend last commit
git commit --amend

# Stash changes
git stash
git stash pop
git stash list
```

---

## File Locations

### Backend

| What | Where |
|------|-------|
| API Routes | `backend/app/api/v1/` |
| Models | `backend/app/models/` |
| Schemas | `backend/app/schemas/` |
| Services | `backend/app/services/` |
| Configuration | `backend/app/core/config.py` |
| Dependencies | `backend/app/core/deps.py` |
| Main App | `backend/app/main.py` |
| Migrations | `backend/alembic/versions/` |
| Unit Tests | `backend/tests/unit/` |
| Integration Tests | `backend/tests/integration/` |

### Frontend

| What | Where |
|------|-------|
| Pages | `frontend/app/` |
| Components | `frontend/components/` |
| API Client | `frontend/lib/api/` |
| Hooks | `frontend/lib/hooks/` |
| Types | `frontend/src/types/` |
| UI Components | `frontend/components/ui/` |
| E2E Tests | `frontend/tests/e2e/` |
| Unit Tests | `frontend/tests/unit/` |

### Documentation

| What | Where |
|------|-------|
| Database Schema | `docs/db_datamodel.md` |
| Architecture | `docs/architecture.md` |
| API Design | `docs/api-design.md` |
| Development Process | `docs/innovation-ways/process/` |

---

## URL Reference

### Local Development

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| API Docs (ReDoc) | http://localhost:8000/redoc |
| Allure Report | http://localhost:9999 |
| Database (pgAdmin) | http://localhost:5050 |

### Health Checks

```bash
# Backend health
curl http://localhost:8000/health

# Frontend health (Next.js)
curl http://localhost:3000/api/health
```

---

## Conventional Commits

### Format

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Types

| Type | When to Use |
|------|-------------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation only |
| `style` | Formatting (no code change) |
| `refactor` | Code refactoring |
| `test` | Adding/updating tests |
| `chore` | Maintenance tasks |
| `perf` | Performance improvement |
| `ci` | CI/CD changes |

### Examples

```bash
git commit -m "feat(auth): add password reset functionality"
git commit -m "fix(episodes): correct date validation for future dates"
git commit -m "docs(api): update endpoint documentation"
git commit -m "refactor(services): extract common database operations"
git commit -m "test(podcasts): add integration tests for CRUD"
git commit -m "chore(deps): update FastAPI to 0.110.0"
```

---

## Common Patterns

### Adding an API Endpoint

1. **Schema** (`backend/app/schemas/`)
   ```python
   class ItemCreate(BaseModel):
       name: str

   class ItemResponse(BaseModel):
       id: int
       name: str
   ```

2. **Model** (if new table in `backend/app/models/`)
   ```python
   class Item(Base, TimestampMixin):
       __tablename__ = "items"
       id = Column(Integer, primary_key=True)
       name = Column(String(255), nullable=False)
   ```

3. **Service** (`backend/app/services/`)
   ```python
   class ItemService:
       def __init__(self, db: AsyncSession):
           self.db = db

       async def create(self, data: ItemCreate) -> Item:
           item = Item(**data.model_dump())
           self.db.add(item)
           await self.db.commit()
           return item
   ```

4. **Route** (`backend/app/api/v1/`)
   ```python
   @router.post("", response_model=ItemResponse)
   async def create_item(
       data: ItemCreate,
       service: ItemService = Depends(get_item_service)
   ):
       return await service.create(data)
   ```

5. **Tests**
   - Unit test for service
   - Integration test for API

### Adding a Frontend Page

1. **Create page** (`frontend/app/(dashboard)/items/page.tsx`)
2. **Create API client** (`frontend/lib/api/items.ts`)
3. **Create hook** (`frontend/lib/hooks/useItems.ts`)
4. **Create components** (`frontend/components/items/`)
5. **Add tests**

---

## Environment Variables

### Backend (.env)

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/dbname

# Security
SECRET_KEY=your-secret-key
NEXTAUTH_SECRET=your-nextauth-secret

# External Services
OPENAI_API_KEY=sk-...

# Environment
ENVIRONMENT=development
DEBUG=true
```

### Frontend (.env.local)

```bash
# API
NEXT_PUBLIC_API_URL=http://localhost:8000

# Auth
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-nextauth-secret

# Analytics (optional)
NEXT_PUBLIC_ANALYTICS_ID=...
```

---

## Debugging Tips

### Backend

```python
# Add logging
import logging
logger = logging.getLogger(__name__)
logger.debug("Variable value: %s", variable)

# Use debugger
import pdb; pdb.set_trace()

# Or with ipdb (better)
import ipdb; ipdb.set_trace()
```

### Frontend

```typescript
// Console logging
console.log('Value:', value);

// React DevTools
// Install browser extension

// Debug hooks
useEffect(() => {
  console.log('State changed:', state);
}, [state]);
```

### Database

```bash
# Connect to database
docker compose exec postgres psql -U podforger -d podforger

# Common queries
\dt                     # List tables
\d+ table_name          # Describe table
SELECT * FROM users LIMIT 5;

# Check slow queries
SELECT query, mean_time, calls
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

---

## Keyboard Shortcuts (VS Code)

| Action | Shortcut |
|--------|----------|
| Go to file | `Cmd+P` / `Ctrl+P` |
| Go to symbol | `Cmd+Shift+O` / `Ctrl+Shift+O` |
| Go to definition | `F12` |
| Find references | `Shift+F12` |
| Rename symbol | `F2` |
| Quick fix | `Cmd+.` / `Ctrl+.` |
| Format document | `Shift+Alt+F` |
| Toggle terminal | `` Ctrl+` `` |
| Split editor | `Cmd+\` / `Ctrl+\` |

---

## Quick Links

- **API Docs**: http://localhost:8000/docs
- **Database Schema**: `docs/db_datamodel.md`
- **Workflow Guide**: `docs/innovation-ways/process/10-DEVELOPMENT_WORKFLOW.md`
- **Testing Guide**: `docs/innovation-ways/process/15-TESTING_TOOLING_GUIDE.md`

---

**Document End**
