#!/bin/bash
# approve.sh DRAFT_FOLDER FINGERPRINT: records that the user read the full title
# and body, and said yes. FINGERPRINT is what check-draft.sh printed for the text
# that the user read, so an edit after that stops the approval.
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

[ $# -eq 2 ] || fail "Usage: approve.sh DRAFT_FOLDER FINGERPRINT"
take_snapshot "$1"
check_snapshot
print=$(fingerprint)
[ "$print" = "$2" ] || fail "The draft isn't the one with that fingerprint. Run check-draft.sh, and show the user the new text." 1
echo "$print" > "$1/approved" || fail "Can't write $1/approved."
echo "Approved. To publish it, the user types /correct:publish."
