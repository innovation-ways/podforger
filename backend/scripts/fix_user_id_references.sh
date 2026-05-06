#!/bin/bash
#
# Fix user.user_id references in test files
#
# This script finds and helps fix incorrect user model attribute references
# User model has 'id' attribute mapped to 'user_id' column
# Fixtures should use user.id, not user.user_id
#

set -e

BACKEND_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$BACKEND_DIR"

echo "====================================="
echo "User ID Reference Fixer"
echo "====================================="
echo ""

echo "Finding all user_id=*.user_id patterns..."
echo ""

# Find all occurrences
MATCHES=$(grep -rn "user_id=.*\.user_id" tests/ --include="*.py" 2>/dev/null || true)

if [ -z "$MATCHES" ]; then
    echo "✅ No issues found! All user_id references are correct."
    exit 0
fi

echo "Found issues in the following files:"
echo "$MATCHES" | cut -d: -f1 | sort -u | nl
echo ""

echo "Total issues: $(echo "$MATCHES" | wc -l)"
echo ""

# Create backup directory
BACKUP_DIR="tests/.backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

echo "Creating backups in $BACKUP_DIR/"

# Get unique files
FILES=$(echo "$MATCHES" | cut -d: -f1 | sort -u)

# Process each file
for file in $FILES; do
    echo ""
    echo "====================================="
    echo "File: $file"
    echo "====================================="

    # Show issues in this file
    echo "Issues found:"
    grep -n "user_id=.*\.user_id" "$file" --color=always
    echo ""

    # Create backup
    cp "$file" "$BACKUP_DIR/$(basename "$file")"

    # Count replacements
    COUNT=$(grep -c "user_id=.*\.user_id" "$file" || true)

    read -p "Fix $COUNT occurrence(s) in this file? (y/n/q): " choice

    case "$choice" in
        y|Y)
            # Fix the file
            sed -i 's/user_id=\([a-zA-Z_]*\)\.user_id/user_id=\1.id/g' "$file"
            echo "✅ Fixed $file"

            # Show what changed
            echo "Changes:"
            diff -u "$BACKUP_DIR/$(basename "$file")" "$file" --color=always || true
            ;;
        q|Q)
            echo "Quitting..."
            exit 0
            ;;
        *)
            echo "⏭️  Skipped $file"
            ;;
    esac
done

echo ""
echo "====================================="
echo "Summary"
echo "====================================="
echo ""

REMAINING=$(grep -rn "user_id=.*\.user_id" tests/ --include="*.py" 2>/dev/null | wc -l || echo "0")

if [ "$REMAINING" -eq 0 ]; then
    echo "✅ All issues fixed!"
else
    echo "⚠️  $REMAINING issue(s) remaining"
    echo ""
    echo "To manually fix remaining issues:"
    echo "  grep -rn 'user_id=.*\.user_id' tests/ --include='*.py'"
fi

echo ""
echo "Backups saved in: $BACKUP_DIR/"
echo ""
echo "To restore backups if needed:"
echo "  cp $BACKUP_DIR/* tests/"
