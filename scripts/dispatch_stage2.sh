#!/usr/bin/env bash
# Start one Records Room Stage 2 cycle after a production refresh published to main (Option B, owner-approved 2026-12-12).
#
# Uses only the built-in GITHUB_TOKEN (GH_TOKEN). GitHub starts no workflow for push or workflow_run events caused by
# GITHUB_TOKEN, so the Stage 2 workflow_run trigger never fired after watcher-dispatched refreshes; workflow_dispatch is
# the documented exception and does start a run. No other secret or personal token is used.
#
#   bash scripts/dispatch_stage2.sh [source_sha]          # mode=cycle, the published commit (default: HEAD)
#   STAGE2_MODE=probe bash scripts/dispatch_stage2.sh      # acceptance: a read-only probe run, allowed while dormant
#
# Dormant: unless RECORDS_ROOM_STAGE is `parallel`, a cycle is never dispatched (the Stage 2 job checks it again).
# Never fails the production run: three attempts, then a warning and a job-summary line. A failed or dropped dispatch
# loses nothing: the next cycle reconciles every commit since the last one it filed (cfa_knowledge.chronicle).
set -u
mode="${STAGE2_MODE:-cycle}"
workflow="${STAGE2_WORKFLOW:-records-room-stage2.yml}"
ref="${STAGE2_REF:-main}"
backoff="${STAGE2_DISPATCH_BACKOFF:-5}"
stage="${RECORDS_ROOM_STAGE:-dormant}"
out="${GITHUB_OUTPUT:-/dev/null}"
summary="${GITHUB_STEP_SUMMARY:-/dev/null}"

if [ "$mode" = "cycle" ] && [ "$stage" != "parallel" ]; then
  echo "Records Room stage is '$stage': no Stage 2 cycle dispatched"
  echo "stage2_dispatch=dormant" >> "$out"
  exit 0
fi
source_sha="${1:-$(git rev-parse HEAD)}"
if ! [[ "$source_sha" =~ ^[0-9a-f]{40}$ ]]; then
  echo "::warning::Stage 2 dispatch skipped: '$source_sha' is not a full commit SHA"
  echo "stage2_dispatch=invalid_source" >> "$out"
  exit 0
fi
trigger="${GITHUB_RUN_ID:-local}"
for attempt in 1 2 3; do
  if gh workflow run "$workflow" --ref "$ref" --repo "${GITHUB_REPOSITORY:?}" \
       -f mode="$mode" -f source_sha="$source_sha" -f trigger_run="$trigger" ${STAGE2_HOLD:+-f hold="$STAGE2_HOLD"}; then
    echo "Stage 2 $mode dispatched for $source_sha (run $trigger, attempt $attempt)"
    echo "stage2_dispatch=ok" >> "$out"
    echo "Records Room Stage 2 $mode dispatched for \`$source_sha\`." >> "$summary"
    exit 0
  fi
  [ "$attempt" = 3 ] || sleep $((attempt * backoff))
done
echo "::warning::Stage 2 dispatch failed after 3 attempts for $source_sha; the next cycle reconciles this commit"
echo "stage2_dispatch=failed" >> "$out"
echo "Records Room Stage 2 dispatch **failed** for \`$source_sha\`; the next cycle reconciles every missed commit." >> "$summary"
exit 0
