# PodForger Solo Developer Workflow

**Purpose**: Simple, maintainable development workflow for a solo developer
**Created**: 2026-01-21
**Philosophy**: Automate the boring stuff, keep processes simple, use AI effectively

---

## Overview

This document defines the day-to-day development workflow after PodForger goes live.

**Core Principles**:
1. `main` is always deployable
2. All changes go through feature branches
3. CI runs automatically, deploy is manual
4. Use Claude Code for heavy lifting, you review and approve

---

## Git Branching Strategy: GitHub Flow

### Branch Structure

```
main (production-ready, always deployable)
  │
  ├── feature/F113-rss-feed-export     # New features
  ├── fix/audio-player-ios-safari      # Bug fixes
  └── chore/update-dependencies        # Maintenance
```

### Branch Naming Convention

| Type | Pattern | Example |
|------|---------|---------|
| Feature | `feature/F###-short-description` | `feature/F113-rss-export` |
| Bug fix | `fix/short-description` | `fix/login-redirect-loop` |
| Chore | `chore/short-description` | `chore/update-deps` |
| Hotfix | `hotfix/critical-description` | `hotfix/payment-webhook-500` |

### Daily Workflow

```bash
# 1. Start new work (always from main)
git checkout main
git pull origin main
git checkout -b feature/F113-rss-export

# 2. Work on feature (commit often)
git add .
git commit -m "Add RSS feed endpoint"

# 3. Push and create PR
git push -u origin feature/F113-rss-export
# Create PR on GitHub

# 4. CI runs automatically
# Wait for green checks

# 5. Merge PR (squash recommended)
# Delete branch after merge

# 6. Deploy manually via Dokploy when ready
```

### Commit Message Format

Keep it simple:

```
<type>: <description>

Types:
- feat: New feature
- fix: Bug fix
- chore: Maintenance
- docs: Documentation
- test: Tests
- refactor: Code refactoring
```

Examples:
```
feat: Add RSS feed generation endpoint
fix: Resolve iOS Safari audio autoplay issue
chore: Update Python dependencies to latest
docs: Add API documentation for /feeds endpoint
```

---

## CI/CD Pipeline

### GitHub Actions Workflow

Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  # Backend checks
  backend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./backend

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'

      - name: Install dependencies
        run: pip install -r requirements.txt -r requirements-dev.txt

      - name: Lint with ruff
        run: ruff check .

      - name: Type check with mypy
        run: mypy app --ignore-missing-imports

      - name: Run tests
        run: pytest tests/unit -v --tb=short
        env:
          ENVIRONMENT: test

  # Frontend checks
  frontend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./frontend

    steps:
      - uses: actions/checkout@v4

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Install dependencies
        run: npm ci

      - name: Lint
        run: npm run lint

      - name: Type check
        run: npm run type-check

      - name: Run tests
        run: npm run test -- --run

  # Security scan (runs on main only)
  security:
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'

    steps:
      - uses: actions/checkout@v4

      - name: Run Trivy vulnerability scanner
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          severity: 'CRITICAL,HIGH'
          exit-code: '1'
```

### What This Gives You

| Check | Runs On | Blocks Merge? |
|-------|---------|---------------|
| Backend lint (ruff) | Every PR | Yes |
| Backend type check (mypy) | Every PR | Yes |
| Backend unit tests | Every PR | Yes |
| Frontend lint (ESLint) | Every PR | Yes |
| Frontend type check | Every PR | Yes |
| Frontend unit tests | Every PR | Yes |
| Security scan (Trivy) | Main only | No (advisory) |

### Deployment Process

**You chose manual deploys** - this is smart for solo dev:

1. PR merged to `main`
2. CI passes (green checkmark)
3. **You decide** when to deploy
4. Go to Dokploy → Click "Deploy"
5. Monitor logs for any issues

This gives you control over timing (don't deploy Friday at 5pm!).

---

## Claude Code Workflow

### Your CLAUDE.md is Your Memory

You already have a great `CLAUDE.md`. Key practice:

> **Every time Claude makes a mistake, add a rule to CLAUDE.md**

This compounds over time - Claude gets better at YOUR codebase.

### Recommended Claude Code Patterns

#### Pattern 1: Plan Before Code

```
You: I need to add RSS feed generation for podcasts

Claude: [Uses Plan mode to research and design]

You: [Review plan, ask questions, refine]

You: Looks good, implement it

Claude: [Implements with confidence]
```

**Why**: Jumping straight to code often leads to rewrites.

#### Pattern 2: Test-Driven Development

```
You: Add RSS feed endpoint. Write tests first, then implement.

Claude: [Writes tests]
Claude: [Runs tests - they fail]
Claude: [Implements feature]
Claude: [Runs tests - they pass]
```

**Why**: Claude excels at the write-test-fix loop.

#### Pattern 3: Use Subagents for Research

```
You: Research how podcast RSS feeds should be structured
     according to Apple Podcasts and Spotify requirements.
     Don't write code yet, just research.

Claude: [Spawns research subagent]
Claude: [Returns comprehensive findings]

