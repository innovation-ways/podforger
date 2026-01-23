# Troubleshooting Guide

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Human Developers

---

## Quick Diagnostics

Before diving into specific issues, run these commands to diagnose the state of your environment:

```bash
# Check all services
docker compose ps

# Check Docker is running
docker info

# Check Python environment
python --version
pip list | grep -E "(fastapi|sqlalchemy|pydantic)"

# Check Node environment
node --version
npm --version

# Check database connection
docker compose exec postgres pg_isready

# Check backend can start
cd backend && python -c "from app.main import app; print('OK')"

# Check frontend can build
cd frontend && npm run type-check
```

---

## Development Environment Issues

### Docker Won't Start

**Symptoms**: `docker compose up` fails, containers don't start

**Solutions**:

1. **Check Docker daemon is running**:
   ```bash
   # Linux
   sudo systemctl status docker
   sudo systemctl start docker

   # Mac/Windows: Open Docker Desktop
   ```

2. **Check for port conflicts**:
   ```bash
   # Find what's using ports
   lsof -i :5432    # PostgreSQL
   lsof -i :6379    # Redis
   lsof -i :3000    # Frontend
   lsof -i :8000    # Backend

   # Kill process using port
   kill -9 $(lsof -t -i:5432)
   ```

3. **Reset Docker state**:
   ```bash
   docker compose down -v
   docker system prune -f
   docker compose up -d
   ```

4. **Check Docker resources** (Docker Desktop):
   - Settings → Resources → Memory: At least 4GB
   - Settings → Resources → CPU: At least 2 cores

---

### Database Connection Issues

**Symptom**: "Connection refused" or "Could not connect to server"

**Solutions**:

1. **Verify PostgreSQL is running**:
   ```bash
   docker compose ps
   # Should show postgres as "Up"

   docker compose logs postgres
   # Look for "database system is ready to accept connections"
   ```

2. **Check DATABASE_URL**:
   ```bash
   # Verify format
   cat backend/.env | grep DATABASE_URL
   # Should be: postgresql+asyncpg://user:pass@localhost:5432/dbname
   ```

3. **Test direct connection**:
   ```bash
   docker compose exec postgres psql -U podforger -d podforger -c "SELECT 1"
   ```

4. **Recreate database**:
   ```bash
   docker compose down -v
   docker compose up -d postgres
   sleep 5
   cd backend && alembic upgrade head
   ```

---

### Virtual Environment Issues

**Symptom**: "Module not found", wrong Python version

**Solutions**:

1. **Verify correct Python**:
   ```bash
   which python
   # Should show: .venv/bin/python

   python --version
   # Should be 3.12+
   ```

2. **Recreate virtual environment**:
   ```bash
   rm -rf .venv
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   pip install -r backend/requirements-test.txt
   ```

3. **Fix pip issues**:
   ```bash
   pip install --upgrade pip
   pip cache purge
   pip install -r backend/requirements.txt
   ```

---

### Frontend Build Issues

**Symptom**: Build fails, type errors, module not found

**Solutions**:

1. **Clear caches and reinstall**:
   ```bash
   cd frontend
   rm -rf .next node_modules .turbo
   npm cache clean --force
   npm install
   npm run build
   ```

2. **Fix TypeScript errors**:
   ```bash
   npm run type-check 2>&1 | head -50
   # Shows first 50 errors with context
   ```

3. **Regenerate types**:
   ```bash
   # If using generated types from OpenAPI
   npm run generate-types
   ```

4. **Check Node version**:
   ```bash
   node --version
   # Should be 20+

   # If wrong version, use nvm
   nvm install 20
   nvm use 20
   ```

---

## Test Failures

### Unit Tests Fail

**Symptom**: `make allure-unit` fails

**Diagnostic**:
```bash
# Run with verbose output
cd backend
pytest tests/unit/ -v --tb=long 2>&1 | tee test-output.txt

# Run single failing test
pytest tests/unit/services/test_user_service.py::test_create_user -v
```

**Common Causes**:

1. **Import errors**: Check if all dependencies are installed
   ```bash
   pip list | grep <missing-module>
   pip install <missing-module>
   ```

2. **Fixture issues**: Check `conftest.py` for errors
   ```bash
   pytest tests/unit/ --collect-only
   ```

3. **Mock not working**: Verify mock path matches import path
   ```python
   # If importing: from app.services.user import UserService
   # Mock with: @patch('app.services.user.UserService')
   ```

---

### Integration Tests Fail

**Symptom**: `make allure-integration` fails

**Diagnostic**:
```bash
# Check database is ready
docker compose exec postgres pg_isready

# Check migrations are applied
cd backend && alembic current

# Run with verbose output
pytest tests/integration/ -v --tb=long -x
```

**Common Causes**:

1. **Database not ready**: Wait for PostgreSQL to start
   ```bash
   sleep 10 && make allure-integration
   ```

2. **Stale migrations**: Reapply from scratch
   ```bash
   docker compose down -v
   docker compose up -d
   sleep 5
   cd backend && alembic upgrade head
   ```

3. **Test isolation issue**: Check for test order dependencies
   ```bash
   pytest tests/integration/ --random-order -v
   ```

4. **Testcontainers issues**:
   ```bash
   # Check Docker socket access
   docker run hello-world

   # Pull image manually
   docker pull postgres:15-alpine
   ```

---

### E2E Tests Fail

