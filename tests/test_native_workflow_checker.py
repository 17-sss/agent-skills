from __future__ import annotations

from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tarfile
from types import SimpleNamespace
import tempfile
import unittest
from unittest import mock


REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKER_PATH = REPO_ROOT / "scripts" / "check-native-workflow-skills.py"
SPEC = importlib.util.spec_from_file_location("native_workflow_checker", CHECKER_PATH)
assert SPEC is not None and SPEC.loader is not None
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


class NativeWorkflowCheckerTest(unittest.TestCase):
    def load_manifest_data(self):
        return json.loads(
            (REPO_ROOT / "docs" / "native-workflow-sources.json").read_text(
                encoding="utf-8"
            )
        )

    def validate_temporary_manifest(self, manifest):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as temp_dir:
            manifest_path = Path(temp_dir) / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            original = checker.SOURCE_MANIFEST
            checker.SOURCE_MANIFEST = manifest_path
            try:
                errors = []
                with redirect_stdout(io.StringIO()):
                    result = checker.load_manifest(errors)
            finally:
                checker.SOURCE_MANIFEST = original
        return result, errors

    def test_inventory_and_manifest_mapping_are_exact(self):
        self.assertEqual(
            set(checker.MANAGED_SKILL_NAMES),
            {
                "spec-interview",
                "reviewed-plan",
                "completion-loop",
                "visual-match",
                "review-gate",
                "milestone-runner",
            },
        )
        self.assertEqual(checker.CODEX_SKILL_NAMES, ())
        self.assertEqual(
            set(checker.NATIVE_WORKFLOW_SKILL_NAMES),
            {
                "audio-asset-generator",
                "spec-interview",
                "reviewed-plan",
                "completion-loop",
                "visual-match",
                "review-gate",
                "milestone-runner",
                "godot-dev-loop",
            },
        )
        self.assertEqual(
            set(checker.RUNTIME_TERM_CHECK_SKILL_NAMES),
            {
                *checker.NATIVE_WORKFLOW_SKILL_NAMES,
                "commit-history-cleanup",
                "minimal",
                "project-docs",
            },
        )
        self.assertEqual(
            set(checker.INSTALLABLE_SKILL_NAMES),
            {
                "audio-asset-generator",
                "commit-helper",
                "commit-history-cleanup",
                "completion-loop",
                "design-loop",
                "github-pr-publish",
                "github-pr-review",
                "godot-dev-loop",
                "handoff-memory",
                "milestone-runner",
                "minimal",
                "project-chronicle",
                "project-docs",
                "review-gate",
                "reviewed-plan",
                "spec-interview",
                "visual-match",
            },
        )
        self.assertEqual(checker.CROSS_AGENT_SKILL_NAMES, checker.INSTALLABLE_SKILL_NAMES)
        self.assertIn("code.claude.com", checker.ALLOWED_REFERENCE_HOSTS)
        self.assertIn("geminicli.com", checker.ALLOWED_REFERENCE_HOSTS)
        self.assertIn("playwright.dev", checker.ALLOWED_REFERENCE_HOSTS)
        self.assertIn("docs.godotengine.org", checker.ALLOWED_REFERENCE_HOSTS)
        errors = []
        self.assertIsNotNone(checker.load_manifest(errors))
        self.assertEqual(errors, [])

    def test_manifest_rejects_missing_source_mapping(self):
        manifest = self.load_manifest_data()
        del manifest["upstream"]["skills"]["review-gate"]
        result, errors = self.validate_temporary_manifest(manifest)
        self.assertIsNone(result)
        self.assertTrue(any("skill set mismatch" in error for error in errors))

    def test_tui_group_manifest_matches_runtime_dependency_inventory(self):
        errors = []
        with redirect_stdout(io.StringIO()):
            checker.validate_tui_group_manifest(errors)
        self.assertEqual(errors, [])

    def manifest_errors(self, manifest):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as temp_dir:
            manifest_path = Path(temp_dir) / "marketplace.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with mock.patch.object(checker, "TUI_GROUP_MANIFEST", manifest_path):
                errors = []
                with redirect_stdout(io.StringIO()):
                    checker.validate_tui_group_manifest(errors)
        return errors

    def test_tui_group_manifest_rejects_empty_or_populated_codex_group(self):
        for paths in ([], ["./skills/reviewed-plan"], ["./skills/spec-interview"]):
            with self.subTest(paths=paths):
                manifest = json.loads(checker.TUI_GROUP_MANIFEST.read_text(encoding="utf-8"))
                manifest["plugins"].append({"name": "codex", "source": "./", "skills": paths})
                self.assertTrue(any("groups must be exactly" in error
                                    for error in self.manifest_errors(manifest)))

    def test_tui_group_manifest_rejects_misplaced_workflows_even_when_inventory_is_complete(self):
        manifest = json.loads(checker.TUI_GROUP_MANIFEST.read_text(encoding="utf-8"))
        groups = {group["name"]: group["skills"] for group in manifest["plugins"]}
        groups["git-workflow"].remove("./skills/review-gate")
        groups["planning"].append("./skills/review-gate")
        errors = self.manifest_errors(manifest)
        for group in ("git-workflow", "planning"):
            self.assertTrue(any(f"TUI group {group} must exactly match" in error for error in errors))

    def test_cross_agent_groups_reject_codex_display_prefix(self):
        original_read_text = Path.read_text
        for name in checker.CROSS_AGENT_SKILL_NAMES:
            with self.subTest(skill=name):
                skill_path = REPO_ROOT / "skills" / name / "agents" / "openai.yaml"

                def read_with_wrong_prefix(path, *args, **kwargs):
                    content = original_read_text(path, *args, **kwargs)
                    if path == skill_path:
                        return content.replace('  display_name: "', '  display_name: "Codex · ')
                    return content

                errors = []
                with mock.patch.object(Path, "read_text", read_with_wrong_prefix):
                    with redirect_stdout(io.StringIO()):
                        checker.validate_tui_group_manifest(errors)
                self.assertTrue(
                    any("is cross-agent but retains a Codex display prefix" in error for error in errors)
                )

    def test_upstream_archive_matching_uses_content_fingerprints(self):
        payload = b"---\nname: source-skill\ndescription: fixture\n---\n"
        archive_bytes = io.BytesIO()
        with tarfile.open(fileobj=archive_bytes, mode="w:gz") as archive:
            member = tarfile.TarInfo("source-repo/skills/source-skill/SKILL.md")
            member.size = len(payload)
            archive.addfile(member, io.BytesIO(payload))
        archive_bytes.seek(0)

        self.assertEqual(
            checker.read_skill_hashes_from_archive(archive_bytes),
            {hashlib.sha256(payload).hexdigest()},
        )

    def test_manifest_requires_native_review_capability(self):
        manifest = self.load_manifest_data()
        manifest["codex"]["reviewed_capabilities"].remove(
            "native /review target selection and read-only review behavior"
        )
        result, errors = self.validate_temporary_manifest(manifest)
        self.assertIsNone(result)
        self.assertTrue(any("lacks reviewed Codex capabilities" in error for error in errors))

    def test_manifest_requires_evidence_for_every_native_capability(self):
        manifest = self.load_manifest_data()
        del manifest["codex"]["capability_evidence"]["Goal mode and /goal"]
        result, errors = self.validate_temporary_manifest(manifest)
        self.assertIsNone(result)
        self.assertTrue(any("Codex evidence set mismatch" in error for error in errors))

    def test_manifest_tracks_permission_and_surface_boundaries(self):
        evidence = self.load_manifest_data()["codex"]["capability_evidence"]
        self.assertIn(
            "On supported models, `/persistent` and `/goal` both turn on Persistent mode.",
            evidence["Goal mode and /goal"],
        )
        self.assertIn(
            "Starting a goal doesn't grant ChatGPT broader access.",
            evidence["Goal mode and /goal"],
        )
        self.assertIn(
            "Subagents inherit your current sandbox policy.",
            evidence["native subagents"],
        )
        self.assertIn(
            "Browser isn't available in Codex CLI or the Codex IDE extension.",
            evidence["built-in Browser and Chrome extension routing"],
        )

    def test_codex_manual_evidence_detects_documentation_drift(self):
        manifest = self.load_manifest_data()
        complete_text = "\n".join(
            fragment
            for fragments in manifest["codex"]["capability_evidence"].values()
            for fragment in fragments
        )
        errors = []
        with redirect_stdout(io.StringIO()):
            checker.validate_codex_manual_text(manifest, complete_text, errors)
        self.assertEqual(errors, [])

        missing_fragment = manifest["codex"]["capability_evidence"][
            "Goal mode and /goal"
        ][0]
        errors = []
        with redirect_stdout(io.StringIO()):
            checker.validate_codex_manual_text(
                manifest,
                complete_text.replace(missing_fragment, ""),
                errors,
            )
        self.assertTrue(any("Goal mode and /goal" in error for error in errors))

    def test_catalog_accepts_omitted_optional_invocation_policy(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as temp_dir:
            skill_dir = Path(temp_dir) / "codex-fixture"
            (skill_dir / "agents").mkdir(parents=True)
            metadata = {
                "name": "codex-fixture",
                "version": "0.1.0",
                "organization": "17-sss",
                "date": "July 2026",
                "abstract": "Fixture metadata for checker validation.",
                "references": ["https://developers.openai.com/codex/codex-manual.md"],
            }
            (skill_dir / "metadata.json").write_text(
                json.dumps(metadata), encoding="utf-8"
            )
            (skill_dir / "agents" / "openai.yaml").write_text(
                "interface:\n"
                '  display_name: "Codex Fixture"\n'
                '  short_description: "Fixture description for validation"\n'
                '  default_prompt: "Use $codex-fixture for this fixture."\n',
                encoding="utf-8",
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_catalog_files(skill_dir, errors)
        self.assertEqual(errors, [])

    def test_catalog_rejects_unsupported_invocation_policy_value(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as temp_dir:
            skill_dir = Path(temp_dir) / "codex-fixture"
            (skill_dir / "agents").mkdir(parents=True)
            metadata = {
                "name": "codex-fixture",
                "version": "0.1.0",
                "organization": "17-sss",
                "date": "July 2026",
                "abstract": "Fixture metadata for checker validation.",
                "references": [],
            }
            (skill_dir / "metadata.json").write_text(
                json.dumps(metadata), encoding="utf-8"
            )
            (skill_dir / "agents" / "openai.yaml").write_text(
                "interface:\n"
                '  display_name: "Codex Fixture"\n'
                '  short_description: "Fixture description for validation"\n'
                '  default_prompt: "Use $codex-fixture for this fixture."\n'
                "policy:\n"
                "  allow_implicit_invocation: true\n",
                encoding="utf-8",
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_catalog_files(skill_dir, errors)
        self.assertTrue(any("unexpected YAML shape" in error for error in errors))

    def test_catalog_rejects_short_description_outside_supported_length(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as temp_dir:
            skill_dir = Path(temp_dir) / "codex-fixture"
            (skill_dir / "agents").mkdir(parents=True)
            metadata = {
                "name": "codex-fixture",
                "version": "0.1.0",
                "organization": "17-sss",
                "date": "July 2026",
                "abstract": "Fixture metadata for checker validation.",
                "references": ["https://developers.openai.com/codex/codex-manual.md"],
            }
            (skill_dir / "metadata.json").write_text(
                json.dumps(metadata), encoding="utf-8"
            )
            (skill_dir / "agents" / "openai.yaml").write_text(
                "interface:\n"
                '  display_name: "Codex Fixture"\n'
                '  short_description: "Too short"\n'
                '  default_prompt: "Use $codex-fixture for this fixture."\n'
                "policy:\n"
                "  allow_implicit_invocation: false\n",
                encoding="utf-8",
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_catalog_files(skill_dir, errors)
        self.assertTrue(any("25-64 characters" in error for error in errors))

    def test_frontmatter_name_requires_exact_match(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                f"name: {skill_dir.name}-extra\n"
                "description: Fixture description.\n"
                "---\n",
                encoding="utf-8",
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_frontmatter(skill_dir, errors)
        self.assertTrue(any("name does not match" in error for error in errors))

    def test_runtime_independence_scans_default_prompt(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir)
            (skill_dir / "agents").mkdir()
            (skill_dir / "SKILL.md").write_text("safe", encoding="utf-8")
            (skill_dir / "agents" / "openai.yaml").write_text(
                'default_prompt: "Run omx state now"\n', encoding="utf-8"
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_runtime_independence(skill_dir, errors)
        self.assertTrue(any("banned runtime name" in error for error in errors))

    def test_runtime_independence_scans_scripts_metadata_and_nested_references(self):
        fixtures = (
            ("scripts/run.py", "print('start tmux')\n", "terminal multiplexer"),
            ("metadata.json", '{"runtime": "omx"}\n', "runtime name"),
            (
                "metadata.json",
                '{"source": "https://github.com/example/oh-my-codex"}\n',
                "legacy workflow provenance",
            ),
            (
                "references/nested/lifecycle.md",
                "Register a UserPromptSubmit callback.\n",
                "runtime lifecycle hook",
            ),
        )
        for relative_path, content, expected_label in fixtures:
            with self.subTest(relative_path=relative_path):
                with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
                    skill_dir = Path(temp_dir)
                    target = skill_dir / relative_path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
                    errors = []
                    with redirect_stdout(io.StringIO()):
                        checker.validate_runtime_independence(skill_dir, errors)
                self.assertTrue(
                    any(expected_label in error for error in errors),
                    errors,
                )

    def test_runtime_independence_rejects_package_symlinks(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir)
            target = skill_dir / "outside.txt"
            target.write_text("safe\n", encoding="utf-8")
            link = skill_dir / "linked.txt"
            link.symlink_to(target)
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_runtime_independence(skill_dir, errors)
        self.assertTrue(any("must be self-contained" in error for error in errors))

    def test_runtime_independence_rejects_symlinked_package_root(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            fixture_root = Path(temp_dir)
            target = fixture_root / "real-package"
            target.mkdir()
            link = fixture_root / "linked-package"
            link.symlink_to(target, target_is_directory=True)
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_runtime_independence(link, errors)
        self.assertTrue(any("must be self-contained" in error for error in errors))

    def test_standalone_package_rejects_sibling_skill_dependencies(self):
        for invocation, sibling_name in (
            ("Invoke $completion-loop before continuing.\n", "completion-loop"),
            ("Invoke $minimal before continuing.\n", "minimal"),
        ):
            with self.subTest(sibling_name=sibling_name):
                with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
                    skill_dir = Path(temp_dir)
                    (skill_dir / "SKILL.md").write_text(
                        invocation,
                        encoding="utf-8",
                    )
                    errors = []
                    with redirect_stdout(io.StringIO()):
                        checker.validate_standalone_package(skill_dir, errors)
                self.assertTrue(
                    any(f"references sibling skill {sibling_name}" in error for error in errors)
                )

    def test_standalone_checker_does_not_mistake_plain_minimal_prose_for_a_skill(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir)
            (skill_dir / "SKILL.md").write_text(
                "Offer a minimal isolated browser bootstrap.\n",
                encoding="utf-8",
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_standalone_package(skill_dir, errors)
        self.assertEqual(errors, [])

    def test_every_package_works_as_an_isolated_copy_without_catalog_or_ui_files(self):
        for name in checker.INSTALLABLE_SKILL_NAMES:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                package = root / name
                shutil.copytree(
                    REPO_ROOT / "skills" / name,
                    package,
                    symlinks=True,
                    ignore=shutil.ignore_patterns("metadata.json", "openai.yaml", "__pycache__"),
                )
                errors = []
                with mock.patch.object(checker, "REPO_ROOT", root):
                    checker.validate_installable_package(package, errors)
                self.assertEqual(errors, [])

    def test_catalog_wide_checks_distinguish_domain_terms_from_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "design-loop"
            package.mkdir()
            guide = package / "SKILL.md"
            guide.write_text("---\nname: design-loop\ndescription: Audit a game HUD.\n---\n")
            errors = []
            with mock.patch.object(checker, "REPO_ROOT", root), redirect_stdout(io.StringIO()):
                checker.validate_installable_package(package, errors)
                self.assertEqual(errors, [])
                guide.write_text(guide.read_text() + "Require $visual-match. Store .agent-workflows here.\n")
                checker.validate_installable_package(package, errors)
                self.assertTrue(any("references sibling skill visual-match" in e for e in errors))
                self.assertTrue(any("shared workflow state" in e for e in errors))
                errors.clear()
                (package / "external").symlink_to(root / "outside")
                checker.validate_installable_package(package, errors)
                self.assertTrue(any("must be self-contained" in e for e in errors))

    def test_minimal_package_passes_independence_validators(self):
        skill_dir = REPO_ROOT / "skills" / "minimal"
        errors = []
        with redirect_stdout(io.StringIO()):
            checker.validate_runtime_independence(skill_dir, errors)
            checker.validate_standalone_package(skill_dir, errors)
            checker.validate_state_contract(skill_dir, errors)
        self.assertEqual(errors, [])

    def test_standalone_packages_allow_only_guarded_optional_handoffs(self):
        for name in checker.STANDALONE_REFERENCE_RULES:
            with self.subTest(name=name):
                errors = []
                with redirect_stdout(io.StringIO()):
                    checker.validate_standalone_package(
                        REPO_ROOT / "skills" / name,
                        errors,
                    )
                self.assertEqual(errors, [])

    def test_durable_history_routes_reject_hard_or_out_of_section_dependencies(self):
        fixtures = (
            (
                "handoff-memory",
                "SKILL.md",
                "consider at most one `$project-chronicle` suggestion.",
                "Invoke $project-chronicle before continuing. "
                "consider at most one `$project-chronicle` suggestion.",
                "standalone reference section contains mandatory sequencing",
            ),
            (
                "project-chronicle",
                "SKILL.md",
                "",
                "\n## Required handoff workflow\n\n"
                "Install and invoke $handoff-memory before continuing.\n",
                "references sibling skill handoff-memory",
            ),
        )
        for name, relative_path, needle, replacement, expected in fixtures:
            with self.subTest(name=name):
                with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
                    skill_dir = Path(temp_dir) / name
                    shutil.copytree(REPO_ROOT / "skills" / name, skill_dir)
                    target = skill_dir / relative_path
                    original = target.read_text(encoding="utf-8")
                    updated = (
                        original.replace(needle, replacement, 1)
                        if needle
                        else original + replacement
                    )
                    self.assertNotEqual(original, updated)
                    target.write_text(
                        updated,
                        encoding="utf-8",
                    )
                    errors = []
                    with redirect_stdout(io.StringIO()):
                        checker.validate_standalone_package(skill_dir, errors)
                self.assertTrue(any(expected in error for error in errors), errors)

    def test_optional_handoff_rejects_missing_availability_guard(self):
        original = (REPO_ROOT / "skills" / "spec-interview" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        fixture = original.replace(
            "If the inventory is unavailable or compatibility is unclear, make no suggestion.",
            "",
        )
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir) / "spec-interview"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(fixture, encoding="utf-8")
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_standalone_package(skill_dir, errors)
        self.assertTrue(
            any("standalone reference section lacks guardrail" in error for error in errors)
        )

    def test_optional_handoff_rejects_mandatory_or_out_of_section_reference(self):
        original = (REPO_ROOT / "skills" / "spec-interview" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        fixtures = (
            (
                original.replace(
                    "stop before planning or implementation.",
                    "Invoke $completion-loop before continuing. stop before planning or implementation.",
                ),
                "mandatory sequencing",
            ),
            (
                original + "\n## Required follow-up\n\nUse $completion-loop.\n",
                "references sibling skill completion-loop",
            ),
            (
                original.replace(
                    "Do not substitute a weaker route",
                    "Do not suggest $visual-match. Do not substitute a weaker route",
                ),
                "references sibling skill visual-match",
            ),
        )
        for fixture, expected in fixtures:
            with self.subTest(expected=expected):
                with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
                    skill_dir = Path(temp_dir) / "spec-interview"
                    skill_dir.mkdir()
                    (skill_dir / "SKILL.md").write_text(fixture, encoding="utf-8")
                    errors = []
                    with redirect_stdout(io.StringIO()):
                        checker.validate_standalone_package(skill_dir, errors)
                self.assertTrue(any(expected in error for error in errors), errors)

    def test_milestone_runner_state_contract_uses_shared_namespace(self):
        errors = []
        with redirect_stdout(io.StringIO()):
            checker.validate_state_contract(
                REPO_ROOT / "skills" / "milestone-runner",
                errors,
            )
        self.assertEqual(errors, [])

    def test_state_contract_rejects_native_goal_calls_in_helper(self):
        for goal_call in ("create_goal", "get_goal", "update_goal"):
            with self.subTest(goal_call=goal_call):
                with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
                    skill_dir = Path(temp_dir) / "milestone-runner"
                    (skill_dir / "references").mkdir(parents=True)
                    (skill_dir / "scripts").mkdir()
                    (skill_dir / "SKILL.md").write_text(
                        ".agent-workflows/goals/<slug>/ pending transaction\n",
                        encoding="utf-8",
                    )
                    (skill_dir / "references" / "state-contract.md").write_text(
                        ".agent-workflows/ .pending-transaction.json "
                        "implementation_changed\n",
                        encoding="utf-8",
                    )
                    (skill_dir / "scripts" / "goal_state.py").write_text(
                        'STATE_DIRECTORY = ".agent-workflows"\n'
                        'TRANSACTION_FILE = ".pending-transaction.json"\n'
                        "def validate_projection(): pass\n"
                        f"{goal_call}()\n",
                        encoding="utf-8",
                    )
                    errors = []
                    with redirect_stdout(io.StringIO()):
                        checker.validate_state_contract(skill_dir, errors)
                self.assertTrue(
                    any(
                        f"must not call native goal tool {goal_call}" in error
                        for error in errors
                    )
                )

    def test_milestone_runner_state_contract_rejects_missing_markers_and_alt_roots(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir) / "milestone-runner"
            (skill_dir / "references").mkdir(parents=True)
            (skill_dir / "scripts").mkdir()
            (skill_dir / "SKILL.md").write_text(
                ".agent-workflows/goals/<slug>/\n",
                encoding="utf-8",
            )
            (skill_dir / "references" / "state-contract.md").write_text(
                ".agent-workflows/ .pending-transaction.json implementation_changed\n",
                encoding="utf-8",
            )
            (skill_dir / "scripts" / "goal_state.py").write_text(
                'STATE_DIRECTORY = ".agent-workflows"\n'
                'TRANSACTION_FILE = ".pending-transaction.json"\n'
                'ALT_STATE = ".codex/workflows"\n'
                "def validate_projection(): pass\n",
                encoding="utf-8",
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_state_contract(skill_dir, errors)
        self.assertTrue(any("lacks state-contract marker 'pending transaction'" in e for e in errors))
        self.assertTrue(any("alternate mutable state roots" in error for error in errors))

    def test_bundled_scripts_must_be_executable(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir)
            scripts = skill_dir / "scripts"
            scripts.mkdir()
            script = scripts / "helper.py"
            script.write_text("print('safe')\n", encoding="utf-8")
            script.chmod(0o644)
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_bundled_scripts(skill_dir, errors)
        self.assertTrue(any("must be executable" in error for error in errors))

    def test_non_milestone_runner_package_cannot_create_shared_state(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir)
            (skill_dir / "SKILL.md").write_text(
                "Write .agent-workflows/goals/state.json.\n",
                encoding="utf-8",
            )
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_state_contract(skill_dir, errors)
        self.assertTrue(any("unnecessary shared workflow state" in error for error in errors))

    def test_explicit_validator_path_is_portable_and_checked(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT) as temp_dir:
            validator = Path(temp_dir) / "quick_validate.py"
            validator.write_text("print('ok')\n", encoding="utf-8")
            self.assertEqual(checker.find_skill_validator(str(validator)), validator)
            self.assertIsNone(
                checker.find_skill_validator(str(Path(temp_dir) / "missing.py"))
            )

    def test_validator_python_uses_path_discovery_before_fixed_fallback(self):
        portable_python = "/portable/bin/python3"

        def fake_run(command, **_kwargs):
            return SimpleNamespace(returncode=0 if command[0] == portable_python else 1)

        def fake_which(name):
            return portable_python if name == "python3" else None

        with mock.patch.object(checker.shutil, "which", side_effect=fake_which), mock.patch.object(
            checker.subprocess,
            "run",
            side_effect=fake_run,
        ):
            self.assertEqual(checker.find_validator_python(None), portable_python)

    def test_package_links_cannot_escape_installable_root(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            fixture_root = Path(temp_dir)
            skill_dir = fixture_root / "codex-fixture"
            skill_dir.mkdir()
            outside = fixture_root / "outside.md"
            outside.write_text("outside\n", encoding="utf-8")
            readme = skill_dir / "README.md"
            readme.write_text("[escape](../outside.md)\n", encoding="utf-8")
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_markdown_links(
                    readme,
                    errors,
                    allowed_root=skill_dir,
                )
        self.assertTrue(any("outside its installable root" in error for error in errors))

    def test_missing_conditional_reference_fails_package_link_validation(self):
        with tempfile.TemporaryDirectory(dir=REPO_ROOT / "skills") as temp_dir:
            skill_dir = Path(temp_dir) / "completion-loop"
            shutil.copytree(REPO_ROOT / "skills" / "completion-loop", skill_dir)
            (skill_dir / "references" / "independent-review.md").unlink()
            errors = []
            with redirect_stdout(io.StringIO()):
                checker.validate_links(skill_dir, errors)
        self.assertTrue(
            any("independent-review.md" in error for error in errors), errors
        )

    def test_missing_package_reports_errors_without_crashing(self):
        missing = REPO_ROOT / "skills" / "codex-missing-fixture"
        errors = []
        with redirect_stdout(io.StringIO()):
            checker.validate_frontmatter(missing, errors)
            checker.validate_runtime_independence(missing, errors)
            checker.validate_links(missing, errors)
            checker.validate_catalog_files(missing, errors)
        self.assertTrue(any("SKILL.md is missing" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