You: Now implement based on that research
```

**Why**: Separates research from implementation, better results.

#### Pattern 4: Review Before Commit

Always review Claude's changes before committing:

```bash
# After Claude makes changes
git diff                    # Review all changes
git add -p                  # Stage selectively if needed
git commit -m "..."         # Commit with clear message
```

### Claude Code Session Management

When working on a feature:

1. Start session with clear context:
   ```
   I'm working on feature F113: RSS Feed Generation
   Read the relevant files and let's plan the implementation
   ```

2. Keep sessions focused on one feature

3. For complex features, use the `/resume` command to continue previous sessions

---

## PR Review Process (Solo Dev Edition)

Even as a solo dev, PRs provide value:
- CI runs automatically
- Creates documentation trail
- Pause point to review before merging

### Quick PR Checklist

Before merging your own PR:

- [ ] CI is green (all checks pass)
- [ ] I've read through the diff
- [ ] No debug code or console.logs left in
- [ ] Tests cover the new functionality
- [ ] Documentation updated if needed (API docs, CLAUDE.md)

### Optional: Claude PR Review

Install GitHub App for automatic PR reviews:

```
/install-github-app
```

Claude will review your PRs and catch:
- Logic errors
- Security issues
- Missing edge cases

> "Claude often finds bugs that humans miss—finding actual logic errors and security issues rather than nitpicking variable names." - [Anthropic](https://www.anthropic.com/engineering/claude-code-best-practices)

---

## Hotfix Process

For critical production bugs:

```bash
# 1. Create hotfix branch from main
git checkout main
git pull origin main
git checkout -b hotfix/payment-webhook-500

# 2. Fix the issue (minimal change)
# ... make fix ...

# 3. Test locally
cd backend && make allure-unit

# 4. Push and create PR
git push -u origin hotfix/payment-webhook-500

# 5. Fast-track: merge immediately if CI passes

# 6. Deploy immediately via Dokploy
```

**Hotfix rules**:
- Minimal change only (fix the bug, nothing else)
- Skip extensive review - speed matters
- Deploy immediately after merge
- Create follow-up ticket for proper fix if needed

---

## Weekly Maintenance Routine

### Monday (15 min)

- [ ] Check Uptime Kuma for any weekend issues
- [ ] Review Dokploy logs for errors
- [ ] Check R2 storage usage

### Friday (15 min)

- [ ] Merge any approved PRs (avoid deploying Friday afternoon!)
- [ ] Update dependencies if needed (create chore PR)
- [ ] Backup verification: check latest backup exists

### Monthly (30 min)

- [ ] Run `apt update && apt upgrade` on VPS
- [ ] Review and update CLAUDE.md with new learnings
- [ ] Test database restore procedure
- [ ] Review Stripe dashboard for failed payments
- [ ] Check for security advisories on dependencies

---

## Tools Summary

| Purpose | Tool | Complexity |
|---------|------|------------|
| Code editing | Claude Code | Already using |
| Version control | Git + GitHub | Already using |
| CI/CD | GitHub Actions | Simple YAML |
| Deployment | Dokploy | Web UI clicks |
| Database management | DBeaver via SSH | Already using |
| Monitoring | Uptime Kuma | Web UI |
| Security scanning | Trivy (in CI) | Automatic |

**Total new tools to learn**: GitHub Actions YAML (one file), Uptime Kuma (intuitive UI)

---

## Common Scenarios

### "I need to add a new feature"

1. Create branch: `git checkout -b feature/F114-new-thing`
2. Ask Claude to plan it first (Plan mode)
3. Review and refine plan
4. Let Claude implement with tests
5. Review changes, commit, push
6. Create PR, wait for CI
7. Merge when green
8. Deploy via Dokploy when ready

### "There's a bug in production"

1. Check Dokploy logs to understand the issue
2. Create hotfix branch
3. Fix minimally
4. Push, PR, merge quickly
5. Deploy immediately
6. Create proper ticket if deeper fix needed

### "I want to update dependencies"

1. Create branch: `git checkout -b chore/update-deps`
2. Update backend: `pip-compile --upgrade`
3. Update frontend: `npm update`
4. Run full test suite locally
5. Push, PR, merge if CI passes
6. Deploy and monitor for issues

### "I'm not sure how to implement something"

1. Start Claude Code session
2. Ask Claude to research first (don't code yet)
3. Review findings
4. Ask Claude to create a plan
5. Refine plan together
6. Then implement

---

## Anti-Patterns to Avoid

| Don't | Do Instead |
|-------|------------|
| Commit directly to main | Always use feature branches |
| Deploy on Friday afternoon | Deploy Monday-Thursday |
| Skip CI for "small" changes | Let CI run on everything |
| Deploy without reviewing diff | Always review changes |
| Let Claude code without a plan | Plan first, code second |
| Ignore failing tests | Fix tests before merging |
| Forget to update CLAUDE.md | Add learnings as you go |

---

## Quick Reference Card

```
┌─────────────────────────────────────────────────────────────┐
│                DAILY DEV WORKFLOW                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. git checkout -b feature/F###-description                │
│  2. Claude: Plan first → Implement → Test                   │
│  3. Review changes → Commit → Push                          │
│  4. Create PR → CI runs                                     │
│  5. Merge when green                                        │
│  6. Deploy via Dokploy when ready                           │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  HOTFIX: branch from main → fix → PR → merge → deploy NOW  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Sources

- [GitHub Actions Best Practices](https://resources.github.com/learn/pathways/automation/essentials/building-a-workflow-with-github-actions/)
- [GitHub Flow for Solo Developers](https://ipixel.com.sg/web-development/best-git-strategy-for-solo-developers-simple-branching-conflict-resolution-guide/)
- [Claude Code Best Practices - Anthropic](https://www.anthropic.com/engineering/claude-code-best-practices)
- [Claude Code Creator Workflow](https://venturebeat.com/technology/the-creator-of-claude-code-just-revealed-his-workflow-and-developers-are)
- [AI Coding Workflow 2026 - Addy Osmani](https://addyosmani.com/blog/ai-coding-workflow/)

---

**Document Version**: 1.0
**Created**: 2026-01-21
