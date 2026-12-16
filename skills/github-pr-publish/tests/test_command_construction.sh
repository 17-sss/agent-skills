#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
SCRIPT="$SKILL_DIR/scripts/create_pr.sh"
COLLECT_SCRIPT="$SKILL_DIR/scripts/collect_publish_context.sh"
FAKE_BIN="$SKILL_DIR/tests/fake-bin"
TMPDIR=${TMPDIR:-/tmp}
TEST_TMP=$(mktemp -d "$TMPDIR/github-pr-publish-tests.XXXXXX")
trap 'rm -rf "$TEST_TMP"' EXIT

export PATH="$FAKE_BIN:$PATH"
export FAKE_GH_LOG="$TEST_TMP/gh.log"
export FAKE_GIT_LOG="$TEST_TMP/git.log"
export FAKE_SSH_LOG="$TEST_TMP/ssh.log"
export FAKE_HARNESS_DIR="$TEST_TMP"
export TMPDIR="$TEST_TMP"
export FAKE_REPO="OWNER/REPO"
export FAKE_REMOTE_URL="git@github.com:OWNER/REPO.git"
export FAKE_BRANCH="feature-branch"
export FAKE_BASE="main"
export FAKE_ACCOUNT="octocat"
export FAKE_PR_URL="https://github.com/OWNER/REPO/pull/123"

pass_count=0
fail() { printf 'not ok - %s\n' "$*" >&2; exit 1; }
pass() { pass_count=$((pass_count + 1)); printf 'ok %d - %s\n' "$pass_count" "$*"; }
reset_logs() { : >"$FAKE_GH_LOG"; : >"$FAKE_GIT_LOG"; : >"$FAKE_SSH_LOG"; unset FAKE_DETACHED FAKE_REMOTE_HAS_HEAD FAKE_AUTH_FAIL FAKE_INACTIVE_AUTH_FAIL FAKE_ALLOW_PUSH FAKE_REMOTE_URL FAKE_API_FAIL FAKE_CREATE_404 FAKE_API_INPUT_COPY FAKE_SSH_ALIAS FAKE_SSH_HOSTNAME FAKE_HEAD_SHA FAKE_REMOTE_HEAD_SHA FAKE_GITHUB_HEAD_SHA FAKE_GITHUB_HEAD_MISSING; export FAKE_REMOTE_URL="git@github.com:OWNER/REPO.git"; export FAKE_REMOTE_HAS_HEAD=1; }
run_ok() { local out=$1; shift; "$SCRIPT" "$@" >"$out" 2>"$out.err"; }
run_fail() { local out=$1; shift; if "$SCRIPT" "$@" >"$out" 2>"$out.err"; then cat "$out" "$out.err" >&2; fail "expected failure: $*"; fi; }
assert_contains() { grep -F -- "$2" "$1" >/dev/null || { cat "$1" >&2; fail "expected '$2' in $1"; }; }
assert_not_contains() { ! grep -F -- "$2" "$1" >/dev/null || { cat "$1" >&2; fail "unexpected '$2' in $1"; }; }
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

body="$TEST_TMP/body.md"
printf 'Summary\n\nTests: fake\n' >"$body"

reset_logs
out="$TEST_TMP/fake-log-escape.out"
if FAKE_GH_LOG="$TEST_TMP/../outside-gh.log" "$FAKE_BIN/gh" auth status >"$out" 2>"$out.err"; then
  cat "$out" "$out.err" >&2
  fail "expected fake gh to reject log path outside harness"
fi
assert_contains "$out.err" 'FAKE_GH_LOG must stay under FAKE_HARNESS_DIR'
pass 'fake gh refuses log paths outside the test harness'

reset_logs
out="$TEST_TMP/preview.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body"
assert_contains "$out" 'preview: no remote mutation performed'
assert_contains "$out" '--head feature-branch'
assert_not_contains "$FAKE_GH_LOG" 'pr create'
assert_not_contains "$out" '--attach'
assert_not_contains "$FAKE_GIT_LOG" 'push'
pass 'preview performs no mutation and renders explicit head'

