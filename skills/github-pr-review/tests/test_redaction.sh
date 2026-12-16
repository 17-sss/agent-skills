#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SKILL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
TEST_TMP=$(mktemp -d "${TMPDIR:-/tmp}/github-pr-review-tests.XXXXXX")
trap 'rm -rf "$TEST_TMP"' EXIT

export PATH="$SCRIPT_DIR/fake-bin:$PATH"
export FAKE_SECRET_TOKEN='redaction-env-should-not-leak'
export FAKE_GH_LOG="$TEST_TMP/gh.log"
: >"$FAKE_GH_LOG"
reviewed_sha=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
base_sha=cccccccccccccccccccccccccccccccccccccccc
revisions=(--commit-sha "$reviewed_sha" --base-sha "$base_sha" --base-ref main)

assert_not_contains() {
  local file=$1 pattern=$2
  if grep -qF -- "$pattern" "$file"; then
    printf 'not ok - %s still contains %s\n' "$file" "$pattern" >&2
    cat "$file" >&2
    exit 1
  fi
}

assert_contains() {
  local file=$1 pattern=$2
  if ! grep -qF -- "$pattern" "$file"; then
    printf 'not ok - %s missing %s\n' "$file" "$pattern" >&2
    cat "$file" >&2
    exit 1
  fi
}

assert_private_tree() {
  python3 - "$1" <<'PY'
import os
import stat
import sys
from pathlib import Path

root = Path(sys.argv[1])
paths = [root] + [path for path in root.rglob("*") if path.exists()]
for path in paths:
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077:
        raise SystemExit(f"{path} is not private: {oct(mode)}")
PY
}

body="$TEST_TMP/review.md"
printf 'review body\n' > "$body"

post_out="$TEST_TMP/post.out"
post_err="$TEST_TMP/post.err"
if bash "$SKILL_DIR/scripts/post_review.sh" OWNER/REPO#1 "$body" "${revisions[@]}" >"$post_out" 2>"$post_err"; then
  printf 'not ok - post_review should fail under fake gh\n' >&2
  exit 1
fi
assert_not_contains "$post_err" "$FAKE_SECRET_TOKEN"
assert_not_contains "$post_err" 'Authorization: token='
assert_contains "$post_err" '[REDACTED]'
printf 'ok 1 - post_review redacts failing gh stderr\n'

collect_dir="$TEST_TMP/context"
collect_out="$TEST_TMP/collect.out"
collect_err="$TEST_TMP/collect.err"
if bash "$SKILL_DIR/scripts/collect_pr_context.sh" OWNER/REPO#1 --output-dir "$collect_dir" >"$collect_out" 2>"$collect_err"; then
  printf 'not ok - collect_pr_context should fail under fake gh\n' >&2
  exit 1
