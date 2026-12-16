#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$SCRIPT_DIR/redaction.sh"

usage() {
  cat <<'USAGE'
Usage:
  post_review.sh PR_REF REVIEW_BODY_FILE [--repo OWNER/REPO] --commit-sha SHA --base-sha SHA --base-ref NAME [--comment|--approve|--request-changes] [--dry-run]

Use the reviewed github.com PR URL, owner/repo#123, or a number with --repo.
Default event is --comment. Approval and request-changes require explicit flags.
Posting requires gh, Python 3, and the reviewed head SHA, base SHA and base branch.
Only --dry-run also accepts a branch or local number and optional head-only check.
USAGE
}

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

warn() {
  printf 'warning: %s\n' "$*" >&2
}

print_sanitized_error_file() {
  cat "$1" >&2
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
      warn "GitHub review posting failed. Inspect stderr for details."
      ;;
  esac
}

require_gh() {
  command -v gh >/dev/null 2>&1 || die "GitHub CLI 'gh' is required."
}

source "$SCRIPT_DIR/pr_ref.sh"

print_command() {
  # No free text here. Keep command-only previews available without gh or Python.
  { printf 'command:'; printf ' %q' "$@"; printf '\n'; } |
    sed -E 's/(github_pat_|gh[pousr]_)[A-Za-z0-9_]+/\1[REDACTED]/g'
}