reset_logs
out="$TEST_TMP/quoted-preview.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch \
  --title 'Sample GH_TOKEN="fixture-hidden-a"' \
  --body $'PAT = \'fixture-hidden-b with spaces\' token="fixture-hidden-c"\nGH_TOKEN="fixture-hidden-d\nfixture-hidden-e" tail\nPAT="fixture-hidden-f\\'
assert_not_contains "$out" 'fixture-hidden'
assert_contains "$out" 'REDACTED'
assert_contains "$out" 'tail'
assert_not_contains "$FAKE_GH_LOG" 'pr create'
assert_not_contains "$FAKE_GIT_LOG" 'push'
pass 'preview redacts quoted assignments without publishing'

mkdir "$TEST_TMP/shell-only"
for tool in bash dirname sed tr awk grep; do ln -s "$(command -v "$tool")" "$TEST_TMP/shell-only/$tool"; done
PATH="$FAKE_BIN:$TEST_TMP/shell-only" run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch \
  --title 'Sample GH_TOKEN="fixture-hidden-a"' --body $'token="fixture-hidden-b\nfixture-hidden-c" tail'
assert_not_contains "$out" 'fixture-hidden'
assert_contains "$out" 'tail'
assert_contains "$out" 'preview: no remote mutation performed'
assert_not_contains "$FAKE_GH_LOG" 'pr create'
assert_not_contains "$FAKE_GIT_LOG" 'push'
pass 'shell-only preview masks multiline assignments without Python'

for preview_path in "$PATH" "$FAKE_BIN:$TEST_TMP/shell-only"; do
  PATH="$preview_path" run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch \
    --title 'compat=true' --body $'GITHUB_TOKEN: fixture-hidden-yaml\n{"token":"fixture-hidden-json","Authorization":"Bearer fixture-hidden-auth"}\ntoken == null'
  assert_not_contains "$out" 'fixture-hidden'
  assert_contains "$out" 'compat=true'
  assert_contains "$out" 'token == null'
  for example in 'curl --data "{\"token\":\"fixture-hidden-nested\"}"' \
      $'GITHUB_TOKEN: |\n  fixture-hidden-block\nnext: keep' \
      $'```diff\n token="start\n-fixture-hidden-old"\n+fixture-hidden-new"\n```'; do
    PATH="$preview_path" run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch \
      --title 'preserve' --body "$example"
    assert_not_contains "$out" 'fixture-hidden'
    assert_contains "$out" 'preserve'
  done
done
pass 'previews mask settings while preserving comparisons and unrelated names'

for preview_path in "$PATH" "$FAKE_BIN:$TEST_TMP/shell-only"; do
  PATH="$preview_path" run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch \
    --title 'compat=true COMPAT=true expat=keep' \
    --body $'azureDevOpsPat=fixture-hidden-a customPAT="fixture-hidden-b with spaces"\nGitHubPat: fixture-hidden-c\ncustomPAT == null'
  assert_not_contains "$out" 'fixture-hidden'
  assert_not_contains "$out.err" 'fixture-hidden'
  assert_contains "$out" 'compat=true'
  assert_contains "$out" 'COMPAT=true'
  assert_contains "$out" 'expat=keep'
  assert_contains "$out" 'customPAT == null'
  PATH="$preview_path" bash -c 'source "$1"; sanitize_stream --json' _ \
      "$SKILL_DIR/scripts/redaction.sh" >"$TEST_TMP/pat.json" <<'JSON'
{"extra":{"azureDevOpsPat":"fixture-hidden-d","customPAT":"fixture-hidden-e","compat":true,"COMPAT":"keep"},
 "config":{"deploy-pat":"fixture-hidden-h","ci.PAT":"fixture-hidden-i","build_PAT":"fixture-hidden-j"},
 "title":"customPAT=\"fixture-hidden-f\"","body":"{\"GitHubPat\":\"fixture-hidden-g\"}",
 "safe":"compat=true customPAT == null"}
JSON
  assert_not_contains "$TEST_TMP/pat.json" 'fixture-hidden'
  python3 - "$TEST_TMP/pat.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    data = json.load(f)
