#!/usr/bin/env python3
"""
Generate individual agent prompt files - one per test file with failures.
Each prompt is numbered and ready to copy/paste.
"""

import json
from pathlib import Path
from collections import defaultdict


def extract_error_message(test):
    """Extract full error message from test result."""
    call = test.get('call', {})
    longrepr = call.get('longrepr', '')

    if isinstance(longrepr, str):
        return longrepr
    elif isinstance(longrepr, list):
        return '\n'.join(str(item) for item in longrepr)

    return str(longrepr)


def create_prompt(file_path, failures, prompt_number):
    """Create a complete prompt for fixing a test file."""

    test_file_name = Path(file_path).name
    branch_name = f"fix/integration-{Path(file_path).stem}"

    prompt = f"""# Agent Prompt #{prompt_number:02d}

You are fixing integration tests in the PodForger project.

## Task
Fix ALL {len(failures)} failing tests in: `{file_path}`

## Context
- Project: PodForger (AI podcast generation platform)
- Stack: Python 3.11+, FastAPI, SQLAlchemy 2.0 async, PostgreSQL
- Conventions: async/await, type hints, snake_case

## Instructions

1. **Create branch**: `{branch_name}`
2. **Fix all {len(failures)} tests** in the file
3. **Follow TDD**: Fix code to match tests (tests define expected behavior)
4. **Use async/await** for all DB/API calls
5. **Add type hints** to all functions

## Files You Can Modify
- ✅ `{file_path}` (your test file)
- ✅ Application code in `backend/app/` as needed
- ❌ DO NOT modify `conftest.py` or other test files

## Failing Tests ({len(failures)} total)

"""

    for idx, failure in enumerate(failures, 1):
        prompt += f"""### Test {idx}/{len(failures)}: {failure['test_name']}

```
{failure['error']}
```

---

"""

    prompt += f"""## What to Deliver

1. **Root Cause**: Brief explanation of why tests failed
2. **Files Modified**: List each file you changed
3. **Verification**: Provide this command:
   ```bash
   cd /mnt/c/dev/podforger/backend
   pytest {file_path} -v
   ```

4. **Status**: Confirm all {len(failures)} tests should now pass

## Working Directory
`/mnt/c/dev/podforger/backend`

## Branch Name
`{branch_name}`

---

**Fix all {len(failures)} tests. Use async/await. Add type hints. Tests define the expected behavior.**
"""

    return prompt


def main():
    # Load test results
    json_path = Path('tests/output/reports/test-results-integration-20251121_112728.json')
    with open(json_path) as f:
        data = json.load(f)

    # Group failures by file
    failures_by_file = defaultdict(list)
    for test in data['tests']:
        if test.get('outcome') == 'failed':
            nodeid = test.get('nodeid', '')
            file_path = nodeid.split('::')[0] if '::' in nodeid else nodeid
            test_name = nodeid.split('::')[-1] if '::' in nodeid else nodeid

            failures_by_file[file_path].append({
                'test_name': test_name,
                'error': extract_error_message(test)
            })

    # Sort by failure count (descending)
    sorted_files = sorted(failures_by_file.items(), key=lambda x: len(x[1]), reverse=True)

    # Create output directory
    output_dir = Path('claudedocs/agent_prompts')
    output_dir.mkdir(exist_ok=True)

    # Generate prompts
    print(f"Generating {len(sorted_files)} agent prompts...")

    for idx, (file_path, failures) in enumerate(sorted_files, 1):
        prompt = create_prompt(file_path, failures, idx)

        output_file = output_dir / f"{idx:02d}_agent_prompt.md"
        with open(output_file, 'w') as f:
            f.write(prompt)

        print(f"  {idx:02d}. {Path(file_path).name:40} ({len(failures):2} failures) → {output_file.name}")

    # Create index file
    index_file = output_dir / "00_INDEX.md"
    with open(index_file, 'w') as f:
        f.write("# Agent Prompts Index\n\n")
        f.write(f"Total: {len(sorted_files)} prompts for {sum(len(f) for _, f in sorted_files)} test failures\n\n")
        f.write("## How to Use\n\n")
        f.write("1. Open prompt file (01_agent_prompt.md, 02_agent_prompt.md, etc.)\n")
        f.write("2. Copy ENTIRE file contents\n")
        f.write("3. Paste into your AI agent launcher\n")
        f.write("4. Wait for agent to complete\n")
        f.write("5. Verify with pytest command from prompt\n")
        f.write("6. Merge if tests pass\n")
        f.write("7. Move to next prompt file\n\n")
        f.write("## Prompts\n\n")

        for idx, (file_path, failures) in enumerate(sorted_files, 1):
            f.write(f"{idx:02d}. `{idx:02d}_agent_prompt.md` - {Path(file_path).name} ({len(failures)} failures)\n")

    print(f"\n✅ Created {len(sorted_files)} prompts in: {output_dir}/")
    print(f"📋 Index file: {index_file}")
    print(f"\n🚀 Start with: {output_dir}/01_agent_prompt.md")


if __name__ == '__main__':
    main()
