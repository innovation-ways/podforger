# Testing Quick Start

## 🚀 First Time Setup

```bash
# Install all dependencies
make install

# Check database is ready
make test-db-status
```

If database is not ready:
```bash
make test-db-rebuild
```

## ▶️ Running Tests

```bash
# Run integration tests
make test-integration

# View results
make test-report
```

## 📋 All Commands

```bash
make help                 # Show all available commands
```

## 🔧 Common Issues

### Database connection failed?
```bash
docker-compose up -d postgres     # Start PostgreSQL
make test-db-status               # Verify it's running
```

### Migrations out of date?
```bash
make test-db-migrate
```

### Everything broken?
```bash
make test-db-rebuild    # Nuclear option: rebuild from scratch
```

## 📚 Full Documentation

See `tests/README.md` for complete documentation.

---

**Quick workflow:**
1. `make install` (first time only)
2. `make test-db-status` (check health)
3. `make test-integration` (run tests)
4. `make test-report` (view results)

**That's it!** Everything else is automatic.