assert data["extra"] == {"azureDevOpsPat":"[REDACTED]", "customPAT":"[REDACTED]", "compat":True, "COMPAT":"keep"}
assert data["config"] == dict.fromkeys(("deploy-pat", "ci.PAT", "build_PAT"), "[REDACTED]")
assert "[REDACTED]" in data["title"] and "[REDACTED]" in data["body"]
assert data["safe"] == "compat=true customPAT == null"
PY
done
assert_not_contains "$FAKE_GH_LOG" 'pr create'
assert_not_contains "$FAKE_GIT_LOG" 'push'
pass 'previews and JSON mask camel-case and delimited PAT settings with or without Python'

reset_logs
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch \
  --title 'compat=true' --body 'customPAT=fixture-hidden-example' --yes
assert_not_contains "$out" 'fixture-hidden'
assert_not_contains "$out.err" 'fixture-hidden'
assert_contains "$FAKE_GH_LOG" '--title compat=true --body customPAT=fixture-hidden-example'
assert_not_contains "$FAKE_GIT_LOG" 'push'
pass 'preview filtering does not rewrite the original content passed to fake gh'
reset_logs

PATH="$TEST_TMP/shell-only" bash -c 'source "$1"; sanitize_stream --json' _ \
    "$SKILL_DIR/scripts/redaction.sh" >"$TEST_TMP/shell.json" <<'JSON'
[{"title":"Headers {\"Authorization\":\"Bearer fixture-hidden-title\"}","number":1},
 {"title":"curl --header \"Authorization: Bearer \\\"fixture-hidden-header\\\"\"","number":2},
 {"title":"PAT=\"fixture-hidden-open","number":3},{"title":"unchanged token == null","number":4}]
JSON
assert_not_contains "$TEST_TMP/shell.json" 'fixture-hidden'
assert_contains "$TEST_TMP/shell.json" 'unchanged token == null'
python3 -m json.tool "$TEST_TMP/shell.json" >/dev/null
pass 'shell-only capture preserves valid JSON with nested or truncated examples'

PATH="$FAKE_BIN:$TEST_TMP/shell-only" run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch \
  --title 'REST' --body 'sample' --use-rest --push --remote origin --yes
assert_contains "$out.err" 'Python 3 is required for REST creation'
assert_not_contains "$FAKE_GIT_LOG" 'push'
assert_not_contains "$FAKE_GH_LOG" '--method POST'
pass 'REST creation without Python stops before a requested push'

media_dir="$TEST_TMP/mobile checkout"
mkdir "$media_dir"
before="$media_dir/before.png"
after="$media_dir/after.png"
printf 'fake before\n' >"$before"
printf 'fake after\n' >"$after"
comparison="$media_dir/pr.md"
cat >"$comparison" <<'EOF'
| AS-IS | TO-BE |
| --- | --- |
| ![Clipped button](before.png) | ![Visible button](after.png) |
EOF
visual_pr=(--repo OWNER/REPO --base main --head OWNER:feature-branch --title Checkout --body-file "$comparison")
media_args=(--attach "$before" --attach "$after")
printf -v expected_media '%q %q %q %q' "${media_args[@]}"

reset_logs
out="$TEST_TMP/visual-preview.out"
run_ok "$out" "${visual_pr[@]}" "${media_args[@]}" --push --remote origin --yes --preview
assert_contains "$out" "$expected_media"
assert_contains "$out" 'preview: no remote mutation performed'
assert_not_contains "$FAKE_GH_LOG" 'gh pr create'
assert_not_contains "$FAKE_GH_LOG" '--attach'
assert_not_contains "$FAKE_GIT_LOG" 'push'
pass 'comparison preview shows ordered files without uploading or pushing'

reset_logs
out="$TEST_TMP/visual-create.out"
run_ok "$out" "${visual_pr[@]}" "${media_args[@]}" --yes
assert_contains "$FAKE_GH_LOG" "gh pr create --repo OWNER/REPO --base main --head feature-branch --title Checkout --body-file $(printf '%q' "$comparison") $expected_media"
assert_contains "$FAKE_GH_LOG" 'gh pr view'
assert_not_contains "$FAKE_GIT_LOG" 'push'
pass 'explicit creation passes each local file as a separate CLI argument in order'

