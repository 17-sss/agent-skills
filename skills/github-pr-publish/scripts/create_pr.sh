#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/redaction.sh"

usage() {
  cat <<'USAGE'
Usage:
  create_pr.sh --repo OWNER/REPO [options]

Options:
  -R, --repo OWNER/REPO       Target repository
  --base BRANCH              Base branch (default: repository default branch)
  --head OWNER:BRANCH        Explicit PR head. If omitted, derived from repo owner and current branch.
  --title TITLE              PR title
  --body TEXT                PR body text
  --body-file FILE           PR body file
  --attach FILE              Local image or video for --body or --body-file (repeatable, CLI only)
  --fill                     Let gh fill title/body from commits
  --fill-first               Let gh fill from first commit
  --fill-verbose             Let gh fill with verbose commit content
  --template FILE            PR template file; requires a title or fill source
  --draft                    Create as draft
  --reviewer LOGIN           Add reviewer; repeatable
  --assignee LOGIN           Add assignee; repeatable
  --label NAME               Add label; repeatable
  --milestone NAME           Add milestone
  --project NAME             Add project; repeatable
  --web                      Open browser flow; requires --yes for actual open
  --push --remote NAME       Push HEAD:current-branch before creating; requires --yes
  --use-rest                 Use constrained REST fallback instead of gh pr create
  --yes                      Execute mutations after validation
  --preview                  Force preview mode (default)
  -h, --help                 Show this help

Default mode is preview and performs no push, file upload, PR creation,
browser open or mutating API request.
USAGE
}

die() { printf 'error: %s\n' "$*" >&2; exit 1; }
warn() { printf 'warning: %s\n' "$*" >&2; }

sanitize_arguments() {
  # Keep arguments separate even when a title or body contains quotes or newlines.
  if command -v python3 >/dev/null 2>&1; then
    printf '%s\0' "$@" | sanitize_stream --args
    return
  fi
  local arg safe_arg
  for arg in "$@"; do
    safe_arg=$(printf '%s\n' "$arg" | sanitize_stream)
    printf '%s\0' "$safe_arg"
  done
}

print_command() {
  local safe_arg
  printf 'command:'
  sanitize_arguments "$@" | while IFS= read -r -d '' safe_arg; do
    printf ' %q' "$safe_arg"
  done
  printf '\n'
}

print_sanitized_error_file() {
  cat "$1" >&2
}

classify_error_file() {
  local file=$1 message
  message=$(tr '\n' ' ' <"$file")
  case "$message" in
    *SAML*|*SSO*|*"single sign-on"*) warn "GitHub org SSO/SAML authorization may be required." ;;
    *"Bad credentials"*|*"HTTP 401"*|*"authentication required"*|*"not logged in"*) warn "GitHub authentication failed or is missing." ;;
    *"HTTP 403"*|*"Resource not accessible"*|*"insufficient"*) warn "GitHub access was forbidden; check repository access and pull request permissions." ;;
    *"HTTP 404"*|*"Could not resolve to a Repository"*|*"Not Found"*) warn "GitHub returned not found; for private repos this can mean missing access, SSO, or a wrong repo." ;;
    *"HTTP 422"*|*"Validation Failed"*) warn "GitHub validation failed; check base, head, duplicate PRs, and required fields." ;;
    *) warn "GitHub command failed; inspect stderr." ;;
  esac
}

require_tools() {
  command -v git >/dev/null 2>&1 || die "git is required"
  command -v gh >/dev/null 2>&1 || die "GitHub CLI 'gh' is required"
}

repo_owner() { printf '%s\n' "${1%%/*}"; }
branch_from_head() {
  local head=$1
  if [[ "$head" == *:* ]]; then
    printf '%s\n' "${head#*:}"
  else
    printf '%s\n' "$head"
  fi
}

owner_from_head() {
  local head=$1
  if [[ "$head" == *:* ]]; then
    printf '%s\n' "${head%%:*}"
  else
    printf '%s\n' ""
  fi
}

