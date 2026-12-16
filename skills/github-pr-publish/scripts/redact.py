#!/usr/bin/env python3
"""Filter command output before it reaches a file or terminal."""

import io
import json
import re
import sys


# A setting may be quoted in JSON, use a colon in YAML or use shell syntax.
# A PAT can be a separate word or a camel-case suffix. Keep compat and COMPAT visible.
PAT = r"(?:(?<![a-z0-9])pat|(?-i:Pat|(?<=[a-z0-9])P[Aa][Tt]))"
KEY = rf"(?:(?:GH_|GITHUB_)?token|{PAT})"
QUOTE = r'''(?:\\?["'])?'''
CREDENTIAL = re.compile(
    rf"(?:(?P<header>Authorization{QUOTE}[ \t]*:[ \t]*)"
    r"(?:token[ \t]*=[ \t]*|(?:Bearer|Basic|token)[ \t]+)?"
    rf"|(?P<setting>{KEY}{QUOTE}[ \t]*(?:=(?![=>])|:(?!:))[ \t]*))"
    r'''(?P<value>\\"|"|'|[^\s"',}]+)''',
    re.I,
)
# Match up to the closing delimiter, skipping quoted characters in the value.
CLOSING = {
    '"': re.compile(r'(?:[^"\\]|\\.)*"'),
    "'": re.compile(r"(?:[^'\\]|\\.)*'"),
    r'\"': re.compile(r'(?:[^"\\]|\\\\\\"|\\[^"])*\\"'),
}
USERINFO = re.compile(r"(https?://)[^/@\s]+@", re.I)
PREFIX = re.compile(r"(github_pat_|gh[pousr]_)[A-Za-z0-9_]+")
SENSITIVE_KEY = re.compile(rf"(?:authorization|(?:.*_)?token|.*{PAT})", re.I)
BLOCK = re.compile(r"[|>](?:[+-]?[1-9]?|[1-9][+-])")
DIFF_FENCE = re.compile(r"(```+|~~~+)[ \t]*(?:diff|patch)", re.I)


class TextFilter:
    """Track a quoted assignment or indented YAML value across physical lines."""

    def __init__(self):
        self.closing = None
        self.block_indent = None

    def filter(self, raw):
        # Remove URL userinfo first so x-access-token: is not parsed as a setting.
        raw = USERINFO.sub(r"\1[REDACTED]@", raw)
        line = raw.rstrip("\r\n")
        if self.block_indent is not None:
            if not line.strip():
                return raw
            indent = len(line) - len(line.lstrip())
            if indent > self.block_indent:
                return line[:indent] + "[REDACTED]" + raw[len(line):]
            self.block_indent = None
        parts = ["[REDACTED]"] if self.closing else []
        pos = 0
        while True:
            if self.closing:
                end = self.closing.match(line, pos)
                if not end:
                    pos = len(line)
                    break
                pos = end.end()
                self.closing = None
            match = CREDENTIAL.search(line, pos)
            if not match:
                break
            key = match["header"] or match["setting"]
            self.closing = CLOSING.get(match["value"])
            if key.rstrip().endswith(":") and BLOCK.fullmatch(match["value"]):
                self.block_indent = len(line) - len(line.lstrip())
            quote = r'\"' if r'\"' in key else '"' if '"' in key else ""
            parts.extend((line[pos:match.start()], key, quote + "[REDACTED]" + quote))
            pos = match.end()
        return PREFIX.sub(r"\1[REDACTED]", "".join(parts) + raw[pos:])


def redact_lines(lines, patch=False):
    text = TextFilter()
    fence = None
    sides = {"+": TextFilter(), "-": TextFilter()}
    for raw in lines:
        if not patch:
            opening = DIFF_FENCE.fullmatch(raw.strip())
            if opening:
                fence = opening[1]
                sides = {"+": TextFilter(), "-": TextFilter()}
            elif fence and raw.strip() == fence:
                fence = None
            if not fence:
                yield text.filter(raw)
                continue

        # Context belongs to both file versions. Deletions and additions can
        # each close a quote opened on the same context line.
        if raw.startswith(("diff --git ", "@@ ")):
            sides = {"+": TextFilter(), "-": TextFilter()}
        prefix = raw[:1]
        if prefix in sides:
            yield prefix + sides[prefix].filter(raw[1:])
        elif prefix == " ":
            old, new = (side.filter(raw[1:]) for side in sides.values())
            yield prefix + (old if old == new else "[REDACTED]" + raw[len(raw.rstrip("\r\n")):])
        else:
            yield TextFilter().filter(raw)


def redact_json(value):
    if isinstance(value, str):
        return "".join(redact_lines(io.StringIO(value, newline="")))
    if isinstance(value, list):
        return [redact_json(item) for item in value]
    if isinstance(value, dict):
        return {
            key: "[REDACTED]" if SENSITIVE_KEY.fullmatch(key) else redact_json(item)
            for key, item in value.items()
        }
    return value


if __name__ == "__main__":
    if sys.argv[1:] == ["--args"]:
        args = sys.stdin.buffer.read().decode("utf-8", "surrogateescape").split("\0")
        result = "\0".join(redact_json(arg) for arg in args)
        sys.stdout.buffer.write(result.encode("utf-8", "surrogateescape"))
    elif sys.argv[1:] in (["--json"], ["--http-json"]):
        try:
            if sys.argv[1] == "--http-json":
                # gh api -i includes HTTP status and headers before the JSON body.
                headers = []
                for header in sys.stdin.buffer:
                    headers.append(header.decode("utf-8", "surrogateescape"))
                    if not header.strip():
                        break
                for line in redact_lines(headers):
                    sys.stdout.buffer.write(line.encode("utf-8", "surrogateescape"))
            data = json.load(sys.stdin.buffer)
            result = json.dumps(redact_json(data), ensure_ascii=False, allow_nan=False)
        except (ValueError, RecursionError):
            # No raw fallback. The caller keeps gh diagnostics and rejects missing data.
            sys.exit(65)
        sys.stdout.buffer.write((result + "\n").encode("utf-8", "backslashreplace"))
    else:
        # Stream large patches without changing non-UTF-8 bytes or line endings.
        lines = (line.decode("utf-8", "surrogateescape") for line in sys.stdin.buffer)
        for line in redact_lines(lines):
            sys.stdout.buffer.write(line.encode("utf-8", "surrogateescape"))