assert_blocked_attachment() {
  local error=$1 output="$TEST_TMP/blocked-attachment.out"
  shift
  reset_logs
  run_fail "$output" --repo OWNER/REPO --base main --title Checkout --push --remote origin --yes "$@"
  assert_contains "$output.err" "$error"
  assert_not_contains "$FAKE_GIT_LOG" 'push'
  assert_not_contains "$FAKE_GH_LOG" 'gh pr create'
  assert_not_contains "$FAKE_GH_LOG" '--method POST'
}

ln -s "$before" "$media_dir/link.png"
: >"$media_dir/empty.png"
for invalid in missing.png link.png empty.png; do
  assert_blocked_attachment 'regular file' --body-file "$comparison" --attach "$before" --attach "$media_dir/$invalid"
done
assert_blocked_attachment 'duplicate attachment' --body-file "$comparison" --attach "$before" --attach "$media_dir/./before.png"
assert_blocked_attachment 'without #' --body-file "$comparison" --attach "$before#misleading.png"
assert_blocked_attachment 'image or video extension' --body-file "$comparison" --attach "$comparison"
pass 'missing, linked, empty, duplicate, ambiguous and non-media files stop before any push'

assert_blocked_attachment 'requires --body' --fill "${media_args[@]}"
assert_blocked_attachment 'one explicit body' --body-file "$comparison" --body 'second body' "${media_args[@]}"
for mode in --use-rest --web; do
  assert_blocked_attachment 'cannot be combined' --body-file "$comparison" "${media_args[@]}" "$mode"
done
pass 'attachments require an explicit body and cannot fall through to REST or browser creation'

reset_logs
out="$TEST_TMP/visual-unsupported.out"
FAKE_NO_ATTACH=1 run_ok "$out" "${visual_pr[@]}" "${media_args[@]}"
assert_contains "$out.err" 'does not advertise'
assert_contains "$out" 'preview: no remote mutation performed'
FAKE_NO_ATTACH=1 assert_blocked_attachment 'does not advertise' --body-file "$comparison" "${media_args[@]}"
pass 'an older CLI still previews but blocks execution before a guarded push'

reset_logs
hosted="$TEST_TMP/hosted.md"
sed 's|](|](https://example.invalid/|g' "$comparison" >"$hosted"
payload_copy="$TEST_TMP/hosted.json"
FAKE_NO_ATTACH=1 FAKE_API_INPUT_COPY="$payload_copy" run_ok "$TEST_TMP/hosted.out" \
  --repo OWNER/REPO --base main --head OWNER:feature-branch --title Checkout --body-file "$hosted" --use-rest --yes
assert_not_contains "$FAKE_GH_LOG" 'help pr create'
assert_not_contains "$FAKE_GH_LOG" '--attach'
python3 - "$payload_copy" "$hosted" <<'PY'
import json, sys
from pathlib import Path

payload, markdown = (Path(name).read_text(encoding="utf-8") for name in sys.argv[1:])
if json.loads(payload)["body"] != markdown.rstrip("\n"):
    raise SystemExit("comparison table changed in REST payload")
PY
pass 'hosted comparison links pass unchanged through REST without the attachment feature'

reset_logs
out="$TEST_TMP/partial-upload.out"
FAKE_PARTIAL_UPLOAD=1 run_fail "$out" "${visual_pr[@]}" "${media_args[@]}" --yes
assert_contains "$out.err" "$FAKE_PR_URL"
assert_contains "$out.err" 'before retrying'
assert_not_contains "$out.err" 'redaction-test-value'
assert_not_contains "$out" 'Pull request created'
[[ $(grep -c '^gh pr create ' "$FAKE_GH_LOG") == 1 ]] || fail 'partial upload retried creation'
assert_not_contains "$FAKE_GH_LOG" '--method POST'
pass 'partial upload reports the existing PR URL without retrying or exposing credentials'

out="$TEST_TMP/secret-preview.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body 'Authorization: Bearer fake-preview-secret'
assert_not_contains "$out" 'fake-preview-secret'
assert_contains "$out" 'REDACTED'
pass 'preview redacts credential text before shell-quoting arguments'

reset_logs
export FAKE_REMOTE_URL='https://github.com/OWNER/REPO.git'
out="$TEST_TMP/https-preview.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body"
assert_contains "$out" 'preview: no remote mutation performed'
assert_not_contains "$FAKE_SSH_LOG" 'ssh -G'
pass 'https github remote is accepted without ssh alias lookup'

