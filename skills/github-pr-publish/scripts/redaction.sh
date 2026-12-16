#!/usr/bin/env bash
# Package-local, fail-closed command capture. Raw output stays in kernel pipes.

REDACTION_TEMP_DIRS=()
REDACTION_TEMP_FILES=()
REDACTION_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

sanitize_stream() {
  if command -v python3 >/dev/null 2>&1; then
    python3 -I "$REDACTION_DIR/redact.py" "$@"
    return
  fi
  # Keep camel-case suffix matches case-sensitive so compat and COMPAT survive.
  local pat_suffix='(Pat|[a-z0-9]P[Aa][Tt])'
  # Without a JSON decoder, replace the complete affected string. Treat
  # backslash escapes as one unit so a quote cannot end the string early.
  if [[ "${1:-}" == --json ]]; then
    local atom='([^"\\]|\\.)'
    local pat="($atom*[^[:alnum:]\"\\\\])?PAT"
    local field="(([[:alnum:]_]*_)?(token|Authorization)|$pat)"
    local embedded="($atom*(token|Authorization)|$pat)"
    local assignment="([[:blank:]']|\\\\.)*[:=]([^\"\\\\=>:]|\\\\.)$atom*"
    sed -E \
      -e "s#(\"$field\"[[:blank:]]*:[[:blank:]]*)\"$atom*\"#\\1\"[REDACTED]\"#Ig" \
      -e "s#(\"$atom*$pat_suffix\"[[:blank:]]*:[[:blank:]]*)\"$atom*\"#\\1\"[REDACTED]\"#g" \
      -e "s#\"$embedded$assignment\"#\"[REDACTED]\"#Ig" \
      -e "s#\"$atom*$pat_suffix$assignment\"#\"[REDACTED]\"#g" \
      -e "s#\"$atom*(github_pat_|gh[pousr]_|https?://[^/@[:space:]\"]+@)$atom*\"#\"[REDACTED]\"#Ig"
    return
  fi
  # Join input so quoted values can span lines. Withhold a complex argument
  # when parsing it would require tracking YAML indentation or both diff sides.
  local double single escaped value key
  double='"([^"\\]|\\.)*("|\\?$)'
  single="'([^'\\\\]|\\\\.)*('|\\\\?$)"
  escaped='\\"([^"\\]|\\[^"]|\\\\\\")*(\\"|\\?$)'
  value="($escaped|$double|$single|[^[:space:]\"',}=>][^[:space:]\"',}]*)"
  key='(GH_TOKEN|GITHUB_TOKEN|token|(^|[^[:alnum:]])PAT)'
  sed -E \
    -e ':read' -e '$!N' -e '$!b read' \
    -e '/(~~~|```)[[:blank:]]*(diff|patch)/I { /(token|PAT|Authorization)/I s/.*/[REDACTED]/; }' \
    -e '/(token|PAT|Authorization)(\\"[[:blank:]]*:|[[:blank:]]*:[[:blank:]]*[|>])/I s/.*/[REDACTED]/' \
    -e 's#(https?://)[^/@[:space:]]+@#\1[REDACTED]@#Ig' \
    -e "s/(($key|Authorization)\"[[:blank:]]*:[[:blank:]]*)$value/\\1\"[REDACTED]\"/Ig" \
    -e "s/($pat_suffix\"[[:blank:]]*:[[:blank:]]*)$value/\\1\"[REDACTED]\"/g" \
    -e "s/($key'?[[:blank:]]*[:=][[:blank:]]*)$value/\\1[REDACTED]/Ig" \
    -e "s/($pat_suffix'?[[:blank:]]*[:=][[:blank:]]*)$value/\\1[REDACTED]/g" \
    -e "s/(Authorization'?[[:blank:]]*:[[:blank:]]*)((Bearer|Basic|token)[[:blank:]]+)?$value/\\1[REDACTED]/Ig" \
    -e 's/(github_pat_|gh[pousr]_)[A-Za-z0-9_]+/\1[REDACTED]/g'
}

redaction_cleanup() {
  local dir file
  for file in "${REDACTION_TEMP_FILES[@]}"; do
    rm -f -- "$file"
  done
  for dir in "${REDACTION_TEMP_DIRS[@]}"; do
    [[ -d "$dir" ]] && rm -rf -- "$dir"
  done
  return 0
}

trap redaction_cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

capture_command() {
  local out_file=$1 err_file=$2 fifo_dir command_status out_status err_status out_pid err_pid
  shift 2
  local format=--text
  if [[ "$1" == --json || "$1" == --http-json ]]; then format=$1; shift; fi
  umask 077
  fifo_dir=$(mktemp -d "${TMPDIR:-/tmp}/pr-redaction.XXXXXX") || exit 125
  REDACTION_TEMP_DIRS+=("$fifo_dir")
  if ! mkfifo "$fifo_dir/out" "$fifo_dir/err"; then
    printf 'error: failed to prepare sanitized capture\n' >&2
    exit 125
  fi
  sanitize_stream "$format" <"$fifo_dir/out" >"$out_file" & out_pid=$!
  sanitize_stream <"$fifo_dir/err" >"$err_file" & err_pid=$!
  if "$@" >"$fifo_dir/out" 2>"$fifo_dir/err"; then command_status=0; else command_status=$?; fi
  if wait "$out_pid"; then out_status=0; else out_status=$?; fi
  if wait "$err_pid"; then err_status=0; else err_status=$?; fi
  rm -rf -- "$fifo_dir"
  if [[ "$format" != --text && "$out_status" == 65 && "$err_status" == 0 ]]; then
    : >"$out_file"
    if ((command_status != 0)); then return "$command_status"; fi
    printf 'error: invalid GitHub JSON response\n' >&2
    return 65
  fi
  if ((out_status != 0 || err_status != 0)); then
    rm -f -- "$out_file" "$err_file"
    printf 'error: output redaction failed\n' >&2
    exit 125
  fi
  return "$command_status"
}
