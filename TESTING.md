# 🧪 PodForger Testing - Quick Reference

## ⚡ Quick Start

```bash
# Install dependencies
make install

# Run tests (pick one)
make test              # All tests with coverage
make test-unit         # Fast unit tests only (~30s)
make test-coverage     # Full suite + visual dashboard

# View results
make dashboard         # Open test dashboard in browser
```

## 📊 Test Dashboard

After running tests, open the **visual dashboard**:

```bash
make test-coverage     # Generates dashboard
# Opens: file://./backend/test-dashboard.html
```

**Dashboard Features:**
- ✅ Pass/Fail/Skip metrics with charts
- 📊 Code coverage percentage
- ⏱️ Test duration statistics
- 🔴 Failed test details
- 📈 Coverage breakdown

## 🎯 Common Commands

| Command | Purpose | Time |
|---------|---------|------|
| `make test-unit` | Unit tests only | ~30s |
| `make test-integration` | Integration tests | ~2min |
| `make test-coverage` | Full suite + dashboard | ~3min |
| `make test-watch` | TDD mode (auto-rerun) | ∞ |
| `make test-failed` | Re-run failures only | <1min |
| `make dashboard` | Generate visual report | <1s |

## 🔄 TDD Workflow

```bash
# 1. Start watch mode
make test-watch

# 2. Write failing test
vim tests/unit/services/test_new_feature.py

# 3. Tests auto-run ❌ (RED)

# 4. Write minimal implementation
vim app/services/new_feature.py

# 5. Tests auto-run ✅ (GREEN)

# 6. Refactor code

# 7. Tests auto-run ✅ (still passing)
```

Or use shortcuts:
```bash
make red           # 🔴 Run failed tests
make green         # 🟢 Quick test
make refactor      # 🔵 Test after refactor
```

## 📂 Test Organization

```
backend/tests/
├── unit/              # Fast, isolated (90%+ coverage)
│   ├── api/          # Endpoint tests
│   ├── services/     # Business logic
│   └── models/       # Database models
├── integration/       # Component interaction
│   ├── api/          # Full workflows
│   └── services/     # Service integration
├── security/          # Security tests
└── performance/       # Performance tests
```

## 🎨 Test Visibility Options

### 1. Visual Dashboard (Best)
```bash
make test-coverage
# Opens beautiful HTML dashboard with charts
```

### 2. Terminal Output
```bash
make test-unit
# Colored output with pass/fail summary
```

### 3. HTML Coverage Report
```bash
make test-coverage
# Also generates: file://./backend/htmlcov/index.html
```

### 4. Watch Mode (TDD)
```bash
make test-watch
# Real-time feedback as you code
```

## 🐛 Troubleshooting

### Database Connection Error
```bash
make test-db-up        # Start test database
```

### Module Not Found
```bash
make install           # Install dependencies
```

### Tests Too Slow
```bash
make test-unit         # Run fast tests only
make test-quick        # Skip coverage
```

### Coverage Below 80%
```bash
pytest --cov=backend/app --cov-report=term-missing
# Shows which lines need tests
```

## 📋 Coverage Requirements

- **Minimum**: 80% (enforced)
- **Target**: 90%+ for unit tests
- **Unit tests**: Fast, isolated, mocked
- **Integration tests**: Real database, slower

## 🚀 CI/CD Simulation

Test locally before pushing:

```bash
make ci
# Runs complete CI pipeline:
# 1. Unit tests
# 2. Integration tests
# 3. Security tests
# 4. Coverage check
# 5. Dashboard generation
```

## 📚 Full Documentation

For comprehensive guide, see:
- [`docs/testing-guide.md`](docs/testing-guide.md) - Complete testing documentation
- [`CLAUDE.md`](CLAUDE.md) - TDD requirements & best practices

## 🎯 Test Categories

Filter tests by marker:

```bash
pytest -m unit              # Unit tests only
pytest -m integration       # Integration tests
pytest -m "not slow"        # Exclude slow tests
pytest -k "podcast"         # Keyword filter
```

---

**Need help?** Run `make help` or see `docs/testing-guide.md`