reset_logs
export FAKE_REMOTE_URL='git@github.com-17-sss:OWNER/REPO'
out="$TEST_TMP/ssh-alias-create.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$FAKE_SSH_LOG" 'ssh -G github.com-17-sss'
assert_contains "$FAKE_GH_LOG" 'pr create'
assert_contains "$FAKE_GH_LOG" '--head feature-branch'
pass 'scp-style ssh alias resolving to github.com is accepted for create'

reset_logs
export FAKE_REMOTE_URL='git@unknown-alias:OWNER/REPO.git'
out="$TEST_TMP/explicit-head-fallback.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$out.err" 'using explicit --repo/--head fallback'
assert_contains "$FAKE_GIT_LOG" 'ls-remote --exit-code origin refs/heads/feature-branch'
assert_contains "$FAKE_GIT_LOG" 'rev-parse HEAD'
assert_contains "$FAKE_GH_LOG" 'api repos/OWNER/REPO/git/ref/heads/feature-branch --jq .object.sha'
assert_contains "$FAKE_GH_LOG" 'pr create'
pass 'explicit head fallback verifies remote/local/GitHub head before create'

reset_logs
out="$TEST_TMP/missing-head.out"
run_fail "$out" --repo OWNER/REPO --base main --head feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$out.err" '--head must include owner namespace'
pass 'missing owner namespace in --head is rejected'

reset_logs
out="$TEST_TMP/missing-content.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --yes
assert_contains "$out.err" 'PR creation requires --body'
pass 'missing body/fill source is rejected'

reset_logs
template="$TEST_TMP/template.md"
printf 'Template body\n' >"$template"
out="$TEST_TMP/template-alone.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --template "$template" --yes
assert_contains "$out.err" '--template requires --title'
pass 'template alone is rejected'

reset_logs
out="$TEST_TMP/web-preview.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --web
assert_contains "$out" '--web'
assert_not_contains "$FAKE_GH_LOG" 'pr create'
pass 'web without yes remains preview-only'

reset_logs
export FAKE_AUTH_FAIL=1
out="$TEST_TMP/auth-fail.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$out.err" "Run 'gh auth login'"
pass 'auth failure is classified without token output'

reset_logs
export FAKE_INACTIVE_AUTH_FAIL=1
out="$TEST_TMP/inactive-auth-fail.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$FAKE_GH_LOG" 'auth status --active --hostname github.com'
assert_contains "$FAKE_GH_LOG" 'pr create'
pass 'inactive account failures do not block the active GitHub identity'

reset_logs
export FAKE_DETACHED=1
out="$TEST_TMP/detached.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$out.err" 'detached HEAD is not allowed'
pass 'detached HEAD is rejected'

reset_logs
export FAKE_BRANCH=main
out="$TEST_TMP/default-branch.out"
run_fail "$out" --repo OWNER/REPO --base main --title 'Add feature' --body-file "$body" --push --remote origin --yes
assert_contains "$out.err" "refusing to push base branch"
export FAKE_BRANCH=feature-branch
pass 'base/default branch push is rejected'

reset_logs
export FAKE_REMOTE_URL="git@github.com:FORK/REPO.git"
out="$TEST_TMP/fork.out"
run_fail "$out" --repo OWNER/REPO --base main --title 'Add feature' --body-file "$body" --push --remote origin --yes
assert_contains "$out.err" 'fork remotes are not supported'
pass 'fork/wrong remote is rejected'

reset_logs
export FAKE_REMOTE_URL='git@unknown-alias:OWNER/REPO.git'
export FAKE_REMOTE_HAS_HEAD=0
export FAKE_ALLOW_PUSH=1
out="$TEST_TMP/unknown-alias-push.out"
run_fail "$out" --repo OWNER/REPO --base main --title 'Add feature' --body-file "$body" --push --remote origin --yes
assert_contains "$out.err" 'refusing to treat it as a GitHub remote'
assert_not_contains "$FAKE_GIT_LOG" 'push origin'
pass 'unknown ssh alias is rejected for guarded push'

reset_logs
out="$TEST_TMP/force.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" -f --yes
assert_contains "$out.err" 'force-like push options are not supported'
pass 'force-like option is rejected'

