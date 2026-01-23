---
description: Load GitHub issue context and prepare for implementation
allowed-tools: Bash(gh:*), Read, Grep, Glob
argument-hint: <issue-number>
---

# GitHub Issue Context Loader

Load and analyze GitHub issue: **#$ARGUMENTS**

## Step 1: Fetch Issue Details

```bash
gh issue view $ARGUMENTS
```

## Step 2: Understand the Issue

From the issue, extract:
- **Type**: Bug fix, Feature, Enhancement, Refactor
- **Description**: What needs to be done
- **Acceptance Criteria**: How we know it's done
- **Labels**: Priority, component, complexity

## Step 3: Analyze Codebase Impact

Based on the issue, identify:
- **Files likely to change**: Search for relevant code
- **Related tests**: Find existing test coverage
- **Dependencies**: Other components affected

## Step 4: Determine Workflow

Calculate risk score to recommend workflow:

| Factor | Assessment |
|--------|------------|
| Database Changes | None / Column / Tables |
| API Changes | None / Modify / New |
| Components Affected | Count |
| Security Sensitivity | None / Auth / Payment |

**Recommendation**: Workflow A or B

## Step 5: Create Working Context

Summarize for our session:

```markdown
## Issue #$ARGUMENTS: [Title]

### Summary
[One paragraph understanding of the issue]

### Implementation Approach
1. [Step 1]
2. [Step 2]
3. [Step 3]

### Files to Modify
- `path/to/file.py` - [What change]
- `path/to/file.tsx` - [What change]

### Tests to Add/Update
- `tests/path/test_file.py` - [What to test]

### Workflow
**Recommended**: [A/B] because [reason]

### Ready to Start
[Confirm understanding and ask if you want to proceed]
```

## Step 6: Offer Next Steps

Ask if you want me to:
1. Create the feature branch (`git checkout -b feature/<description>-$ARGUMENTS`)
2. Start with the design document (`/iw:design-doc`)
3. Jump into implementation (for Workflow B tasks)
