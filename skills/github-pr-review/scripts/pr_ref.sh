#!/usr/bin/env bash
# Shared by the collector and poster. Leave number and branch lookups to callers.
set_review_repo() {
  local requested=$1
  [[ "$requested" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ &&
     "$requested" != ../* && "$requested" != */.. &&
     "$requested" != ./* && "$requested" != */. ]] || die "invalid repository"
  if [[ -n "$REPO" && "$(printf '%s' "$REPO" | tr '[:upper:]' '[:lower:]')" != "$(printf '%s' "$requested" | tr '[:upper:]' '[:lower:]')" ]]; then
    die "conflicting repository arguments"
  fi
  REPO=$requested
}

parse_pr_ref() {
  local ref=$1 repo number
  if [[ "$ref" =~ ^https?://github\.com/([^/]+)/([^/]+)/pull/([0-9]+)([/?#].*)?$ ]]; then
    repo="${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"
    number=${BASH_REMATCH[3]}
  elif [[ "$ref" =~ ^([^/[:space:]]+)/([^#[:space:]]+)#([0-9]+)$ ]]; then
    repo="${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"
    number=${BASH_REMATCH[3]}
  elif [[ "${2:-}" == collect && "$ref" =~ ^git@github\.com:([^/]+)/([^/]+)\.git/pull/([0-9]+)$ ]]; then
    repo="${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"
    number=${BASH_REMATCH[3]}
  else
    return 0
  fi
  set_review_repo "$repo"
  PR_REF=$number
}
