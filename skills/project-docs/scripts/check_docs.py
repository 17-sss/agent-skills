#!/usr/bin/env python3
"""Check local links in selected Markdown files without modifying the project (Python 3.9+)."""

from __future__ import annotations

import argparse
from functools import lru_cache
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


MARKDOWN = {".md", ".markdown", ".mdx"}
FENCE = re.compile(r"^\s*(?:>\s*)*(?:[-+*]\s+|\d+[.)]\s+)?(~{3,}|`{3,})(.*)$")
CODE = re.compile(r"(`+)(.+?)\1")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*$")
# Match the destination separately so that a linked image checks both paths.
DEST = r'(<[^>\n]*>|(?:\\.|[^\s()\\]|\([^()\n]*\))*)'
INLINE = re.compile(r"\]\(\s*" + DEST + r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)""")
# A footnote contains prose and may include links of its own.
DEFINITION = re.compile(r"^ {0,3}\[(?!\^)([^\]]+)\]:\s*" + DEST)
REFERENCE = re.compile(r"(?<!\\)(!?)\[([^\[\]]*)\]\[([^\[\]]*)\]")


def visible_lines(text: str):
    """Keep original line numbers while excluding examples and comments."""
    fence = ""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)
    for line in text.splitlines():
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        else:
            yield line
            continue
        yield ""


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.anchors = set()
        self.warnings = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        anchor = attributes.get("id") or (tag == "a" and attributes.get("name"))
        if anchor:
            self.anchors.add(anchor)
        if tag in ("a", "img"):
            line = self.getpos()[0]
            key = "href" if tag == "a" else "src"
            if key in attributes or tag == "img":
                self.links.append((line, attributes.get(key) or "", tag == "img"))
            if tag == "img" and "alt" not in attributes:
                self.warnings.append((line, "check missing image alt attribute"))


def heading_slug(title: str) -> str:
    title = re.sub(r"\s+#+\s*$", "", title)
    title = re.sub(r"<[^>]+>", "", title)
    title = INLINE.sub("]", title)
    title = re.sub(r"(?<!\w)_+([^_]+)_+(?!\w)", r"\1", title)
    return re.sub(r"[^\w -]", "", unescape(title).strip().lower()).replace(" ", "-")


def label(text: str) -> str:
    return " ".join(text.split()).casefold()


@lru_cache(maxsize=128)
def parse(path: Path):
    doc = Document()
    slugs = set()
    definitions = {}
    references = []
    previous = ""
    for number, line in enumerate(visible_lines(path.read_text(encoding="utf-8-sig")), 1):
        heading = HEADING.match(line)
        title = heading[1] if heading else ""
        if previous and re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            title = previous
        if title:
            base = slug = heading_slug(title)
            suffix = 0
            while slug in slugs:
                suffix += 1
                slug = f"{base}-{suffix}"
            slugs.add(slug)
        previous = "" if title else line.strip()
        line = CODE.sub("code", line)
        doc.feed(line + "\n")
        for start in re.finditer(r"(?<!\\)\]\(", line):
            prefix = line[:start.start()]
            if "[" not in prefix:
                continue
            match = INLINE.match(line, start.start())
            if not match:
                doc.warnings.append((number, "check malformed or unsupported link destination"))
                continue
            image = bool(re.search(r"!\[[^\]]*$", prefix))
            doc.links.append((number, match[1].strip("<>"), image))
        definition = DEFINITION.match(line)
        if definition:
            definitions.setdefault(label(definition[1]), (number, definition[2].strip("<>")))
        for match in REFERENCE.finditer(line):
            references.append((number, label(match[3] or match[2]), bool(match[1])))
    doc.close()
    doc.anchors.update(slugs)
    image_refs = set()
    for number, name, image in references:
        if name not in definitions:
            doc.errors.append((number, f"undefined reference [{name}]"))
        if image:
            image_refs.add(name)
    for name, (number, raw) in definitions.items():
        doc.links.append((number, raw, name in image_refs))
    return doc


def inside(root: Path, path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("path leaves the project")
    return resolved


def check(root: Path, source: Path, raw: str, image: bool) -> str:
    raw = re.sub(r"\\([()])", r"\1", unescape(raw).strip())
    if not raw:
        raise ValueError("empty destination")
    url = urlsplit(raw)
    if url.scheme == "file" or re.match(r"^[A-Za-z]:[\\/]", raw):
        raise ValueError("machine-specific path")
    if url.scheme or url.netloc:
        return "external"
    path = unquote(url.path)
    if path.startswith("~/") or "\\" in path:
        raise ValueError("use a document-relative path or verify the site's route separately")
    # GitHub resolves a leading slash against the repository, never the host filesystem.
    base = root if path.startswith("/") else source.parent
    target = inside(root, base / path.lstrip("/")) if path else source
    if not target.exists():
        raise ValueError(f"missing target {path}")
    if image and (not path or not target.is_file()):
        raise ValueError("expected a local image file")
    if url.fragment and target.is_file() and target.suffix.lower() in MARKDOWN:
        fragment = unquote(url.fragment)
        if fragment not in parse(target).anchors:
            raise ValueError(f"missing anchor #{fragment} in {target.relative_to(root)}")
    return "local"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Checks inline links, reference definitions, HTML anchors and images, "
        "and common Markdown heading IDs. Review custom syntax in the project's renderer.",
    )
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="project root (default: current directory)")
    parser.add_argument("files", type=Path, nargs="+", help="Markdown files relative to the project root")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("project root must be a directory")
    local = external = warnings = errors = 0
    for file in args.files:
        try:
            source = inside(root, root / file)
            if not source.is_file() or source.suffix.lower() not in MARKDOWN:
                raise ValueError("expected a Markdown file")
            document = parse(source)
        except (OSError, RuntimeError, ValueError) as exc:
            errors += 1
            print(f"ERROR {file} {exc}")
            continue
        for number, message in document.warnings:
            warnings += 1
            print(f"WARN {file}:{number} {message}")
        for number, message in document.errors:
            errors += 1
            print(f"ERROR {file}:{number} {message}")
        for number, raw, image in sorted(document.links):
            try:
                if check(root, source, raw, image) == "external":
                    external += 1
                else:
                    local += 1
            except (OSError, RuntimeError, ValueError) as exc:
                errors += 1
                print(f"ERROR {file}:{number} {exc}")
    print(f"{local} local targets OK, {external} external skipped, {warnings} warnings, {errors} errors")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
