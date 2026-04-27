#!/bin/bash
set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

REQUIRED_FIELDS=(
    "author_name"
    "author_email"
    "category"
    "tags"
    "difficulty"
)

if [ $# -eq 0 ]; then
    FILES_TO_CHECK=$(find "$REPO_ROOT" -maxdepth 2 -name "task.toml" -not -path "*/.git/*" -not -path "*/TASKS_TO_IMPLEMENT/*" -not -path "*/ci_checks/*" -not -path "*/jobs/*" | sort)
else
    FILES_TO_CHECK=""
    for file in "$@"; do
        if [[ "$file" == */task.toml ]]; then
            FILES_TO_CHECK="$FILES_TO_CHECK $file"
        fi
    done
fi

if [ -z "$FILES_TO_CHECK" ]; then
    echo "No task.toml files to check"
    exit 0
fi

FAILED=0
for file in $FILES_TO_CHECK; do
    if [ ! -f "$file" ]; then
        echo -e "${RED}File $file does not exist, skipping${NC}"
        continue
    fi

    echo "Checking $file..."

    for field in "${REQUIRED_FIELDS[@]}"; do
        field_found=false
        if grep -q "^${field}" "$file"; then
            field_found=true
        elif grep -q "^\[metadata\]" "$file" && grep -A 20 "^\[metadata\]" "$file" | grep -q "^${field}"; then
            field_found=true
        fi

        if [ "$field_found" = false ]; then
            echo -e "${RED}Error: $file is missing required field: $field${NC}"
            FAILED=1
        fi
    done

    if grep -q "difficulty" "$file"; then
        difficulty=$(grep "difficulty" "$file" | head -1 | sed 's/.*=\s*//' | tr -d ' "'"'"'')
        if [[ ! "$difficulty" =~ ^(easy|medium|hard|very_hard)$ ]]; then
            echo -e "${RED}Error: $file has invalid difficulty: $difficulty (must be easy, medium, hard, or very_hard)${NC}"
            FAILED=1
        fi
    fi
done

if [ $FAILED -eq 1 ]; then
    echo ""
    echo -e "${RED}Some task.toml files are missing required fields or have invalid values${NC}"
    echo "Required fields: ${REQUIRED_FIELDS[*]}"
    echo "- difficulty must be one of: easy, medium, hard, very_hard"
    exit 1
fi

echo -e "${GREEN}All task.toml files contain the required fields with valid values${NC}"