parse_github_remote() {
  local url=$1 host path
  case "$url" in
    git@*:*)
      host=${url#git@}
      host=${host%%:*}
      path=${url#git@$host:}
      if ssh_remote_host_is_github "$host"; then
        printf '%s\n' "${path%.git}"
      else
        printf '\n'
      fi
      ;;
    ssh://git@*/*)
      host=${url#ssh://git@}
      host=${host%%/*}
      path=${url#ssh://git@$host/}
      if ssh_remote_host_is_github "$host"; then
        printf '%s\n' "${path%.git}"
      else
        printf '\n'
      fi
      ;;
    https://github.com/*.git) printf '%s\n' "${url#https://github.com/}" | sed 's/\.git$//' ;;
    https://github.com/*) printf '%s\n' "${url#https://github.com/}" | sed 's/\.git$//' ;;
    *) printf '\n' ;;
  esac
}

remote_url_is_ssh() {
  case "$1" in
    git@*:*) return 0 ;;
    ssh://git@*/*) return 0 ;;
    *) return 1 ;;
  esac
}

remote_url_host() {
  local url=$1 host
  case "$url" in
    git@*:*)
      host=${url#git@}
      printf '%s\n' "${host%%:*}"
      ;;
    ssh://git@*/*)
      host=${url#ssh://git@}
      printf '%s\n' "${host%%/*}"
      ;;
    https://github.com/*)
      printf '%s\n' "github.com"
      ;;
    *)
      printf '\n'
      ;;
  esac
}

ssh_config_hostname() {
  local host=$1
  command -v ssh >/dev/null 2>&1 || return 1
  ssh -G "$host" 2>/dev/null | awk 'tolower($1)=="hostname"{print $2; exit}'
}

ssh_remote_host_is_github() {
  local host=$1 normalized
  if [[ "$host" == "github.com" ]]; then
    return 0
  fi
  normalized=$(ssh_config_hostname "$host" || true)
  [[ "$normalized" == "github.com" ]]
}

describe_remote_parse_failure() {
  local remote=$1 url=$2 host normalized
  if remote_url_is_ssh "$url"; then
    host=$(remote_url_host "$url")
    if [[ -z "$host" ]]; then
      printf "remote '%s' is not a github.com remote understood by this skill" "$remote"
      return
    fi
    if ! command -v ssh >/dev/null 2>&1; then
      printf "remote '%s' uses SSH host '%s', but ssh is required to verify host aliases before treating them as github.com" "$remote" "$host"
      return
    fi
    normalized=$(ssh_config_hostname "$host" || true)
    if [[ -z "$normalized" ]]; then
      printf "remote '%s' uses SSH host alias '%s', but ssh -G could not resolve a HostName; refusing to treat it as github.com" "$remote" "$host"
      return
    fi
    printf "remote '%s' uses SSH host alias '%s' which resolves to '%s', not github.com; refusing to treat it as a GitHub remote" "$remote" "$host" "$normalized"
    return
  fi
  printf "remote '%s' is not a github.com remote understood by this skill" "$remote"
}

current_branch() {
  git symbolic-ref --quiet --short HEAD 2>/dev/null || die "detached HEAD is not allowed"
}

ensure_safe_branch() {
  local branch=$1 base=$2 default_branch=$3
  [[ -n "$branch" ]] || die "head branch is empty"
  [[ "$branch" != "$base" ]] || die "refusing to push base branch '$branch'"
  [[ "$branch" != "$default_branch" ]] || die "refusing to push default branch '$branch'"
  case "$branch" in
    main|master|trunk) die "refusing to push protected-looking branch '$branch'" ;;
  esac
}

validate_content() {
  local has_title=0 has_body=0 has_fill=0
  [[ -n "$TITLE" ]] && has_title=1
  [[ -n "$BODY" || -n "$BODY_FILE" || -n "$TEMPLATE" ]] && has_body=1
  [[ "$FILL_MODE" != "" ]] && has_fill=1

  if [[ -n "$BODY_FILE" ]]; then
    [[ -f "$BODY_FILE" ]] || die "body file not found: $BODY_FILE"
    [[ -s "$BODY_FILE" ]] || die "body file is empty: $BODY_FILE"
  fi
  if [[ -n "$TEMPLATE" ]]; then
    [[ -f "$TEMPLATE" ]] || die "template file not found: $TEMPLATE"
    [[ $has_title -eq 1 || $has_fill -eq 1 ]] || die "--template requires --title or an explicit fill source"
  fi
  if [[ $has_fill -eq 1 ]]; then
    return
  fi
  [[ $has_title -eq 1 ]] || die "PR creation requires --title or an explicit fill source"
  [[ $has_body -eq 1 ]] || die "PR creation requires --body, --body-file, --template, or an explicit fill source"
}