reset_logs
export FAKE_REMOTE_HAS_HEAD=0
out="$TEST_TMP/no-remote-head.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$out.err" 'remote head'
pass 'create without remote head or push is rejected'

reset_logs
export FAKE_REMOTE_HAS_HEAD=0
export FAKE_ALLOW_PUSH=1
out="$TEST_TMP/push-create.out"
run_ok "$out" --repo OWNER/REPO --base main --title 'Add feature' --body-file "$body" --push --remote origin --yes
assert_contains "$FAKE_GIT_LOG" 'push origin HEAD:feature-branch'
assert_contains "$FAKE_GH_LOG" 'pr create'
assert_contains "$FAKE_GH_LOG" '--head feature-branch'
pass 'guarded push creates with explicit derived head'

reset_logs
export FAKE_REMOTE_URL='ssh://git@github.com-17-sss/OWNER/REPO.git'
export FAKE_REMOTE_HAS_HEAD=0
export FAKE_ALLOW_PUSH=1
out="$TEST_TMP/ssh-url-alias-push-create.out"
run_ok "$out" --repo OWNER/REPO --base main --title 'Add feature' --body-file "$body" --push --remote origin --yes
assert_contains "$FAKE_SSH_LOG" 'ssh -G github.com-17-sss'
assert_contains "$FAKE_GIT_LOG" 'push origin HEAD:feature-branch'
assert_contains "$FAKE_GH_LOG" '--head feature-branch'
pass 'ssh-url alias resolving to github.com is accepted for guarded push'

reset_logs
out="$TEST_TMP/rest-fill-only.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --fill --use-rest --yes
assert_contains "$out.err" 'REST fallback requires explicit --title'
assert_not_contains "$FAKE_GH_LOG" 'api -i repos/OWNER/REPO/pulls --method POST'
pass 'REST fallback rejects fill-only before mutating POST'

reset_logs
export FAKE_REMOTE_HAS_HEAD=0
export FAKE_ALLOW_PUSH=1
out="$TEST_TMP/rest-fill-push.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --fill --use-rest --push --remote origin --yes
assert_contains "$out.err" 'REST fallback requires explicit --title'
assert_not_contains "$FAKE_GIT_LOG" 'push'
assert_not_contains "$FAKE_GH_LOG" 'api -i repos/OWNER/REPO/pulls --method POST'
pass 'REST fallback validates title before guarded push or POST'

reset_logs
export FAKE_REMOTE_HAS_HEAD=0
out="$TEST_TMP/rest-fill-before-remote.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --fill --use-rest --yes
assert_contains "$out.err" 'REST fallback requires explicit --title'
assert_not_contains "$FAKE_GIT_LOG" 'ls-remote'
pass 'REST fallback validates title before remote-head proof'

reset_logs
out="$TEST_TMP/rest.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --use-rest --yes
assert_contains "$FAKE_GH_LOG" 'api -i repos/OWNER/REPO/pulls --method POST'
assert_contains "$out" 'Pull request created'
pass 'REST fallback posts after remote-head proof and reports URL'

reset_logs
template_body="$TEST_TMP/template-body.md"
payload_copy="$TEST_TMP/rest-template-payload.json"
printf '## Summary\n\nTemplate body content\n' >"$template_body"
export FAKE_API_INPUT_COPY="$payload_copy"
out="$TEST_TMP/rest-template.out"
run_ok "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --template "$template_body" --use-rest --yes
python3 - "$payload_copy" <<'PY'
import json, sys
with open(sys.argv[1], encoding='utf-8') as f:
    payload = json.load(f)
if payload.get("body") != "## Summary\n\nTemplate body content":
    raise SystemExit(f"unexpected body: {payload.get('body')!r}")
PY
pass 'REST fallback sends template content as PR body'

reset_logs
export FAKE_CREATE_404=1
out="$TEST_TMP/private-404.out"
run_fail "$out" --repo OWNER/REPO --base main --head OWNER:feature-branch --title 'Add feature' --body-file "$body" --yes
assert_contains "$out.err" 'private repos this can mean missing access'
assert_not_contains "$out.err" 'redaction-test-value'
assert_not_contains "$out.err" 'Authorization: token='
assert_contains "$out.err" '[REDACTED]'
pass 'private 404 is classified and sensitive auth output is redacted'

