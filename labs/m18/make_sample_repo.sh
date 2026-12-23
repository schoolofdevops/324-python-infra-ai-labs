#!/usr/bin/env bash
# Seed a small Git repository with a fixed history, and write the CI results
# the mock CI API will serve for each commit. Run from the repository root.
# Everything is created under labs/m18/work/ (ignored by Git). Safe to re-run.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="${M18_WORK:-$here/work}"
repo="$work/sample-repo"

rm -rf "$repo" "$work/ci-fixture.json"
mkdir -p "$repo"
git init -q -b main "$repo"
git -C "$repo" config user.name "Release Bot"
git -C "$repo" config user.email "release-bot@example.invalid"
git -C "$repo" config commit.gpgsign false
git -C "$repo" config tag.gpgsign false
git -C "$repo" config core.hooksPath /dev/null

n=0
commit() {
  # commit <iso-date> <subject>
  n=$((n + 1))
  echo "$2" >> "$repo/history.txt"
  git -C "$repo" add history.txt
  GIT_AUTHOR_DATE="$1" GIT_COMMITTER_DATE="$1" git -C "$repo" commit -q -m "$2"
}

commit "2026-05-04T09:00:00+00:00" "chore: initial import"
commit "2026-05-05T09:00:00+00:00" "feat: add job scheduler"
commit "2026-05-06T09:00:00+00:00" "fix: retry failed uploads"
git -C "$repo" tag v1.2.0
c3=$(git -C "$repo" rev-parse HEAD)
commit "2026-05-07T09:00:00+00:00" "fix: handle empty queue"
c4=$(git -C "$repo" rev-parse HEAD)
commit "2026-05-08T09:00:00+00:00" "feat: add --dry-run flag"
c5=$(git -C "$repo" rev-parse HEAD)
commit "2026-05-09T09:00:00+00:00" "docs: update readme"
c6=$(git -C "$repo" rev-parse HEAD)
commit "2026-05-10T09:00:00+00:00" "feat!: drop legacy v1 config"
c7=$(git -C "$repo" rev-parse HEAD)
commit "2026-05-11T09:00:00+00:00" "fix: close file handles on exit"
c8=$(git -C "$repo" rev-parse HEAD)

# CI results per commit, in the field names the mock API serves.
cat > "$work/ci-fixture.json" <<JSON
{
  "$c4": [
    {"name": "tests", "status": "completed", "conclusion": "success", "head_sha": "$c4"},
    {"name": "lint",  "status": "completed", "conclusion": "success", "head_sha": "$c3"}
  ],
  "$c5": [],
  "$c6": [
    {"name": "tests", "status": "in_progress", "conclusion": null, "head_sha": "$c6"},
    {"name": "lint",  "status": "completed", "conclusion": "success", "head_sha": "$c6"}
  ],
  "$c7": [
    {"name": "tests", "status": "completed", "conclusion": "success", "head_sha": "$c7"},
    {"name": "lint",  "status": "completed", "conclusion": "success", "head_sha": "$c7"}
  ],
  "$c8": [
    {"name": "tests", "status": "completed", "conclusion": "failure", "head_sha": "$c8"},
    {"name": "lint",  "status": "completed", "conclusion": "success", "head_sha": "$c8"}
  ]
}
JSON

echo "sample repository ready: ${repo#"$PWD"/}"
git -C "$repo" log --oneline --decorate