fi
for file in "$collect_dir"/* "$collect_err"; do
  [[ -f "$file" ]] || continue
  assert_not_contains "$file" "$FAKE_SECRET_TOKEN"
  assert_not_contains "$file" 'Authorization: token='
  assert_not_contains "$file" 'x-access-token:'
done
assert_contains "$collect_dir/pr-view.err" '[REDACTED]'
printf 'ok 2 - collect_pr_context redacts saved gh stderr\n'

assert_private_tree "$collect_dir"
printf 'ok 3 - collect_pr_context keeps output permissions private\n'

: >"$FAKE_GH_LOG"
export FAKE_INACTIVE_AUTH_FAIL=1
export FAKE_REVIEW_SUCCEED=1
active_out="$TEST_TMP/active.out"
active_err="$TEST_TMP/active.err"
bash "$SKILL_DIR/scripts/post_review.sh" OWNER/REPO#1 "$body" "${revisions[@]}" >"$active_out" 2>"$active_err"
assert_contains "$FAKE_GH_LOG" 'auth status --active --hostname github.com'
assert_contains "$FAKE_GH_LOG" 'pr view https://github.com/OWNER/REPO/pull/1 --json'
assert_contains "$FAKE_GH_LOG" "commit_id=$reviewed_sha"
assert_contains "$active_out" 'https://github.com/OWNER/REPO/pull/1#pullrequestreview-2'
assert_contains "$FAKE_GH_LOG" '--method POST repos/OWNER/REPO/pulls/1/reviews -f event=COMMENT'
printf 'ok 4 - posting uses the active identity and verifies the reviewed head\n'

: >"$FAKE_GH_LOG"
export FAKE_HEAD_SHA=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
drift_out="$TEST_TMP/drift.out"
drift_err="$TEST_TMP/drift.err"
if bash "$SKILL_DIR/scripts/post_review.sh" OWNER/REPO#1 "$body" "${revisions[@]}" >"$drift_out" 2>"$drift_err"; then
  printf 'not ok - post_review should stop after PR head drift\n' >&2
  exit 1
fi
assert_contains "$drift_err" 'PR head moved from reviewed SHA'
if grep -F -- '--method POST' "$FAKE_GH_LOG" >/dev/null; then
  printf 'not ok - post_review mutated GitHub after detecting head drift\n' >&2
  cat "$FAKE_GH_LOG" >&2
  exit 1
fi
printf 'ok 5 - posting stops when the PR head moves\n'

cat >"$TEST_TMP/emit-credentials.sh" <<'EOF'
printf '%s\n' '{"message":"aUtHoRiZaTiOn :  bAsIc   fake-json-secret","quoted":"Authorization: Basic \"fake-json-quoted-secret\"","ok":true}'
printf '%s\n' 'Authorization: Bearer fake-bearer-secret' 'AUTHORIZATION: token fake-token-secret' 'Authorization: Bearer "fake-double-secret"' "Authorization: Basic 'fake-single-secret'" 'GH_TOKEN=fake-env-secret' 'https://x-access-token:fake-url-secret@github.com/OWNER/REPO' 'http://user:fake-http-secret@github.com/OWNER/REPO' 'github_pat_fakeprefixsecret' >&2
exit 17
EOF
safe_out="$TEST_TMP/safe.json"
safe_err="$TEST_TMP/safe.err"
if bash -c 'source "$1"; capture_command "$2" "$3" bash "$4"' _ "$SKILL_DIR/scripts/redaction.sh" "$safe_out" "$safe_err" "$TEST_TMP/emit-credentials.sh"; then
  printf 'not ok - capture must preserve command failure\n' >&2
  exit 1
else
  [[ $? -eq 17 ]] || { printf 'not ok - capture changed command failure code\n' >&2; exit 1; }
fi
for secret in fake-json-secret fake-json-quoted-secret fake-bearer-secret fake-token-secret fake-double-secret fake-single-secret fake-env-secret fake-url-secret fake-http-secret fakeprefixsecret; do
  assert_not_contains "$safe_out" "$secret"
  assert_not_contains "$safe_err" "$secret"
done
python3 -m json.tool "$safe_out" >/dev/null
assert_contains "$safe_err" '[REDACTED]'
assert_contains "$safe_err" 'http://[REDACTED]@github.com/OWNER/REPO'
printf 'ok 6 - capture redacts mixed headers and preserves JSON and exit status\n'

mkdir "$TEST_TMP/fail-bin"
printf '#!/usr/bin/env bash\nexit 31\n' >"$TEST_TMP/fail-bin/python3"
chmod +x "$TEST_TMP/fail-bin/python3"
if PATH="$TEST_TMP/fail-bin:$PATH" bash -c 'source "$1"; capture_command "$2" "$3" bash "$4"' _ "$SKILL_DIR/scripts/redaction.sh" "$TEST_TMP/failed.out" "$TEST_TMP/failed.err" "$TEST_TMP/emit-credentials.sh" >"$TEST_TMP/failed.log" 2>&1; then
  printf 'not ok - failed redaction must stop capture\n' >&2
  exit 1
else
  [[ $? -eq 125 ]] || { printf 'not ok - unexpected redaction failure code\n' >&2; exit 1; }
fi
[[ ! -e "$TEST_TMP/failed.out" && ! -e "$TEST_TMP/failed.err" ]] || { printf 'not ok - failed redaction left output files\n' >&2; exit 1; }
assert_not_contains "$TEST_TMP/failed.log" fake-bearer-secret
printf 'ok 7 - failed redaction leaves no raw output\n'

if command -v timeout >/dev/null 2>&1; then
  cat >"$TEST_TMP/interrupt-credentials.sh" <<'EOF'
printf '%s\n' 'Authorization: Bearer fake-interrupt-secret'
sleep 5
EOF
  if TMPDIR="$TEST_TMP" timeout --kill-after=2s -s TERM 1s bash -c \
    'source "$1"; capture_command "$2" "$3" bash "$4"' _ \
    "$SKILL_DIR/scripts/redaction.sh" "$TEST_TMP/interrupted.out" \
    "$TEST_TMP/interrupted.err" "$TEST_TMP/interrupt-credentials.sh" \
    >"$TEST_TMP/interrupted.log" 2>&1; then
    printf 'not ok - interrupted capture unexpectedly succeeded\n' >&2
    exit 1
  fi
  if find "$TEST_TMP" -maxdepth 1 -name 'pr-redaction.*' | grep -q .; then
    printf 'not ok - interrupted capture left a FIFO directory\n' >&2
    exit 1
  fi
  for file in "$TEST_TMP/interrupted.out" "$TEST_TMP/interrupted.err" "$TEST_TMP/interrupted.log"; do
    [[ -f "$file" ]] && assert_not_contains "$file" fake-interrupt-secret
  done
  printf 'ok 8 - interrupted capture cleans FIFOs and does not expose raw output\n'
fi

unset FAKE_HEAD_SHA
export FAKE_COLLECT=1
collector="$SKILL_DIR/scripts/collect_pr_context.sh"
poster="$SKILL_DIR/scripts/post_review.sh"
: > "$FAKE_GH_LOG"
stable="$TEST_TMP/stable"
bash "$collector" topic --repo OWNER/REPO -o "$stable" > "$collect_out" 2>"$collect_err"
assert_private_tree "$stable"
assert_contains "$stable/manifest.txt" "head_sha=$reviewed_sha"
assert_contains "$stable/manifest.txt" "base_sha=$base_sha"
assert_contains "$stable/manifest.txt" 'base_ref=main'
assert_contains "$FAKE_GH_LOG" 'pr diff https://github.com/OWNER/REPO/pull/1'
assert_not_contains "$stable/pr-view.json" 'redaction-test-value'
assert_contains "$stable/pr-diff.patch" 'fixture'
if bash "$collector" topic -o "$stable" > "$collect_out" 2>"$collect_err"; then exit 1; fi
assert_contains "$collect_err" "must be empty"
printf 'ok 9 - collection pins the resolved PR, publishes a private manifest and refuses reuse\n'

for failure in "FAKE_HEAD_SHA=$base_sha" "FAKE_BASE_SHA=$reviewed_sha" "FAKE_BASE_NAME=release" "FAKE_NUMBER=2" "FAKE_RECHECK_FAIL=1" "FAKE_HEAD_SHA=invalid"; do
  : > "$FAKE_GH_LOG"
  discarded="$TEST_TMP/$failure"
  if env "$failure" bash "$collector" OWNER/REPO#1 -o "$discarded" > "$collect_out" 2>"$collect_err"; then
    printf 'not ok - accepted inconsistent collection %s\n' "$failure" >&2
    exit 1
  fi
  [[ ! -e "$discarded/manifest.txt" && ! -e "$discarded/pr-view.json" && ! -e "$discarded/pr-diff.patch" ]]
  [[ -z "$(find "$discarded" -name '.collect.*')" ]]
  if env "$failure" bash "$poster" OWNER/REPO#1 "$body" "${revisions[@]}" > "$post_out" 2>"$post_err"; then
    printf 'not ok - posted with incompatible target %s\n' "$failure" >&2
    exit 1
  fi
  assert_not_contains "$FAKE_GH_LOG" '--method POST'
done
printf 'ok 10 - drift, invalid identity and unavailable recheck discard partial data and prevent posting\n'

: > "$FAKE_GH_LOG"
if bash "$poster" OWNER/REPO#1 "$body" --commit-sha "$reviewed_sha" >"$post_out" 2>"$post_err"; then exit 1; fi
assert_contains "$post_err" '--base-sha'
bash "$poster" OWNER/REPO#1 "$body" "${revisions[@]}" --dry-run >"$post_out" 2>"$post_err"
assert_not_contains "$FAKE_GH_LOG" '--method POST'
assert_contains "$post_out" 'review was not posted'
printf 'ok 11 - incomplete revision inputs and dry-runs cannot post\n'

for event in --approve --request-changes; do
  bash "$poster" https://github.com/OWNER/REPO/pull/1 "$body" "${revisions[@]}" "$event" >"$post_out" 2>"$post_err"
  assert_contains "$post_out" '#pullrequestreview-2'
done
assert_contains "$FAKE_GH_LOG" 'event=APPROVE'
assert_contains "$FAKE_GH_LOG" 'event=REQUEST_CHANGES'
for failure in "FAKE_RECEIPT_ACCOUNT=other" "FAKE_RECEIPT_SHA=$base_sha"; do
  : > "$FAKE_GH_LOG"
  if env "$failure" bash "$poster" 1 --repo OWNER/REPO "$body" "${revisions[@]}" >"$post_out" 2>"$post_err"; then exit 1; fi
  assert_contains "$post_err" 'Check GitHub before retrying'
  [[ "$(grep -c -- '--method POST' "$FAKE_GH_LOG")" -eq 1 ]]
done
printf 'ok 12 - explicit events and response identity verified without duplicate retries\n'
: > "$FAKE_GH_LOG"
reject_ambiguous_post() {
  if bash "$poster" OWNER/REPO#1 "$body" "${revisions[@]}" "$@" > "$post_out" 2>"$post_err"; then
    printf 'not ok - ambiguous review request was accepted\n' >&2
    exit 1
  fi
}
reject_ambiguous_post --comment --approve
reject_ambiguous_post --approve --request-changes
reject_ambiguous_post --repo OTHER/REPO
reject_ambiguous_post --base-ref develop
reject_ambiguous_post --base-sha "$reviewed_sha"
reject_ambiguous_post --commit-sha "$base_sha"
if bash "$collector" OWNER/REPO#1 --repo OWNER/OTHER -o "$TEST_TMP/conflict" > "$collect_out" 2>"$collect_err"; then exit 1; fi
assert_contains "$collect_err" 'conflicting repository'
[[ ! -s "$FAKE_GH_LOG" ]]
printf 'ok 13 - conflicting target, revision and review event arguments fail before contacting GitHub\n'

mkdir "$TEST_TMP/occupied"
touch "$TEST_TMP/occupied/"$'\n'
if bash "$collector" 1 --repo OWNER/REPO -o "$TEST_TMP/occupied" > "$collect_out" 2>"$collect_err"; then exit 1; fi
assert_contains "$collect_err" 'must be empty'
[[ -f "$TEST_TMP/occupied/"$'\n' ]]
bash "$collector" git@github.com:OWNER/REPO.git/pull/1 --repo owner/repo -o "$TEST_TMP/ssh" > "$collect_out" 2>"$collect_err"
assert_contains "$TEST_TMP/ssh/manifest.txt" 'repo=OWNER/REPO'
bash "$poster" 1 --repo owner/repo "$body" "${revisions[@]}" --dry-run > "$post_out" 2>"$post_err"
assert_contains "$post_out" 'review was not posted'
printf 'ok 14 - collector preserves unusual existing filenames and normalizes equivalent repository names\n'

: > "$FAKE_GH_LOG"
for ref in topic 1 OWNER/REPO#1; do
  bash "$poster" "$ref" "$body" --commit-sha "$reviewed_sha" --dry-run >"$post_out" 2>"$post_err"
  assert_contains "$post_out" 'repos/OWNER/REPO/pulls/1/reviews'
  assert_contains "$post_err" 'Head-only preview'
  if FAKE_HEAD_SHA=$base_sha bash "$poster" "$ref" "$body" --commit-sha "$reviewed_sha" --dry-run >"$post_out" 2>"$post_err"; then exit 1; fi
  assert_contains "$post_err" 'PR head moved'
done
for ref in topic 1; do
  if bash "$poster" "$ref" "$body" "${revisions[@]}" >"$post_out" 2>"$post_err"; then exit 1; fi
  assert_contains "$post_err" 'reviewed PR URL'
done
assert_not_contains "$FAKE_GH_LOG" '--method POST'
printf 'ok 15 - branch and local-number previews still check the head without relaxing posting requirements\n'

for suffix in '#discussion_r42' '?diff=split' '/files#diff-123'; do
  url="https://github.com/OWNER/REPO/pull/1$suffix"
  : > "$FAKE_GH_LOG"
  bash "$poster" "$url" "$body" "${revisions[@]}" --dry-run >"$post_out" 2>"$post_err"
  assert_contains "$FAKE_GH_LOG" 'pr view https://github.com/OWNER/REPO/pull/1 --json'
  assert_not_contains "$FAKE_GH_LOG" "$suffix"
  assert_not_contains "$FAKE_GH_LOG" '--method POST'
  : > "$FAKE_GH_LOG"
  if bash "$collector" "$url" --repo OTHER/REPO > "$collect_out" 2>"$collect_err"; then exit 1; fi
  assert_contains "$collect_err" 'conflicting repository'
  [[ ! -s "$FAKE_GH_LOG" ]]
done
printf 'ok 16 - discussion and file URLs pin the same PR and reject conflicting repositories\n'

bash "$collector" -o "$TEST_TMP/current" > "$collect_out" 2>"$collect_err"
assert_contains "$TEST_TMP/current/manifest.txt" 'url=https://github.com/OWNER/REPO/pull/1'
assert_contains "$FAKE_GH_LOG" 'pr view --json'
assert_contains "$FAKE_GH_LOG" 'pr diff https://github.com/OWNER/REPO/pull/1'
printf 'ok 17 - omitted PR resolves the current branch once and pins subsequent reads\n'

cat >"$TEST_TMP/patch" <<'PATCH'
+GH_TOKEN="fixture-hidden-first" GITHUB_TOKEN = 'fixture-hidden-second with spaces'
+pAt="fixture-hidden-third\",} fixture-hidden-tail" token=fixture-hidden-last
+Authorization: token = "fixture-hidden-header"
+GITHUB_TOKEN: fixture-hidden-yaml
+GH_TOKEN: |-
+  fixture-hidden-block
+other: keep
+curl --data "{\"token\":\"fixture-hidden-nested\"}"
+{"token":"fixture-hidden-json","Authorization":"Bearer fixture-hidden-auth","safe":"그대로"}
+compat=true
+azureDevOpsPat=fixture-hidden-a customPAT="fixture-hidden-b with spaces" COMPAT=true
-GitHubPat: fixture-hidden-c
+if (customPAT == null) return
+if (token == null) return
+curl -H 'Authorization: Bearer fixture-hidden-curl' /docs
+token="fixture-hidden-start
+fixture-hidden-end" # preserve the comment
+unchanged="검토용" # keep this line
@@ -1,2 +1,2 @@
 token="first
-fixture-hidden-old"
+fixture-hidden-new"
+GH_TOKEN="fixture-hidden-truncated\
diff --git a/example b/example
@@ -1 +1 @@
+unrelated=visible
PATCH
FAKE_PATCH_FILE="$TEST_TMP/patch" bash "$collector" OWNER/REPO#1 -o "$TEST_TMP/quoted" >"$collect_out" 2>"$collect_err"
assert_not_contains "$TEST_TMP/quoted/pr-diff.patch" 'fixture-hidden'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+unchanged="검토용" # keep this line'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '# preserve the comment'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+compat=true'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+azureDevOpsPat=[REDACTED] customPAT=[REDACTED] COMPAT=true'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '-GitHubPat: [REDACTED]'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+if (customPAT == null) return'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+other: keep'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+if (token == null) return'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" "+curl -H 'Authorization: [REDACTED]' /docs"
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+{"token":"[REDACTED]","Authorization":"[REDACTED]","safe":"그대로"}'
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '+unrelated=visible'
[[ $(wc -l <"$TEST_TMP/quoted/pr-diff.patch") -eq $(wc -l <"$TEST_TMP/patch") ]]
assert_contains "$TEST_TMP/quoted/pr-diff.patch" '[REDACTED]'
printf 'ok 18 - diff redaction covers quoted, escaped and adjacent assignments\n'

cat >"$TEST_TMP/view.json" <<'JSON'
{
  "url":"https://github.com/OWNER/REPO/pull/1","number":1,"baseRefName":"main",
  "baseRefOid":"cccccccccccccccccccccccccccccccccccccccc",
  "headRefOid":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "title":"검토 \"제목\"","body":"token=\"fixture-hidden-a\"\n다음 줄",
  "reviews":[{"body":"GH_TOKEN = 'fixture-hidden-b, }' ok"},{"body":"Authorization: Basic \"fixture-hidden-c\\\" fixture-hidden-d\" ok"}],
  "commits":[{"messageBody":"GITHUB_TOKEN=\u0022fixture-hidden-e\u0022 끝"}],
  "labels":[{"name":"token=\"fixture-hidden-f\\"},{"name":"token=\\\"fixture-hidden-g"}],
  "extra":{"token":"fixture-hidden-key","Authorization":"Bearer fixture-hidden-auth"},
  "settings":{"azureDevOpsPat":"fixture-hidden-a","customPAT":"fixture-hidden-b","compat":true,"COMPAT":"keep"},
  "config":{"deploy-pat":"fixture-hidden-d","ci.PAT":"fixture-hidden-e","build_PAT":"fixture-hidden-f"},
  "description":"GitHubPat=\"fixture-hidden-c with spaces\" expat=keep",
  "examples":["curl --data \"{\\\"token\\\":\\\"fixture-hidden-nested\\\"}\"",
              "GITHUB_TOKEN: >\n  fixture-hidden-block\nnext: keep",
              "```diff\n token=\"start\n-fixture-hidden-old\"\n+fixture-hidden-new\"\n```\nkeep"],
  "isDraft":false,"reviewDecision":null
}
JSON
FAKE_VIEW_FILE="$TEST_TMP/view.json" bash "$collector" OWNER/REPO#1 -o "$TEST_TMP/nested" >"$collect_out" 2>"$collect_err"
assert_contains "$TEST_TMP/nested/manifest.txt" "head_sha=$reviewed_sha"
assert_not_contains "$TEST_TMP/nested/pr-view.json" 'fixture-hidden'
python3 - "$TEST_TMP/nested/pr-view.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    data = json.load(f)
assert data["title"] == '검토 "제목"'
assert data["body"] == "token=[REDACTED]\n다음 줄"
assert [review["body"] for review in data["reviews"]] == [
    "GH_TOKEN = [REDACTED] ok", "Authorization: [REDACTED] ok"
]
assert data["commits"][0]["messageBody"] == "GITHUB_TOKEN=[REDACTED] 끝"
assert data["extra"] == {"token":"[REDACTED]", "Authorization":"[REDACTED]"}
assert data["settings"] == {"azureDevOpsPat":"[REDACTED]", "customPAT":"[REDACTED]", "compat":True, "COMPAT":"keep"}
assert data["config"] == dict.fromkeys(("deploy-pat", "ci.PAT", "build_PAT"), "[REDACTED]")
assert data["description"] == "GitHubPat=[REDACTED] expat=keep"
assert data["examples"][1].endswith("next: keep")
assert data["examples"][2].endswith("```\nkeep")
assert data["isDraft"] is False and data["reviewDecision"] is None
PY
printf 'ok 19 - nested PR JSON remains valid and retains unrelated content after redaction\n'

cat >"$TEST_TMP/receipt.json" <<'JSON'
{"id":2,"state":"COMMENTED","html_url":"https://github.com/OWNER/REPO/pull/1#pullrequestreview-2","user":{"login":"reviewer"},"commit_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","body":"token=\"fixture-hidden-a\""}
JSON
: > "$FAKE_GH_LOG"
FAKE_RECEIPT_FILE="$TEST_TMP/receipt.json" bash "$poster" OWNER/REPO#1 "$body" "${revisions[@]}" >"$post_out" 2>"$post_err"
assert_contains "$post_out" '#pullrequestreview-2'
assert_not_contains "$post_out" 'fixture-hidden'
assert_not_contains "$post_err" 'fixture-hidden'
[[ "$(grep -c -- '--method POST' "$FAKE_GH_LOG")" -eq 1 ]]
printf 'ok 20 - quoted examples in a review response do not invalidate the receipt\n'

printf '%s\n' '{"body":"token=\"fixture-hidden-a\""' > "$TEST_TMP/truncated.json"
if FAKE_VIEW_FILE="$TEST_TMP/truncated.json" bash "$collector" OWNER/REPO#1 -o "$TEST_TMP/bad" >"$collect_out" 2>"$collect_err"; then exit 1; fi
[[ ! -e "$TEST_TMP/bad/manifest.txt" && ! -e "$TEST_TMP/bad/pr-view.json" ]]
assert_not_contains "$collect_err" 'fixture-hidden'
: > "$FAKE_GH_LOG"
if FAKE_RECEIPT_FILE="$TEST_TMP/truncated.json" bash "$poster" OWNER/REPO#1 "$body" "${revisions[@]}" >"$post_out" 2>"$post_err"; then exit 1; fi
assert_not_contains "$post_err" 'fixture-hidden'
assert_contains "$post_err" 'Check GitHub before retrying'
[[ "$(grep -c -- '--method POST' "$FAKE_GH_LOG")" -eq 1 ]]
printf 'ok 21 - malformed JSON discards the collection and never triggers an automatic retry\n'

mkdir "$TEST_TMP/offline"
for tool in bash dirname sed tr; do ln -s "$(command -v "$tool")" "$TEST_TMP/offline/$tool"; done
: > "$FAKE_GH_LOG"
PATH="$TEST_TMP/offline" bash "$poster" OWNER/REPO#1 "$body" --dry-run >"$post_out" 2>"$post_err"
assert_contains "$post_out" 'review was not posted'
assert_contains "$post_out" 'repos/OWNER/REPO/pulls/1/reviews'
assert_not_contains "$post_out" 'review body'
[[ ! -s "$FAKE_GH_LOG" ]]
printf 'ok 22 - command-only preview works without gh or Python\n'
printf 'All github-pr-review redaction and revision tests passed\n'
