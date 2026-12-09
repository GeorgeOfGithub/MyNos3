#!/usr/bin/env bash
# run_verify_loop.sh - run scripts/verify_42_startup.sh N times sequentially.
# Usage: run_verify_loop.sh <N> [<label_prefix>]
# Writes a TSV summary to debug/runs/<label_prefix>_summary.tsv.

set -u
N="${1:-10}"
PREFIX="${2:-loop}"
SUMMARY="/workspaces/dtu-satellite-supply-chain-NOS3-Draco/debug/runs/${PREFIX}_summary.tsv"
mkdir -p "$(dirname "$SUMMARY")"
: >"$SUMMARY"

PASS=0
FAIL=0
for i in $(seq 1 "$N"); do
    LABEL="${PREFIX}_$(printf '%02d' "$i")"
    echo "==================== $LABEL ===================="
    if /workspaces/dtu-satellite-supply-chain-NOS3-Draco/scripts/verify_42_startup.sh "$LABEL"; then
        printf "%s\tPASS\n" "$LABEL" >>"$SUMMARY"
        PASS=$((PASS+1))
    else
        printf "%s\tFAIL\n" "$LABEL" >>"$SUMMARY"
        FAIL=$((FAIL+1))
    fi
    echo "[loop] running tally: PASS=$PASS FAIL=$FAIL  ($i/$N)"
done

echo
echo "========== FINAL: $PASS pass, $FAIL fail of $N =========="
echo "summary: $SUMMARY"
cat "$SUMMARY"