reset_logs
export FAKE_REMOTE_URL='https://x-access-token:super-secret-token@github.com/OWNER/REPO.git'
collect_dir="$TEST_TMP/collect"
mkdir -p "$collect_dir"
chmod 755 "$collect_dir"
bash "$COLLECT_SCRIPT" --repo OWNER/REPO --output-dir "$collect_dir" >"$TEST_TMP/collect.out" 2>"$TEST_TMP/collect.err"
assert_not_contains "$collect_dir/remotes.txt" 'super-secret-token'
assert_not_contains "$collect_dir/remotes.txt" 'x-access-token:'
assert_contains "$collect_dir/remotes.txt" '[REDACTED]'
assert_private_tree "$collect_dir"
pass 'publish context collector redacts credentialed remote URLs with private permissions'
assert_not_contains "$collect_dir/existing-prs.json" 'fixture-hidden'
python3 - "$collect_dir/existing-prs.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as handle:
    assert json.load(handle) == [{"title": "Example token=[REDACTED] end", "number": 123}]
PY
pass 'existing PR titles with encoded quotes stay valid JSON'

cat >"$TEST_TMP/emit-credentials.sh" <<'EOF'
printf '%s\n' '{"message":"aUtHoRiZaTiOn :  bAsIc   fake-json-secret","quoted":"Authorization: Basic \"fake-json-quoted-secret\"","body":"GITHUB_TOKEN=\"fake-json-value\"","ok":true}'
printf '%s\n' 'Authorization: Bearer fake-bearer-secret' 'AUTHORIZATION: token fake-token-secret' 'Authorization: Bearer "fake-double-secret"' "Authorization: Basic 'fake-single-secret'" 'GITHUB_TOKEN=fake-env-secret' 'https://x-access-token:fake-url-secret@github.com/OWNER/REPO' 'http://user:fake-http-secret@github.com/OWNER/REPO' 'ghp_fakeprefixsecret' >&2
exit 17
EOF
safe_out="$TEST_TMP/safe.json"
safe_err="$TEST_TMP/safe.err"
if bash -c 'source "$1"; capture_command "$2" "$3" bash "$4"' _ "$SKILL_DIR/scripts/redaction.sh" "$safe_out" "$safe_err" "$TEST_TMP/emit-credentials.sh"; then
  fail 'capture must preserve command failure'
else
  [[ $? -eq 17 ]] || fail 'capture changed command failure code'
fi
for secret in fake-json-secret fake-json-quoted-secret fake-json-value fake-bearer-secret fake-token-secret fake-double-secret fake-single-secret fake-env-secret fake-url-secret fake-http-secret fakeprefixsecret; do
  assert_not_contains "$safe_out" "$secret"
  assert_not_contains "$safe_err" "$secret"
done
python3 -m json.tool "$safe_out" >/dev/null
assert_contains "$safe_err" '[REDACTED]'
assert_contains "$safe_err" 'http://[REDACTED]@github.com/OWNER/REPO'
pass 'capture redacts mixed headers and preserves JSON and exit status'

mkdir "$TEST_TMP/fail-bin"
printf '#!/usr/bin/env bash\nexit 31\n' >"$TEST_TMP/fail-bin/python3"
chmod +x "$TEST_TMP/fail-bin/python3"
if PATH="$TEST_TMP/fail-bin:$PATH" bash -c 'source "$1"; capture_command "$2" "$3" bash "$4"' _ "$SKILL_DIR/scripts/redaction.sh" "$TEST_TMP/failed.out" "$TEST_TMP/failed.err" "$TEST_TMP/emit-credentials.sh" >"$TEST_TMP/failed.log" 2>&1; then
  fail 'failed redaction must stop capture'
else
  [[ $? -eq 125 ]] || fail 'unexpected redaction failure code'
fi
[[ ! -e "$TEST_TMP/failed.out" && ! -e "$TEST_TMP/failed.err" ]] || fail 'failed redaction left output files'
assert_not_contains "$TEST_TMP/failed.log" fake-bearer-secret
pass 'failed redaction leaves no raw output'

printf 'All %d github-pr-publish tests passed\n' "$pass_count"
