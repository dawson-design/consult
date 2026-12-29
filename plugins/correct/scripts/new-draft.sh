#!/bin/bash
# new-draft.sh TOPIC: starts a correction for Consult, and prints its folder. Run
# it in the repository where the mistake happened: check-draft.sh compares the
# draft with that repository, whose path goes in the file "source".
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
umask 077

need git
echo "${1:-}" | grep -qE '^[a-z0-9]+(-[a-z0-9]+)*$' || fail "Usage: new-draft.sh TOPIC, in kebab-case."
source=$(git rev-parse --show-toplevel 2>/dev/null) || fail "Run this in the repository where the mistake happened."
require_source "$source"
folder=$corrections/$(date +%Y-%m-%d)-$1
mkdir -p "$corrections"
mkdir "$folder" || fail "Pick another topic."
echo "$source" > "$folder/source"
: > "$folder/evidence.md"
cat > "$folder/draft.md" <<'DRAFT'
# Correction: 

## Task

## What went wrong

## Example

## Expected

## Proposed change

## Cause

## Versions
DRAFT
echo "$folder"