PR_REF=""
REPO=""
EVENT=""
DRY_RUN=0
COMMIT_SHA=""
BASE_SHA=""
BASE_REF=""
positionals=()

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
    --comment|--approve|--request-changes)
      [[ -z "$EVENT" ]] || die "choose only one review event"
      EVENT=${1#--}
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --base-sha)
      [[ $# -ge 2 ]] || die "--base-sha requires a SHA"
      [[ -z "$BASE_SHA" && -n "$2" ]] || die "expected one nonempty $1 value"
      BASE_SHA=$2
      shift 2
      ;;
    --base-ref)
      [[ $# -ge 2 ]] || die "--base-ref requires a branch name"
      [[ -z "$BASE_REF" && -n "$2" ]] || die "expected one nonempty $1 value"
      BASE_REF=$2
      shift 2
      ;;
    --commit-sha)
      [[ $# -ge 2 ]] || die "--commit-sha requires a SHA"
      [[ -z "$COMMIT_SHA" && -n "$2" ]] || die "expected one nonempty $1 value"
      COMMIT_SHA=$2
      shift 2
      ;;
    -*)
      die "unknown option: $1"
      ;;
    *)
      positionals+=("$1")
      shift
      ;;
  esac
done

[[ ${#positionals[@]} -eq 2 ]] || die "expected PR_REF and REVIEW_BODY_FILE"

PR_REF=${positionals[0]}
BODY_FILE=${positionals[1]}

[[ -f "$BODY_FILE" ]] || die "review body file not found: $BODY_FILE"
[[ -s "$BODY_FILE" ]] || die "review body file is empty: $BODY_FILE"
parse_pr_ref "$PR_REF"
url=""
if [[ -n "$REPO" && "$PR_REF" =~ ^[1-9][0-9]*$ ]]; then
  url="https://github.com/$REPO/pull/$PR_REF"
  pr_args=("$url")
elif [[ "$DRY_RUN" -eq 1 && -n "$PR_REF" ]]; then
  pr_args=("$PR_REF")
  if [[ -n "$REPO" ]]; then pr_args+=(--repo "$REPO"); fi
else
  die "use the reviewed PR URL, owner/repo#number, or a number with --repo"
fi
if [[ "$DRY_RUN" -eq 0 || -n "$COMMIT_SHA$BASE_SHA$BASE_REF" ]]; then
  [[ "$COMMIT_SHA" =~ ^[0-9a-f]{40}$ ]] || die "requires --commit-sha with the reviewed PR head SHA"
fi
if [[ "$DRY_RUN" -eq 0 || -n "$BASE_SHA$BASE_REF" ]]; then
  [[ "$BASE_SHA" =~ ^[0-9a-f]{40}$ ]] || die "requires --base-sha with the reviewed PR base SHA"
  [[ -n "$BASE_REF" ]] || die "requires --base-ref with the reviewed base branch"
fi

EVENT=${EVENT:-comment}
case "$EVENT" in
  comment) api_event=COMMENT; expected_state=COMMENTED ;;
  approve) api_event=APPROVE; expected_state=APPROVED ;;
  request-changes) api_event=REQUEST_CHANGES; expected_state=CHANGES_REQUESTED ;;
esac

show_review_or_finish_preview() {
  local endpoint='repos/<reviewed-repo>/pulls/<reviewed-number>/reviews'
  if [[ -n "$url" ]]; then endpoint="repos/$REPO/pulls/$PR_REF/reviews"; fi
  cmd=(gh api --hostname github.com --method POST "$endpoint"
       -f "event=$api_event" -f "commit_id=${COMMIT_SHA:-<reviewed-head>}" -F body=@-)
  printf 'Review event: %s\n' "$EVENT"
  print_command "${cmd[@]}"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf 'dry-run: review was not posted\n'
    exit 0
  fi
}

if [[ "$DRY_RUN" -eq 1 ]] && ! command -v gh >/dev/null 2>&1; then
  warn "GitHub CLI 'gh' is not installed; dry-run only validates command construction."
  show_review_or_finish_preview
fi
require_gh

if ! gh auth status --active --hostname github.com >/dev/null 2>&1; then
  if [[ "$DRY_RUN" -eq 1 ]]; then
    warn "GitHub CLI is not authenticated. Actual posting requires 'gh auth login'."
    show_review_or_finish_preview
  fi
  die "GitHub CLI is not authenticated. Run 'gh auth login' before posting a review."
fi

if ! command -v python3 >/dev/null 2>&1; then
  if [[ "$DRY_RUN" -eq 1 && -z "$COMMIT_SHA" ]]; then
    warn "Python 3 is not installed; dry-run only validates command construction."
    show_review_or_finish_preview
  fi
  die "Python 3 is required to verify PR revisions."
fi

account_file=$(mktemp)
account_err=$(mktemp)
REDACTION_TEMP_FILES+=("$account_file" "$account_err")
capture_command "$account_file" "$account_err" gh api user --hostname github.com --jq .login || die "could not verify GitHub account"
account=$(cat "$account_file")
[[ -n "$account" ]] || die "could not determine authenticated GitHub account"

if [[ -n "$COMMIT_SHA" ]]; then
  target_file=$(mktemp)
  target_err=$(mktemp)
  REDACTION_TEMP_FILES+=("$target_file" "$target_err")
  capture_command "$target_file" "$target_err" --json gh pr view "${pr_args[@]}" \
    --json number,url,baseRefName,baseRefOid,headRefOid || die "could not verify current PR revisions"
  target=$(python3 -I "$SCRIPT_DIR/review_target.py" <"$target_file")
  IFS=$'\t' read -r repo number head base branch <<<"$target"
  set_review_repo "$repo"
  [[ ! "$PR_REF" =~ ^[0-9]+$ || "$number" == "$PR_REF" ]] || die "PR identity changed"
  PR_REF=$number
  url="https://github.com/$REPO/pull/$PR_REF"
  [[ "$head" == "$COMMIT_SHA" ]] || die "PR head moved from reviewed SHA. Refresh the review before posting."
  if [[ -n "$BASE_SHA" ]]; then
    [[ "$base" == "$BASE_SHA" && "$branch" == "$BASE_REF" ]] || die "PR base changed. Refresh the review before posting."
  else
    warn "Head-only preview. The reviewed base was not supplied."
  fi
else
  warn "Command preview only. No reviewed revisions supplied."
fi

printf 'Authenticated GitHub account: @%s\n' "$account"
[[ -n "$COMMIT_SHA" ]] && printf 'Reviewed PR head: %s\n' "$COMMIT_SHA"
show_review_or_finish_preview

err_file=$(mktemp)
out_file=$(mktemp)
REDACTION_TEMP_FILES+=("$err_file" "$out_file")
if ! capture_command "$out_file" "$err_file" --json "${cmd[@]}" <"$BODY_FILE"; then
  classify_error "$err_file"
  warn "Check GitHub before retrying. The review may already exist."
  print_sanitized_error_file "$err_file"
  rm -f "$err_file"
  exit 1
fi
link=$(python3 -I "$SCRIPT_DIR/review_target.py" "$url" "$account" "$expected_state" "$COMMIT_SHA" <"$out_file") ||
  die "review may already exist. Check GitHub before retrying."
printf 'Review posted as @%s\n%s\n' "$account" "$link"
