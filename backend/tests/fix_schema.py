#!/usr/bin/env python3
"""Fix schema mismatches in test files"""

import re
import sys
from pathlib import Path


def fix_episode_date(content):
    """Remove date= parameter from Episode() calls"""
    # Remove date=date.today(),
    content = re.sub(r",\s*date=date\.today\(\)", "", content)
    # Remove date=datetime.now().date(),
    content = re.sub(r",\s*date=datetime\.now\(\)\.date\(\)", "", content)
    return content


def fix_caster_name(content):
    """Replace name= with caster_name= in Caster() calls only"""
    lines = content.split("\n")
    result = []
    in_caster = False
    paren_count = 0

    for line in lines:
        if "Caster(" in line:
            in_caster = True
            paren_count = line.count("(") - line.count(")")
        elif in_caster:
            paren_count += line.count("(") - line.count(")")

        if in_caster and re.search(r"\bname\s*=", line):
            line = re.sub(r"\bname\s*=", "caster_name=", line)

        result.append(line)

        if in_caster and paren_count == 0:
            in_caster = False

    return "\n".join(result)


def fix_topic_title(content):
    """Replace title= with topic_title= in Topic() calls only"""
    lines = content.split("\n")
    result = []
    in_topic = False
    paren_count = 0

    for line in lines:
        if "Topic(" in line:
            in_topic = True
            paren_count = line.count("(") - line.count(")")
        elif in_topic:
            paren_count += line.count("(") - line.count(")")

        if in_topic and re.search(r"\btitle\s*=", line):
            line = re.sub(r"\btitle\s*=", "topic_title=", line)

        result.append(line)

        if in_topic and paren_count == 0:
            in_topic = False

    return "\n".join(result)


def fix_topic_description(content):
    """Replace description= with topic_description= in Topic() calls only"""
    lines = content.split("\n")
    result = []
    in_topic = False
    paren_count = 0

    for line in lines:
        if "Topic(" in line:
            in_topic = True
            paren_count = line.count("(") - line.count(")")
        elif in_topic:
            paren_count += line.count("(") - line.count(")")

        if in_topic and re.search(r"\bdescription\s*=", line):
            line = re.sub(r"\bdescription\s*=", "topic_description=", line)

        result.append(line)

        if in_topic and paren_count == 0:
            in_topic = False

    return "\n".join(result)


def fix_import_errors(content):
    """Fix RSSArticleClassification import location"""
    content = re.sub(
        r"from app\.models\.rss import RSSArticleClassification",
        "from app.models import RSSArticleClassification",
        content,
    )
    return content


def process_file(filepath):
    """Process a single test file"""
    with open(filepath, "r") as f:
        content = f.read()

    original = content
    content = fix_episode_date(content)
    content = fix_caster_name(content)
    content = fix_topic_title(content)
    content = fix_topic_description(content)
    content = fix_import_errors(content)

    if content != original:
        with open(filepath, "w") as f:
            f.write(content)
        return True
    return False


if __name__ == "__main__":
    test_dir = Path(__file__).parent
    py_files = list(test_dir.rglob("*.py"))
    py_files = [f for f in py_files if f.name != "fix_schema.py"]

    fixed = 0
    for py_file in py_files:
        if process_file(py_file):
            fixed += 1
            print(f"Fixed: {py_file.relative_to(test_dir)}")

    print(f"\nTotal files fixed: {fixed}/{len(py_files)}")
