#!/bin/bash
# Verifies that README.md mentions the team name from task.toml's author_name field.
# The README must list team members per the submission rules.

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

if [ $# -eq 0 ]; then
    TASK_DIRS=$(find tasks -mindepth 1 -maxdepth 1 -type d | sort)
else
    TASK_DIRS="$@"
fi

FAILED=0

for task_dir in $TASK_DIRS; do
    [ -d "$task_dir" ] || continue
    task_name=$(basename "$task_dir")

    readme="$task_dir/README.md"
    toml="$task_dir/task.toml"

    if [ ! -f "$readme" ]; then
        echo -e "${RED}❌ $task_name: Missing README.md${NC}"
        FAILED=1
        continue
    fi

    if [ ! -f "$toml" ]; then
        echo -e "${YELLOW}⚠️  $task_name: Missing task.toml, skipping team name check${NC}"
        continue
    fi

    # Extract author_name from task.toml
    author_name=$(grep -m1 '^author_name' "$toml" | sed 's/^author_name[[:space:]]*=[[:space:]]*"//;s/"$//' || true)
    if [ -z "$author_name" ]; then
        author_name=$(grep -A 20 '^\[metadata\]' "$toml" | grep -m1 '^author_name' | sed 's/^author_name[[:space:]]*=[[:space:]]*"//;s/"$//' || true)
    fi

    if [ -z "$author_name" ]; then
        echo -e "${YELLOW}⚠️  $task_name: No author_name in task.toml, skipping team name check${NC}"
        continue
    fi

    # Check README mentions the team name
    if ! grep -qi "$author_name" "$readme"; then
        echo -e "${RED}❌ $task_name: README.md does not mention the team name '$author_name'.${NC}"
        echo -e "${YELLOW}   Team members must be listed in README.md. Add a section like:${NC}"
        echo -e "${YELLOW}   ## Team\n   **$author_name** — member1, member2${NC}"
        FAILED=1
    else
        echo -e "${GREEN}✅ $task_name: README.md mentions team '$author_name'${NC}"
    fi
done

if [ $FAILED -eq 1 ]; then
    exit 1
else
    echo -e "${GREEN}All READMEs mention the team name.${NC}"
fi