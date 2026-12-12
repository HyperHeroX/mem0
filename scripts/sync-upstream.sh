#!/usr/bin/env bash
# Fork-only helper (HyperHeroX): sync with mem0ai/mem0 without repeated conflicts.
#
# Branch model:
#   main       pure mirror of upstream/main, fast-forward only, never commit here
#   hyperherox fork patches as a small commit stack on top of main (deploy this)
#
# Sync = fast-forward main, then rebase the patch stack onto it. git rerere
# records every conflict resolution once and replays it automatically after,
# so a conflict in the same hunk is only ever resolved by hand one time.
#
# Usage: scripts/sync-upstream.sh [--push]
set -euo pipefail

UPSTREAM_URL="https://github.com/mem0ai/mem0.git"
FORK_BRANCH="${FORK_BRANCH:-hyperherox}"

cd "$(git rev-parse --show-toplevel)"

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "Working tree has uncommitted changes; commit or stash first." >&2
  exit 1
fi

git remote get-url upstream >/dev/null 2>&1 || git remote add upstream "$UPSTREAM_URL"
git config rerere.enabled true
git config rerere.autoupdate true

git fetch upstream main
git fetch origin

# 1. main mirrors upstream. --ff-only fails loudly if someone committed on main.
git checkout main
git merge --ff-only upstream/main

# 2. Replay fork patches on top of the new upstream.
git checkout "$FORK_BRANCH"
if ! git rebase main; then
  echo
  echo "Rebase stopped on a conflict. rerere already applied any resolution it knows."
  echo "Fix the rest, 'git add' them, then 'git rebase --continue'."
  echo "Your resolution is recorded, so the next sync resolves it automatically."
  exit 1
fi

echo "Fork patches now on top of upstream:"
git log --oneline main.."$FORK_BRANCH"

if [ "${1:-}" = "--push" ]; then
  git push origin main
  git push --force-with-lease origin "$FORK_BRANCH"
fi
