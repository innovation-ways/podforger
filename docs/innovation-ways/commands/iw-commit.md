---
description: Analyze changes and create a conventional commit
allowed-tools: Bash(git:*), Read, Grep, Glob
---

# Pre-Commit Analysis and Message Generation

## Step 1: Gather Current State

Review the staged and unstaged changes:
- Staged changes: !`git diff --cached --stat`
- Unstaged changes: !`git diff --stat`
- Untracked files: !`git status --porcelain`

## Step 2: Analyze for Problems

Before committing, check the diff for issues that should NOT be committed:

**Search for these problems in the changed files:**
1. TODO/FIXME comments (should be GitHub issues, not code comments)
2. Console.log, print(), debugger statements
3. Commented-out code blocks
4. Hardcoded secrets, API keys, passwords
5. .env files or credentials
6. Large binary files accidentally staged

If any problems found, LIST them clearly and ask if I should proceed or if you want to fix them first.

## Step 3: Generate Commit Message

If proceeding, create a conventional commit message based on the actual changes:

**Format:**
```
<type>(<scope>): <description>

[optional body explaining WHY, not WHAT]

[optional footer with issue references]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `refactor`: Code change that neither fixes a bug nor adds a feature
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Rules:**
- Description in imperative mood ("add" not "added")
- First line under 72 characters
- Scope should be the affected component (auth, episodes, api, etc.)

## Step 4: Confirm and Execute

Present the commit message and ask for confirmation before running:
```bash
git commit -m "<message>"
```

If you provided a message with $ARGUMENTS, use that as guidance but still analyze the changes to ensure the message accurately reflects them.