validate_rest_content() {
  [[ -n "$TITLE" ]] || die "REST fallback requires explicit --title; fill modes cannot provide REST title fields"
  [[ -n "$BODY" || -n "$BODY_FILE" || -n "$TEMPLATE" ]] || die "REST fallback requires --body, --body-file, or --template"
}

validate_attachments() {
  local path i j
  (( ${#ATTACHMENTS[@]} <= 50 )) || die "at most 50 attachments are supported"
  (( !USE_REST && !WEB )) || die "--attach cannot be combined with --use-rest or --web"
  [[ -n "$BODY" || -n "$BODY_FILE" ]] || die "--attach requires --body or --body-file"
  [[ -z "$TEMPLATE" && ( -z "$BODY" || -z "$BODY_FILE" ) ]] || die "provide one explicit body source for --attach"

  for ((i=0; i<${#ATTACHMENTS[@]}; i++)); do
    path=${ATTACHMENTS[i]}
    # gh interprets a # suffix as alt text. Put alt text in the Markdown instead.
    [[ "$path" != *'#'* ]] || die "use attachment paths without # and write alt text in the body"
    [[ -f "$path" && -r "$path" && -s "$path" && ! -L "$path" ]] || die "attachment $((i+1)) must be a readable, nonempty regular file, not a symlink"
    case "$(printf '%s' "$path" | LC_ALL=C tr '[:upper:]' '[:lower:]')" in
      *.png|*.gif|*.jpg|*.jpeg|*.svg|*.mp4|*.mov|*.webm) ;;
      *) die "attachment $((i+1)) must have a supported image or video extension" ;;
    esac
    for ((j=0; j<i; j++)); do
      [[ ! "$path" -ef "${ATTACHMENTS[j]}" ]] || die "duplicate attachment $((i+1))"
    done
  done

  if ! gh help pr create 2>/dev/null | grep -E '^[[:space:]]*(-[[:alnum:]], +)?--attach([[:space:]]|$)' >/dev/null; then
    local message="installed gh does not advertise pr create --attach. Use approved hosted URLs or keep the comparison local."
    if (( YES )); then die "$message"; fi
    warn "$message"
  fi
}

verify_remote_matches_repo() {
  local remote=$1 repo=$2 url remote_repo
  url=$(git remote get-url "$remote" 2>/dev/null) || die "remote not found: $remote"
  remote_repo=$(parse_github_remote "$url")
  [[ -n "$remote_repo" ]] || die "$(describe_remote_parse_failure "$remote" "$url")"
  [[ "$remote_repo" == "$repo" ]] || die "remote '$remote' points to '$remote_repo', not '$repo'; fork remotes are not supported"
}

remote_head_sha() {
  local remote=$1 branch=$2
  git ls-remote --exit-code "$remote" "refs/heads/$branch" 2>/dev/null | awk 'NR==1{print $1}'
}

remote_head_exists() {
  local remote=$1 branch=$2
  remote_head_sha "$remote" "$branch" >/dev/null 2>&1
}

local_head_sha() {
  git rev-parse HEAD 2>/dev/null
}

github_head_sha() {
  local repo=$1 branch=$2
  gh api "repos/$repo/git/ref/heads/$branch" --jq .object.sha 2>/dev/null
}

verify_explicit_head_fallback() {
  local remote=$1 repo=$2 branch=$3 remote_sha local_sha github_sha
  if ! remote_sha=$(remote_head_sha "$remote" "$branch"); then
    die "remote head '$branch' was not found on '$remote'; push it yourself first or use a verifiable github.com remote"
  fi
  [[ -n "$remote_sha" ]] || die "remote head '$branch' on '$remote' did not return a SHA"
  local_sha=$(local_head_sha) || die "could not determine local HEAD SHA"
  [[ "$remote_sha" == "$local_sha" ]] || die "remote head '$branch' on '$remote' is '$remote_sha', but local HEAD is '$local_sha'"
  github_sha=$(github_head_sha "$repo" "$branch") || die "could not verify GitHub head '$repo:$branch'"
  [[ -n "$github_sha" ]] || die "GitHub head '$repo:$branch' did not return a SHA"
  [[ "$github_sha" == "$local_sha" ]] || die "GitHub head '$repo:$branch' is '$github_sha', but local HEAD is '$local_sha'"
}

REPO=""
BASE=""
HEAD=""
HEAD_WAS_EXPLICIT=0
TITLE=""
BODY=""
BODY_FILE=""
ATTACHMENTS=()
TEMPLATE=""
FILL_MODE=""
DRAFT=0
WEB=0
PUSH=0
REMOTE=""
USE_REST=0
YES=0
PREVIEW=1
REVIEWERS=()
ASSIGNEES=()
LABELS=()
PROJECTS=()
MILESTONE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    -R|--repo) [[ $# -ge 2 ]] || die "--repo requires OWNER/REPO"; REPO=$2; shift 2 ;;
    --base) [[ $# -ge 2 ]] || die "--base requires a branch"; BASE=$2; shift 2 ;;
    --head) [[ $# -ge 2 ]] || die "--head requires OWNER:BRANCH"; HEAD=$2; HEAD_WAS_EXPLICIT=1; shift 2 ;;
    --title) [[ $# -ge 2 ]] || die "--title requires text"; TITLE=$2; shift 2 ;;
    --body) [[ $# -ge 2 ]] || die "--body requires text"; BODY=$2; shift 2 ;;
    --body-file) [[ $# -ge 2 ]] || die "--body-file requires a file"; BODY_FILE=$2; shift 2 ;;
    --attach) [[ $# -ge 2 ]] || die "--attach requires a file"; ATTACHMENTS+=("$2"); shift 2 ;;
    --fill|--fill-first|--fill-verbose) FILL_MODE=$1; shift ;;
    --template) [[ $# -ge 2 ]] || die "--template requires a file"; TEMPLATE=$2; shift 2 ;;
    --draft) DRAFT=1; shift ;;
    --reviewer) [[ $# -ge 2 ]] || die "--reviewer requires a login"; REVIEWERS+=("$2"); shift 2 ;;
    --assignee) [[ $# -ge 2 ]] || die "--assignee requires a login"; ASSIGNEES+=("$2"); shift 2 ;;
    --label) [[ $# -ge 2 ]] || die "--label requires a name"; LABELS+=("$2"); shift 2 ;;
    --milestone) [[ $# -ge 2 ]] || die "--milestone requires a name"; MILESTONE=$2; shift 2 ;;
    --project) [[ $# -ge 2 ]] || die "--project requires a name"; PROJECTS+=("$2"); shift 2 ;;
    --web) WEB=1; shift ;;
    --push) PUSH=1; shift ;;
    --remote) [[ $# -ge 2 ]] || die "--remote requires a name"; REMOTE=$2; shift 2 ;;
    --use-rest) USE_REST=1; shift ;;
    --yes) YES=1; PREVIEW=0; shift ;;
    --preview) PREVIEW=1; YES=0; shift ;;
    -f) die "force-like push options are not supported" ;;
    *) die "unknown option: $1" ;;
  esac
done

require_tools
[[ -n "$REPO" ]] || die "--repo OWNER/REPO is required"
[[ "$REPO" == */* ]] || die "--repo must be OWNER/REPO"
if (( ${#ATTACHMENTS[@]} )); then validate_attachments; fi

if [[ -z "$BASE" ]]; then
  BASE=$(gh repo view "$REPO" --json defaultBranchRef --jq .defaultBranchRef.name 2>/dev/null || true)
  BASE=${BASE:-main}
fi
DEFAULT_BRANCH=$(gh repo view "$REPO" --json defaultBranchRef --jq .defaultBranchRef.name 2>/dev/null || true)
DEFAULT_BRANCH=${DEFAULT_BRANCH:-$BASE}

LOCAL_BRANCH=$(current_branch)
if [[ -z "$HEAD" ]]; then
  HEAD="$(repo_owner "$REPO"):$LOCAL_BRANCH"
fi
HEAD_BRANCH=$(branch_from_head "$HEAD")
HEAD_OWNER=$(owner_from_head "$HEAD")
[[ -n "$HEAD_OWNER" ]] || die "--head must include owner namespace, e.g. OWNER:branch"
[[ "$HEAD_OWNER" == "$(repo_owner "$REPO")" ]] || die "fork heads are not supported; head owner '$HEAD_OWNER' differs from repo owner '$(repo_owner "$REPO")'"

validate_content
if [[ $USE_REST -eq 1 ]]; then
  validate_rest_content
  if [[ $PREVIEW -eq 0 ]]; then
    command -v python3 >/dev/null 2>&1 || die "Python 3 is required for REST creation."
  fi
fi

if [[ $PUSH -eq 1 && -z "$REMOTE" ]]; then
  die "--push requires --remote <name>"
fi
if [[ $PUSH -eq 0 && -n "$REMOTE" ]]; then
  warn "--remote was provided without --push; it will be used for remote-head verification only"
fi
REMOTE=${REMOTE:-origin}
REMOTE_URL=$(git remote get-url "$REMOTE" 2>/dev/null) || die "remote not found: $REMOTE"
REMOTE_REPO=$(parse_github_remote "$REMOTE_URL")
EXPLICIT_HEAD_FALLBACK=0
if [[ -n "$REMOTE_REPO" ]]; then
  [[ "$REMOTE_REPO" == "$REPO" ]] || die "remote '$REMOTE' points to '$REMOTE_REPO', not '$REPO'; fork remotes are not supported"
elif [[ $PUSH -eq 0 && $HEAD_WAS_EXPLICIT -eq 1 && "$HEAD_OWNER" == "$(repo_owner "$REPO")" ]] && remote_url_is_ssh "$REMOTE_URL"; then
  warn "$(describe_remote_parse_failure "$REMOTE" "$REMOTE_URL"); using explicit --repo/--head fallback after proving local HEAD matches both the remote branch and GitHub head"
  EXPLICIT_HEAD_FALLBACK=1
else
  verify_remote_matches_repo "$REMOTE" "$REPO"
fi
ensure_safe_branch "$LOCAL_BRANCH" "$BASE" "$DEFAULT_BRANCH"

printf 'State machine: preview -> validate -> optional guarded push -> create -> verify\n'
printf 'Mode: %s\n' "$([[ $YES -eq 1 ]] && printf execute || printf preview)"
printf 'Repository: %s\nBase: %s\nHead: %s\nRemote: %s\n' "$REPO" "$BASE" "$HEAD" "$REMOTE"

content_args=()
if [[ -n "$TITLE" ]]; then content_args+=(--title "$TITLE"); fi
if [[ -n "$BODY" ]]; then content_args+=(--body "$BODY"); fi
if [[ -n "$BODY_FILE" ]]; then content_args+=(--body-file "$BODY_FILE"); fi
if (( ${#ATTACHMENTS[@]} )); then
  for path in "${ATTACHMENTS[@]}"; do content_args+=(--attach "$path"); done
fi
if [[ -n "$FILL_MODE" ]]; then content_args+=("$FILL_MODE"); fi
if [[ -n "$TEMPLATE" ]]; then content_args+=(--template "$TEMPLATE"); fi

common_args=(--repo "$REPO" --base "$BASE" --head "$HEAD_BRANCH")
[[ $DRAFT -eq 1 ]] && common_args+=(--draft)
[[ $WEB -eq 1 ]] && common_args+=(--web)
if ((${#REVIEWERS[@]})); then for reviewer in "${REVIEWERS[@]}"; do common_args+=(--reviewer "$reviewer"); done; fi
if ((${#ASSIGNEES[@]})); then for assignee in "${ASSIGNEES[@]}"; do common_args+=(--assignee "$assignee"); done; fi
if ((${#LABELS[@]})); then for label in "${LABELS[@]}"; do common_args+=(--label "$label"); done; fi
if ((${#PROJECTS[@]})); then for project in "${PROJECTS[@]}"; do common_args+=(--project "$project"); done; fi
[[ -n "$MILESTONE" ]] && common_args+=(--milestone "$MILESTONE")

if [[ $PREVIEW -eq 1 ]]; then
  if [[ $PUSH -eq 1 ]]; then print_command git push "$REMOTE" "HEAD:$LOCAL_BRANCH"; fi
  if [[ $USE_REST -eq 1 ]]; then
    printf 'REST preview: POST /repos/%s/pulls with explicit head/base/title-or-issue after remote-head proof\n' "$REPO"
  else
    print_command gh pr create "${common_args[@]}" "${content_args[@]}"
  fi
  printf 'preview: no remote mutation performed\n'
  exit 0
fi

if ! gh auth status --active --hostname github.com >/dev/null 2>&1; then
  die "GitHub CLI is not authenticated. Run 'gh auth login' before creating a PR."
fi
account_file=$(mktemp)
account_err=$(mktemp)
REDACTION_TEMP_FILES+=("$account_file" "$account_err")
capture_command "$account_file" "$account_err" gh api user --jq .login || true
ACCOUNT=$(cat "$account_file")
[[ -n "$ACCOUNT" ]] || die "could not determine authenticated GitHub account"
printf 'Authenticated GitHub account: @%s\n' "$ACCOUNT"

if [[ $PUSH -eq 1 ]]; then
  print_command git push "$REMOTE" "HEAD:$LOCAL_BRANCH"
  push_out=$(mktemp)
  push_err=$(mktemp)
  REDACTION_TEMP_FILES+=("$push_out" "$push_err")
  if ! capture_command "$push_out" "$push_err" git push "$REMOTE" "HEAD:$LOCAL_BRANCH"; then
    cat "$push_err" >&2
    exit 1
  fi
  cat "$push_out"
  cat "$push_err" >&2
elif [[ $EXPLICIT_HEAD_FALLBACK -eq 1 ]]; then
  verify_explicit_head_fallback "$REMOTE" "$REPO" "$HEAD_BRANCH"
elif ! remote_head_exists "$REMOTE" "$HEAD_BRANCH"; then
  die "remote head '$HEAD_BRANCH' was not found on '$REMOTE'; use --push --remote $REMOTE --yes or push it yourself first"
fi

if [[ $USE_REST -eq 1 ]]; then
  remote_head_exists "$REMOTE" "$HEAD_BRANCH" || die "REST fallback requires an existing remote head"
  payload=$(mktemp)
  REDACTION_TEMP_FILES+=("$payload")
  body_text=""
  if [[ -n "$BODY_FILE" ]]; then
    body_text=$(cat "$BODY_FILE")
  elif [[ -n "$BODY" ]]; then
    body_text=$BODY
  elif [[ -n "$TEMPLATE" ]]; then
    body_text=$(cat "$TEMPLATE")
  fi
  python3 - "$payload" "$TITLE" "$HEAD" "$BASE" "$body_text" "$DRAFT" <<'PY'
import json, sys
path, title, head, base, body, draft = sys.argv[1:]
obj = {"head": head, "base": base, "title": title, "body": body, "draft": draft == "1"}
with open(path, "w", encoding="utf-8") as f:
    json.dump(obj, f)
PY
  api_path="repos/$REPO/pulls"
  print_command gh api -i "$api_path" --method POST --input "$payload"
  err_file=$(mktemp)
  out_file=$(mktemp)
  REDACTION_TEMP_FILES+=("$err_file" "$out_file")
  if ! capture_command "$out_file" "$err_file" --http-json gh api -i "$api_path" --method POST --input "$payload"; then
    classify_error_file "$err_file"; print_sanitized_error_file "$err_file"; rm -f "$err_file" "$payload"; exit 1
  fi
  response=$(cat "$out_file")
  rm -f "$err_file" "$payload"
  printf '%s\n' "$response" | grep -Eq '(^HTTP/[0-9.]+ 201|^Status: 201)' || die "REST create did not return HTTP 201"
  url=$(printf '%s\n' "$response" | python3 -c 'import json,sys; s=sys.stdin.read(); i=s.find("{"); print(json.loads(s[i:]).get("html_url", "") if i >= 0 else "")')
  [[ -n "$url" ]] || die "REST create response did not include html_url"
else
  cmd=(gh pr create "${common_args[@]}" "${content_args[@]}")
  print_command "${cmd[@]}"
  err_file=$(mktemp)
  out_file=$(mktemp)
  REDACTION_TEMP_FILES+=("$err_file" "$out_file")
  if ! capture_command "$out_file" "$err_file" "${cmd[@]}"; then
    classify_error_file "$err_file"
    print_sanitized_error_file "$err_file"
    if (( ${#ATTACHMENTS[@]} )); then
      # gh may print the new PR URL and still exit nonzero on partial upload.
      warn "Uploads or a PR may already exist. Check the PR and its body before retrying."
      grep -E '^https://github\.com/[[:alnum:]_.-]+/[[:alnum:]_.-]+/pull/[0-9]+$' "$out_file" >&2 || true
    fi
    exit 1
  fi
  url=$(cat "$out_file")
  rm -f "$err_file"
  url=$(printf '%s\n' "$url" | tail -n 1)
fi

printf 'Pull request created as @%s: %s\n' "$ACCOUNT" "$url"
if [[ -n "$url" ]]; then
  out_file=$(mktemp)
  err_file=$(mktemp)
  REDACTION_TEMP_FILES+=("$out_file" "$err_file")
  capture_command "$out_file" "$err_file" --json gh pr view "$url" --json number,url,state,isDraft,headRefName,baseRefName,author || true
  cat "$out_file"
fi
