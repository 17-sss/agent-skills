#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$SCRIPT_DIR/redaction.sh"

usage() {
  cat <<'USAGE'
Usage:
  collect_pr_context.sh [PR_REF] [--repo OWNER/REPO] [--output-dir DIR]

PR_REF may be:
  https://github.com/owner/repo/pull/123
  owner/repo#123
  123
  branch-name
  omitted, to use the current branch PR

Requires gh and Python 3. Use a fresh or empty output directory. Only a successful
run with a manifest has a verified start and end revision.
USAGE
}

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

warn() {
  printf 'warning: %s\n' "$*" >&2
}

prepare_output_dir() {
  local tmp_parent
  umask 077
  if [[ -z "$OUTPUT_DIR" ]]; then
    tmp_parent=${TMPDIR:-/tmp}
    OUTPUT_DIR=$(mktemp -d "$tmp_parent/github-pr-review.XXXXXXXX") \
      || die "failed to create private output directory"
  else
    [[ ! -L "$OUTPUT_DIR" ]] || die "output directory must not be a symlink: $OUTPUT_DIR"
    mkdir -p -m 700 -- "$OUTPUT_DIR"
    python3 -I -c 'import os, sys
with os.scandir(sys.argv[1]) as entries:
    if any(entries):
        sys.exit("error: output directory must be empty")' "$OUTPUT_DIR"
    chmod 700 -- "$OUTPUT_DIR"
  fi
}

classify_error() {
  local err_file=$1
  local message
  message=$(tr '\n' ' ' < "$err_file")

  case "$message" in
    *SAML*|*SSO*|*"single sign-on"*|*"organization has enabled or enforced SAML"*)
      warn "GitHub org SSO/SAML authorization may be required for this account."
      ;;
    *"Bad credentials"*|*"HTTP 401"*|*"not logged in"*|*"authentication required"*)
      warn "GitHub authentication failed. Run 'gh auth login' or refresh the token."
      ;;
    *"HTTP 403"*|*"Resource not accessible"*|*"insufficient"*|*"requires authentication"*)
      warn "GitHub access was forbidden. The account may lack repo access or required scopes."
      ;;
    *"HTTP 404"*|*"Could not resolve to a Repository"*|*"Not Found"*)
      warn "GitHub returned not found. For private repos this can mean missing repo access, SSO authorization, or a wrong repo/PR."
      ;;
    *)
      warn "GitHub command failed. Inspect the saved stderr file for details."
      ;;
  esac
}

require_gh() {
  command -v gh >/dev/null 2>&1 || die "GitHub CLI 'gh' is required."
}

source "$SCRIPT_DIR/pr_ref.sh"

run_capture() {
  local label=$1
  local out_file=$2
  local err_file=$3
  shift 3

  printf 'collecting %s...\n' "$label"
  if ! capture_command "$out_file" "$err_file" "$@"; then
    classify_error "$err_file"
    cp -- "$err_file" "$DESTINATION/"
    printf 'failed command: %s (arguments withheld)\n' "$label"
    return 1
  fi
}

