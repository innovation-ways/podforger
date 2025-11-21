#!/usr/bin/env python3
"""
Generate individual agent prompt files with FULL error messages from HTML dashboard.
Each prompt is numbered and ready to copy/paste.
"""

from pathlib import Path
from html.parser import HTMLParser
from collections import defaultdict


class TestErrorParser(HTMLParser):
    """Parse test failures from HTML dashboard."""

    def __init__(self):
        super().__init__()
        self.failures = []
        self.current_test = None
        self.current_error = ''
        self.in_test_name = False
        self.in_error_full = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)

        if tag == 'div' and attrs_dict.get('class') == 'test-name':
            self.in_test_name = True
        elif tag == 'div' and 'error-full' in attrs_dict.get('class', ''):
            self.in_error_full = True
            self.current_error = ''

    def handle_data(self, data):
        if self.in_test_name:
            self.current_test = data.strip()
        elif self.in_error_full:
            self.current_error += data

    def handle_endtag(self, tag):
        if tag == 'div' and self.in_test_name:
            self.in_test_name = False
        elif tag == 'div' and self.in_error_full:
            self.in_error_full = False
            if self.current_test and self.current_error:
                self.failures.append({
                    'test_path': self.current_test,
                    'error': self.current_error.strip()
                })


def create_prompt(file_path, failures, prompt_number):
    """Create a complete, ready-to-use prompt."""

    test_file_name = Path(file_path).name
    branch_name = f"fix/integration-{Path(file_path).stem}"

    prompt = f"""# Agent Prompt #{prompt_number:02d}

Fix ALL {len(failures)} failing tests in: `{file_path}`

## Context
- **Project**: PodForger (AI podcast generation platform)
- **Stack**: Python 3.11+, FastAPI, SQLAlchemy 2.0 async, PostgreSQL
- **Conventions**: async/await, type hints, snake_case

## Your Task

1. Create branch: `{branch_name}`
2. Read the test file: `backend/{file_path}`
3. Understand what each test expects
4. Fix ALL {len(failures)} tests
5. Follow TDD: Fix code to match tests (tests define expected behavior)

## Files You Can Modify
✅ `backend/{file_path}` (your test file)
✅ Application code in `backend/app/` as needed
❌ DO NOT modify `conftest.py` or other test files

## Failing Tests

"""

    for idx, failure in enumerate(failures, 1):
        # Truncate very long errors
        error = failure['error']
        if len(error) > 3000:
            error = error[:3000] + "\n\n... (truncated)"

        prompt += f"""### Test {idx}/{len(failures)}: `{failure['test_name']}`

```
{error}
```

---

"""

    prompt += f"""## What You Need to Deliver

1. **Root Cause**: Brief explanation of why these {len(failures)} tests failed
2. **Files Modified**: List each file changed with reason
3. **Code Changes**: Show key changes (before/after)
4. **Verification Command**:
   ```bash
   cd /mnt/c/dev/podforger/backend
   pytest {file_path} -v
   ```
5. **Status**: Confirm all {len(failures)} tests now pass

## Important Rules

- **Tests are correct**: Fix application code to match test expectations
- **Use async/await**: All DB/API operations must be async
- **Add type hints**: All functions need proper type annotations
- **Complete all fixes**: Don't leave partial work

## Working Directory
`/mnt/c/dev/podforger/backend`

## Branch
`{branch_name}`

---

**Ready? Fix all {len(failures)} tests. Make them pass. ✅**
"""

    return prompt


def main():
    # Parse HTML dashboard
    html_path = Path('tests/output/dashboards/test-dashboard-integration-20251121_112728.html')

    print(f"Parsing {html_path}...")
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()

    parser = TestErrorParser()
    parser.feed(html_content)

    print(f"✅ Parsed {len(parser.failures)} failures from HTML")

    # Group by file
    failures_by_file = defaultdict(list)
    for failure in parser.failures:
        test_path = failure['test_path']
        if '::' in test_path:
            file_path = test_path.split('::')[0]
            test_name = test_path.split('::')[-1]
            failures_by_file[file_path].append({
                'test_name': test_name,
                'error': failure['error']
            })

    # Sort by failure count
    sorted_files = sorted(failures_by_file.items(), key=lambda x: len(x[1]), reverse=True)

    # Create output directory
    output_dir = Path('claudedocs/agent_prompts')
    output_dir.mkdir(exist_ok=True)

    # Clear old prompts
    for old_file in output_dir.glob('*_agent_prompt.md'):
        old_file.unlink()

    # Generate new prompts
    print(f"\nGenerating {len(sorted_files)} agent prompts...")

    for idx, (file_path, failures) in enumerate(sorted_files, 1):
        prompt = create_prompt(file_path, failures, idx)

        output_file = output_dir / f"{idx:02d}_agent_prompt.md"
        with open(output_file, 'w') as f:
            f.write(prompt)

        print(f"  {idx:02d}. {Path(file_path).name:45} ({len(failures):2} failures) → {output_file.name}")

    # Create index
    index_file = output_dir / "00_INDEX.md"
    with open(index_file, 'w') as f:
        f.write("# Agent Prompts - Simple Copy/Paste\n\n")
        f.write(f"**Total**: {len(sorted_files)} prompts | {sum(len(f) for _, f in sorted_files)} test failures\n\n")
        f.write("## How to Use\n\n")
        f.write("1. Open `01_agent_prompt.md`\n")
        f.write("2. Copy **ENTIRE** file (Ctrl+A, Ctrl+C)\n")
        f.write("3. Paste into your AI agent launcher\n")
        f.write("4. Wait for agent to complete (~20-30 min)\n")
        f.write("5. Verify: Run pytest command from prompt\n")
        f.write("6. Merge if all tests pass\n")
        f.write("7. Open next prompt file and repeat\n\n")
        f.write("## Launch Multiple Agents in Parallel\n\n")
        f.write("To go faster, launch 5 agents at once:\n")
        f.write("- Agent 1: Copy/paste prompt 01\n")
        f.write("- Agent 2: Copy/paste prompt 02\n")
        f.write("- Agent 3: Copy/paste prompt 03\n")
        f.write("- Agent 4: Copy/paste prompt 04\n")
        f.write("- Agent 5: Copy/paste prompt 05\n\n")
        f.write("Then verify all 5 when they complete.\n\n")
        f.write("## All Prompts\n\n")

        for idx, (file_path, failures) in enumerate(sorted_files, 1):
            f.write(f"{idx:02d}. `{idx:02d}_agent_prompt.md` - {Path(file_path).name} ({len(failures)} failures)\n")

    print(f"\n✅ Created {len(sorted_files)} prompts in: {output_dir}/")
    print(f"📋 Index: {index_file}")
    print(f"\n🚀 Start with: {output_dir}/01_agent_prompt.md")
    print(f"\n💡 Tip: Launch 5 agents in parallel (prompts 01-05) for 5x speed!")


if __name__ == '__main__':
    main()