**Symptom**: `make e2e` fails

**Diagnostic**:
```bash
# Run with debug
make e2e-debug

# Run with trace
cd frontend && npx playwright test --trace on

# View trace
cd frontend && npx playwright show-trace test-results/*/trace.zip
```

**Common Causes**:

1. **Services not running**:
   ```bash
   docker compose -f docker-compose.e2e.yml up -d
   sleep 10
   curl http://localhost:3000/health
   curl http://localhost:8000/health
   ```

2. **Browser not installed**:
   ```bash
   cd frontend && npx playwright install chromium
   ```

3. **Flaky selectors**: Use more stable selectors
   ```typescript
   // Instead of
   page.locator('.btn-primary')

   // Use
   page.getByRole('button', { name: 'Submit' })
   page.getByTestId('submit-button')
   ```

4. **Timing issues**: Add proper waits
   ```typescript
   // Wait for element
   await page.waitForSelector('[data-testid="loaded"]');

   // Wait for network
   await page.waitForLoadState('networkidle');
   ```

---

## Migration Issues

### Migration Fails to Apply

**Symptom**: `alembic upgrade head` fails

**Diagnostic**:
```bash
# Check current state
alembic current

# Check history
alembic history

# Show what would run
alembic upgrade head --sql
```

**Common Causes**:

1. **Syntax error in migration**:
   ```bash
   # Check the migration file for Python syntax errors
   python -m py_compile alembic/versions/<migration>.py
   ```

2. **Table already exists**:
   ```sql
   -- Check in database
   \dt  -- List tables
   DROP TABLE IF EXISTS <table_name> CASCADE;  -- If safe to drop
   ```

3. **Foreign key constraint**:
   ```bash
   # Check order of operations in migration
   # Create referenced table before referencing table
   ```

4. **Stamp and retry** (use with caution):
   ```bash
   # Mark as complete without running
   alembic stamp <revision>
   ```

---

### Multiple Migration Heads

**Symptom**: "Multiple heads" error

**Solution**:
```bash
# Check for multiple heads
alembic heads

# If multiple heads exist, merge them
alembic merge -m "merge heads" <head1> <head2>

# Then apply
alembic upgrade head
```

---

## Performance Issues

### Slow API Responses

**Diagnostic**:
```bash
# Check for N+1 queries
cd backend
SQLALCHEMY_ECHO=true python -c "
from app.main import app
# Make request and observe SQL logs
"

# Profile request
curl -w "@curl-format.txt" http://localhost:8000/api/v1/slow-endpoint
```

**Solutions**:

1. **Add eager loading**:
   ```python
   # Instead of
   query = select(User)

   # Use
   query = select(User).options(selectinload(User.podcasts))
   ```

2. **Add database indexes**:
   ```python
   # In migration
   op.create_index('ix_podcasts_user_id', 'podcasts', ['user_id'])
   ```

3. **Use pagination**:
   ```python
   query = select(User).offset(skip).limit(limit)
   ```

---

### Slow Tests

**Diagnostic**:
```bash
# Show slowest tests
pytest tests/ --durations=20
```

**Solutions**:

1. **Use fixtures efficiently**:
   ```python
   @pytest.fixture(scope="session")  # Reuse across all tests
   def db_engine():
       ...

   @pytest.fixture(scope="function")  # Reset per test
   def db_session(db_engine):
       ...
   ```

2. **Mock external services**:
   ```python
   @pytest.fixture
   def mock_external_api(mocker):
       return mocker.patch('app.services.external.call_api')
   ```

3. **Parallelize**:
   ```bash
   pytest tests/ -n auto  # Requires pytest-xdist
   ```

---

## Git Issues

### Merge Conflicts

**Prevention**:
```bash
# Keep branch up to date
git fetch origin
git rebase origin/main
```

**Resolution**:
```bash
# After conflict
git status  # See conflicted files

# Edit files to resolve conflicts (look for <<<<<<< markers)

# Mark resolved
git add <file>
git rebase --continue

# Or abort
git rebase --abort
```

---

### Committed Secrets

**If caught before push**:
```bash
# Amend the commit
git reset HEAD~1
# Remove secret from file
git add .
git commit -m "original message"
```

**If already pushed**:
1. Rotate the secret immediately
2. Contact security team
3. Use git-filter-branch or BFG to remove from history

---

## When to Escalate

Escalate to team lead or senior developer when:

- [ ] Spent more than 2 hours on the same issue
- [ ] Issue affects shared infrastructure
- [ ] Security concern identified
- [ ] Data integrity at risk
- [ ] Production systems affected
- [ ] Multiple team members hitting same issue

**How to escalate**:
1. Document what you've tried
2. Include error messages and logs
3. Describe expected vs actual behavior
4. Post in #dev-help or DM senior developer

---

## Quick Fixes Reference

| Issue | Quick Fix |
|-------|-----------|
| Docker won't start | `docker compose down -v && docker compose up -d` |
| Tests fail randomly | `docker compose down -v && docker compose up -d && sleep 10` |
| Import error | `pip install -r requirements.txt` |
| Type error | `npm run type-check` to see details |
| Port in use | `kill -9 $(lsof -t -i:<port>)` |
| Database locked | `docker compose restart postgres` |
| Stale cache | `rm -rf .next node_modules && npm install` |
| Migration stuck | Check `alembic current` and `alembic history` |

---

**Document End**