PR_REF=""
REPO=""
OUTPUT_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    -R|--repo)
      [[ $# -ge 2 ]] || die "--repo requires OWNER/REPO"
      set_review_repo "$2"
      shift 2
      ;;
    --output-dir|-o)
      [[ $# -ge 2 ]] || die "--output-dir requires a directory"
      OUTPUT_DIR=$2
      shift 2
      ;;
    -*)
      die "unknown option: $1"
      ;;
    *)
      [[ -z "$PR_REF" ]] || die "only one PR_REF is supported"
      PR_REF=$1
      shift
      ;;
  esac
done

require_gh
command -v python3 >/dev/null 2>&1 || die "Python 3 is required to verify PR revisions."

if [[ -n "$PR_REF" ]]; then
  parse_pr_ref "$PR_REF" collect
fi

pr_args=()
if [[ -n "$PR_REF" ]]; then
  pr_args+=("$PR_REF")
fi
if [[ -n "$REPO" ]]; then
  pr_args+=("--repo" "$REPO")
fi

prepare_output_dir
DESTINATION=$OUTPUT_DIR
OUTPUT_DIR=$(mktemp -d "$DESTINATION/.collect.XXXXXX")
REDACTION_TEMP_DIRS+=("$OUTPUT_DIR")

auth_file="$OUTPUT_DIR/auth.txt"
if gh auth status --active --hostname github.com >/dev/null 2>&1; then
  capture_command "$OUTPUT_DIR/account.tmp" "$OUTPUT_DIR/account.err" gh api user --hostname github.com --jq .login || true
  account=$(cat "$OUTPUT_DIR/account.tmp" 2>/dev/null || true)
  rm -f "$OUTPUT_DIR/account.tmp" "$OUTPUT_DIR/account.err"
  if [[ -n "$account" ]]; then
    printf 'authenticated_account=%s\n' "$account" > "$auth_file"
    printf 'GitHub auth: authenticated as @%s\n' "$account"
  else
    printf 'authenticated_account=unknown\n' > "$auth_file"
    warn "GitHub auth exists, but the account login could not be read."
  fi
else
  printf 'authenticated_account=\nstatus=not-authenticated\n' > "$auth_file"
  warn "GitHub CLI is not authenticated. Public PR reads may work, but posting reviews and private repos require 'gh auth login'."
fi

target_fields="number,url,baseRefName,baseRefOid,headRefOid"
view_fields="$target_fields,title,body,state,isDraft,author,labels,headRefName,additions,deletions,changedFiles,files,commits,reviews,reviewRequests,reviewDecision,statusCheckRollup"

run_capture "PR metadata JSON" "$OUTPUT_DIR/pr-view.json" "$OUTPUT_DIR/pr-view.err" --json \
  gh pr view "${pr_args[@]}" --json "$view_fields"
target=$(python3 -I "$SCRIPT_DIR/review_target.py" <"$OUTPUT_DIR/pr-view.json")
IFS=$'\t' read -r resolved_repo number head_sha base_sha base_ref <<<"$target"
if [[ "$PR_REF" =~ ^[0-9]+$ && "$number" != "$PR_REF" ]]; then
  die "resolved PR number does not match the requested PR"
fi
set_review_repo "$resolved_repo"
PR_REF=$number
resolved_url="https://github.com/$REPO/pull/$PR_REF"
pr_args=("$resolved_url")

run_capture "PR metadata text" "$OUTPUT_DIR/pr-view.txt" "$OUTPUT_DIR/pr-view-text.err" \
  gh pr view "${pr_args[@]}"

run_capture "changed files" "$OUTPUT_DIR/pr-files.txt" "$OUTPUT_DIR/pr-files.err" \
  gh pr diff "${pr_args[@]}" --name-only

run_capture "diff patch" "$OUTPUT_DIR/pr-diff.patch" "$OUTPUT_DIR/pr-diff.err" --patch \
  gh pr diff "${pr_args[@]}"

if ! capture_command "$OUTPUT_DIR/pr-checks.txt" "$OUTPUT_DIR/pr-checks.err" gh pr checks "${pr_args[@]}"; then
  warn "PR checks were unavailable or failed; continuing with saved stderr."
fi

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  capture_command "$OUTPUT_DIR/local-repo-root.txt" "$OUTPUT_DIR/.capture.err" git rev-parse --show-toplevel || true
  capture_command "$OUTPUT_DIR/local-git-status.txt" "$OUTPUT_DIR/.capture.err" git --no-optional-locks status --short || true
  rm -f "$OUTPUT_DIR/.capture.err"
fi

run_capture "PR revision recheck" "$OUTPUT_DIR/target.tmp" "$OUTPUT_DIR/target.err" --json \
  gh pr view "$resolved_url" --json "$target_fields"
current=$(python3 -I "$SCRIPT_DIR/review_target.py" <"$OUTPUT_DIR/target.tmp")
[[ "$current" == "$target" ]] || die "PR target, head or base changed during collection. Discard and recollect."
rm -f "$OUTPUT_DIR/target.tmp" "$OUTPUT_DIR/target.err"
{
  printf 'output_dir=%s\n' "$DESTINATION"
  printf 'repo=%s\n' "$REPO"
  printf 'pr_ref=%s\n' "$PR_REF"
  printf 'url=%s\n' "$resolved_url"
  printf 'head_sha=%s\nbase_sha=%s\nbase_ref=%s\n' "$head_sha" "$base_sha" "$base_ref"
  printf 'created_at=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$OUTPUT_DIR/.manifest"

mv -- "$OUTPUT_DIR"/* "$DESTINATION/"
mv -- "$OUTPUT_DIR/.manifest" "$DESTINATION/manifest.txt"
printf 'Context written to %s\n' "$DESTINATION"
