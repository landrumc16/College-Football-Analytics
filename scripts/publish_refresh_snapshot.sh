#!/usr/bin/env bash
# Publish only the validated, staged snapshot. Never overwrite concurrent production changes.
set -euo pipefail
if git diff --cached --quiet; then
  exit 0
fi
base=$(git rev-parse HEAD)
mapfile -d '' staged_paths < <(git diff --cached --name-only -z)
git commit -m "${PUBLISH_MESSAGE:-Refresh CFBD season snapshot}"
# A push can lose a race to an independent commit (a poll or rapid publication landing between rebase and push).
# Retry the whole fetch / overlap check / rebase / push sequence a few times; the safeguards apply on every attempt.
for attempt in 1 2 3; do
  git fetch origin main
  # Never combine independently generated data bundles, even when Git could merge their text.
  # A fresh current-main run must re-derive and re-validate the whole bundle instead.
  if [ -n "$(git diff --name-only "$base" origin/main -- "${staged_paths[@]}")" ]; then
    echo 'Refresh overlaps newer production data; no push performed. Run a fresh current-main refresh.' >&2
    exit 1
  fi
  if ! git rebase origin/main; then
    # Leave readable, validated JSON for the always-running keeper/monitor step.
    # Recovery is a fresh current-main workflow run, not conflict resolution by overwriting data.
    git rebase --abort
    echo 'Refresh conflicts with newer production data; no push performed. Run a fresh current-main refresh.' >&2
    exit 1
  fi
  if git push origin HEAD:main; then
    exit 0
  fi
  echo "Push attempt $attempt lost a race to a newer commit; retrying" >&2
  sleep $((attempt * 5))
done
echo 'Push did not succeed after 3 attempts; the next scheduled or watcher-driven run retries.' >&2
exit 1
