#!/bin/bash
# ============================================================================
# run_seeds.sh - PodForger Database Seed Runner
# ============================================================================
# Purpose: Execute seed SQL files in order to populate database
# Usage:
#   ./run_seeds.sh              # Run core seeds only (001-099)
#   ./run_seeds.sh --all        # Run all seeds (core + demo)
#   ./run_seeds.sh --demo       # Run demo seeds only (100+)
#   ./run_seeds.sh --file 001   # Run specific seed file
#
# Environment Variables:
#   PGHOST     - Database host (default: localhost)
#   PGPORT     - Database port (default: 5432)
#   PGDATABASE - Database name (default: podforger)
#   PGUSER     - Database user (default: podforger)
#   PGPASSWORD - Database password (reads from env or prompts)
#
# Examples:
#   # Run core seeds on local dev database
#   ./run_seeds.sh
#
#   # Run all seeds with custom database
#   PGDATABASE=podforger_dev ./run_seeds.sh --all
#
#   # Run via Docker
#   docker exec -i podforger-postgres psql -U podforger < 001_llm_configurations.sql
# ============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ENV_FILE="$PROJECT_ROOT/.env"

# Load .env file if it exists
if [ -f "$ENV_FILE" ]; then
    echo -e "Loading config from: ${BLUE}$ENV_FILE${NC}"
    # Export POSTGRES_* variables from .env
    set -a
    source <(grep -E '^POSTGRES_' "$ENV_FILE" | sed 's/\r$//')
    set +a
fi

# Map POSTGRES_* to PG* variables (with fallbacks)
PGHOST="${PGHOST:-${POSTGRES_HOST:-localhost}}"
PGPORT="${PGPORT:-${POSTGRES_PORT:-5432}}"
PGDATABASE="${PGDATABASE:-${POSTGRES_DB:-podforger}}"
PGUSER="${PGUSER:-${POSTGRES_USER:-podforger}}"
PGPASSWORD="${PGPASSWORD:-${POSTGRES_PASSWORD:-}}"

# Parse arguments
MODE="core"
SPECIFIC_FILE=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --all)
            MODE="all"
            shift
            ;;
        --demo)
            MODE="demo"
            shift
            ;;
        --core)
            MODE="core"
            shift
            ;;
        --file)
            MODE="specific"
            SPECIFIC_FILE="$2"
            shift 2
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --core       Run core seeds only (001-099) [default]"
            echo "  --all        Run all seeds (core + demo)"
            echo "  --demo       Run demo seeds only (100+)"
            echo "  --file NUM   Run specific seed file (e.g., --file 001)"
            echo "  --help       Show this help message"
            echo ""
            echo "Environment Variables:"
            echo "  PGHOST       Database host (default: localhost)"
            echo "  PGPORT       Database port (default: 5432)"
            echo "  PGDATABASE   Database name (default: podforger)"
            echo "  PGUSER       Database user (default: podforger)"
            echo "  PGPASSWORD   Database password"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# Header
echo -e "${BLUE}============================================================================${NC}"
echo -e "${BLUE}PodForger Database Seed Runner${NC}"
echo -e "${BLUE}============================================================================${NC}"
echo -e "Mode: ${YELLOW}${MODE}${NC}"
echo -e "Database: ${YELLOW}${PGUSER}@${PGHOST}:${PGPORT}/${PGDATABASE}${NC}"
echo ""

# Check if psql is available
if ! command -v psql &> /dev/null; then
    echo -e "${RED}Error: psql command not found. Please install PostgreSQL client.${NC}"
    echo "Alternative: Run via Docker:"
    echo "  docker exec -i podforger-postgres psql -U podforger < seed_file.sql"
    exit 1
fi

# Function to run a seed file
run_seed() {
    local file="$1"
    local filename=$(basename "$file")

    echo -e -n "  Running ${YELLOW}${filename}${NC}... "

    if PGPASSWORD="${PGPASSWORD}" psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -f "$file" -q 2>&1; then
        echo -e "${GREEN}OK${NC}"
        return 0
    else
        echo -e "${RED}FAILED${NC}"
        return 1
    fi
}

# Get seed files based on mode
get_seed_files() {
    case $MODE in
        core)
            # Core seeds: 001-099
            find "$SCRIPT_DIR" -name '0[0-9][0-9]_*.sql' | sort
            ;;
        demo)
            # Demo seeds: 100+
            find "$SCRIPT_DIR" -name '1[0-9][0-9]_*.sql' | sort
            ;;
        all)
            # All seeds
            find "$SCRIPT_DIR" -name '[0-9][0-9][0-9]_*.sql' | sort
            ;;
        specific)
            # Specific file
            find "$SCRIPT_DIR" -name "${SPECIFIC_FILE}*.sql" | sort
            ;;
    esac
}

# Get list of files to run
FILES=$(get_seed_files)

if [ -z "$FILES" ]; then
    echo -e "${YELLOW}No seed files found for mode: ${MODE}${NC}"
    exit 0
fi

# Count files
FILE_COUNT=$(echo "$FILES" | wc -l)
echo -e "Found ${GREEN}${FILE_COUNT}${NC} seed file(s) to run:"
echo ""

# List files
for file in $FILES; do
    echo -e "  - $(basename $file)"
done
echo ""

# Confirm before running
if [ -t 0 ]; then
    read -p "Continue? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}Aborted.${NC}"
        exit 0
    fi
fi

echo ""
echo -e "${BLUE}Running seeds...${NC}"
echo ""

# Run each seed file
SUCCESS_COUNT=0
FAIL_COUNT=0

for file in $FILES; do
    if run_seed "$file"; then
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
done

echo ""
echo -e "${BLUE}============================================================================${NC}"
echo -e "Results: ${GREEN}${SUCCESS_COUNT} succeeded${NC}, ${RED}${FAIL_COUNT} failed${NC}"
echo -e "${BLUE}============================================================================${NC}"

if [ $FAIL_COUNT -gt 0 ]; then
    exit 1
fi

exit 0
