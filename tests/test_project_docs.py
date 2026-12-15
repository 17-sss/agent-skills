"""Exercise the installed helper against disposable projects, without a renderer or network."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "project-docs"


class ProjectDocsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "test project"
        self.root.mkdir()
        package = shutil.copytree(SKILL, self.base / "standalone skill")
        self.checker = package / "scripts" / "check_docs.py"

    def put(self, name, contents):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        return path

    def check(self, *files, status=0):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(self.checker), "--root", str(self.root), *files],
            cwd=self.base, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def test_single_readme_needs_no_docs_tree_and_ignores_examples(self):
        readme = self.put("README.md", """# Example
[Try it](#quick-start)
## Quick start
~~~md
[unavailable](bad.md)
~~~
````markdown
```sh
```
![a sample](not-real.png)
````
See `[example](broken.md)`.
<!--
[comment](old.md)
-->
""")
        before = readme.read_bytes()
        self.assertIn("1 local targets OK", self.check("README.md"))
        self.assertEqual(list(self.root.iterdir()), [readme])
        self.assertEqual(readme.read_bytes(), before)

    def test_translation_switches_and_shared_screenshot_survive_a_move(self):
        self.put("README.md", """# Editor
<a href="docs/readme/README.ko.md#예제-열기">한국어</a>
![Preview](assets/editor%20v2.png "Preview")
""")
        self.put("docs/readme/README.ko.md", """[English](../../README.md#editor)
## 예제 열기
![예제][preview]
[preview]: <../../assets/editor v2.png>
""")
        screenshot = self.put("assets/editor v2.png", "fixture")
        files = ("README.md", "docs/readme/README.ko.md")
        self.assertIn("4 local targets OK", self.check(*files))
        screenshot.rename(screenshot.with_name("replacement.png"))
        broken = self.check(*files, status=1)
        self.assertIn("README.md:3", broken)
        self.assertIn("docs/readme/README.ko.md:4", broken)
        for name in files:
            text = (self.root / name).read_text(encoding="utf-8")
            self.put(name, text.replace("editor%20v2", "replacement").replace("editor v2", "replacement"))
        self.assertIn("4 local targets OK", self.check(*files))

    def test_footnotes_check_embedded_links_and_resolve_repository_paths(self):
        self.put("docs/intro.md", """Follow the instructions.[^context]

[^context]: Consult the [notes](/README.md#notes) before migrating.
""")
        source = self.put("README.md", "# Notes\n")
        self.assertIn("1 local targets OK", self.check("docs/intro.md"))
        source.write_text("# Changes\n", encoding="utf-8")
        self.assertIn("docs/intro.md:3", self.check("docs/intro.md", status=1))

    def test_links_to_specific_sections_resolve_before_a_rename(self):
        self.put("README.md", """[Setup](docs/cli.md?ref=home#install-tools)
[Options](docs/cli.md#%EC%84%A4%EC%A0%95-1)
[Named](docs/cli.md#old-config)
[User](docs/cli.md#load_file)
""")
        page = self.put("docs/cli.md", """Install tools
=============
## 설정
## 설정
<a name="old-config"></a>
## `load_file`
""")
        self.assertIn("4 local targets OK", self.check("README.md"))
        page.write_text("## Install tools\n## 설정\n## load_file\n", encoding="utf-8")
        output = self.check("README.md", status=1)
        self.assertIn("README.md:2", output)
        self.assertIn("README.md:3", output)
        self.assertIn("2 errors", output)

    def test_linked_images_check_both_targets_and_allow_decorative_alt(self):
        self.put("assets/icon(2).svg", "<svg/>")
        self.put("README.md", """[![View](assets/icon(2).svg)](missing.md)
<img src="assets/missing.png" alt="Preview">
![](assets/icon(2).svg)
<img src='assets/icon(2).svg' alt="">
""")
        output = self.check("README.md", status=1)
        self.assertIn("missing.md", output)
        self.assertIn("assets/missing.png", output)
        self.assertIn("3 local targets OK", output)
        self.assertIn("0 warnings", output)

    def test_image_needs_a_file_and_an_explicit_reference_needs_a_definition(self):
        self.put("assets/README.md", "# Credits")
        self.put("README.md", """[Browse](assets/)
![Bad](assets/)
<img alt="No source">
![No definition][missing]
![Directory][]
[Directory]: assets/
""")
        output = self.check("README.md", status=1)
        for line in (2, 3, 4, 6):
            self.assertIn(f"README.md:{line}", output)
        self.assertIn("4 errors", output)
        self.assertIn("1 local targets OK", output)

    def test_unverified_markup_and_missing_alt_are_reported(self):
        self.put("badge.svg", "<svg/>")
        self.put("README.md", """![image](assets/file with spaces.png)
<img src="badge.svg">
""")
        output = self.check("README.md")
        self.assertIn("WARN README.md:1", output)
        self.assertIn("WARN README.md:2", output)
        self.assertIn("2 warnings", output)

    def test_outside_paths_and_machine_specific_links_fail_even_when_present(self):
        outside = self.base / "outside.md"
        outside.write_text("# Private\n", encoding="utf-8")
        self.put("README.md", f"""[Relative](../outside.md)
[Encoded](%2e%2e/outside.md)
[Absolute]({outside.as_uri()})
[Windows](C:/outside.md)
[Home](~/outside.md)
""")
        self.assertIn("5 errors", self.check("README.md", status=1))
        self.assertIn("leaves the project", self.check("../outside.md", status=1))

    def test_symlinks_cannot_redirect_a_checked_page_outside_the_project(self):
        outside = self.base / "another.md"
        outside.write_text("# Intro", encoding="utf-8")
        (self.root / "guide.md").symlink_to(outside)
        self.put("README.md", "[Guide](guide.md#intro)\n")
        self.assertIn("leaves the project", self.check("README.md", status=1))
        self.assertIn("leaves the project", self.check("guide.md", status=1))

    def test_only_requested_files_are_scanned_and_remote_urls_are_skipped(self):
        self.put("docs/guide.md", "# Guide\n[Stale](old.md)\n")
        self.put("README.md", """[Guide](docs/guide.md#guide)
![Remote](https://example.invalid/image.png?key=fictional)
[Mail](mailto:contact@example.invalid)
""")
        output = self.check("README.md")
        self.assertNotIn("fictional", output)
        self.assertIn("2 external skipped", output)
        self.assertIn("docs/guide.md:2", self.check("README.md", "docs/guide.md", status=1))


if __name__ == "__main__":
    unittest.main()
