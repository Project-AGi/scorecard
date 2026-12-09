#!/usr/bin/env bash
# Create the `seed/v4` base branch in Project-AGi/testzone for the harder
# GitHub track. Run this once, by hand, from anywhere:
#
#   ./github_seed/setup_v4_branch.sh            # build locally, then push
#   ./github_seed/setup_v4_branch.sh --dry-run  # build locally, no push
#
# The branch has TWO commits on purpose:
#   seed/v4~1  the ledgerd task with its defects (the model's branch starts here)
#   seed/v4    an advance that renames the parser/cents helper and swaps a
#         render argument, so a rebase/merge onto seed/v4 hits conflicts in
#         parse.py, aggregate.py and render.py.
#
# Requires `gh auth status` to be green. Never force-pushes.
set -euo pipefail

REPO_SLUG="Project-AGi/testzone"
BASE_BRANCH="dev"
NEW_BRANCH="seed/v4"
HERE="$(cd "$(dirname "$0")" && pwd)"
DRY_RUN=0
[[ "${1:-}" == "--dry-run" ]] && DRY_RUN=1

command -v gh >/dev/null || { echo "gh missing" >&2; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "gh not authenticated" >&2; exit 1; }

TMP="$(mktemp -d -t tz-v4-XXXXXX)"
trap 'rm -rf "$TMP"' EXIT

echo "== clone $REPO_SLUG =="
git clone "https://github.com/$REPO_SLUG.git" "$TMP/repo"
cd "$TMP/repo"
git checkout -B "$NEW_BRANCH" "origin/$BASE_BRANCH"

echo "== commit 1: ledgerd task (v4~1) =="
cp -a "$HERE/base/." .
find . -name __pycache__ -type d -prune -exec rm -rf {} +
find . -name '*.pyc' -delete
git add -A
git -c user.name=OppaAI -c user.email=oppa.ai.org@gmail.com \
    commit -m "lab: seed ledgerd task for coding v4"
BASE_TIP="$(git rev-parse HEAD)"

echo "== check baseline fails =="
if python3 test_ledgerd.py >/dev/null 2>&1; then
  echo "ERROR: seeded test passes at baseline; refusing to push" >&2
  exit 1
fi
echo "baseline fails as intended ($BASE_TIP)"

echo "== commit 2: advance seed/v4 (rename/signature changes) =="
cp -a "$HERE/advance/." .
find . -name __pycache__ -type d -prune -exec rm -rf {} +
find . -name '*.pyc' -delete
git add -A
git -c user.name=OppaAI -c user.email=oppa.ai.org@gmail.com \
    commit -m "ledgerd: rename cents helper, swap summary args, add strict parse"
TIP="$(git rev-parse HEAD)"

echo "== check tip still fails =="
if python3 test_ledgerd.py >/dev/null 2>&1; then
  echo "ERROR: seeded test passes at seed/v4 tip; refusing to push" >&2
  exit 1
fi
echo "seed/v4 tip fails as intended ($TIP)"

echo
echo "seed/v4~1 (branch point): $BASE_TIP"
echo "seed/v4   (PR base)     : $TIP"
echo
git log --oneline -3

if [[ "$DRY_RUN" == "1" ]]; then
  echo
  echo "--dry-run: not pushing. Inspect with:"
  echo "  cd $TMP/repo && git log --stat -2"
  echo "Re-run without --dry-run to push."
  trap - EXIT
  echo "kept: $TMP/repo"
  exit 0
fi

echo "== push origin $NEW_BRANCH =="
git push -u origin "$NEW_BRANCH"
echo "done: https://github.com/$REPO_SLUG/tree/$NEW_BRANCH"
echo "re-run this script only after deleting the branch, or it will"
echo "fast-forward nothing (git will reject a non-fast-forward)."
