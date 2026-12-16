from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "skills" / "milestone-runner" / "scripts" / "goal_state.py"
SPEC = importlib.util.spec_from_file_location("milestone_runner_state", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
state_helper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(state_helper)


def goal(goal_id: str, title: str) -> dict[str, object]:
    return {
        "id": goal_id,
        "title": title,
        "objective": f"Complete {title.lower()}.",
        "acceptance_criteria": [f"{title} is complete."],
        "verification": [f"Verify {title.lower()}."],
    }


def initial_spec() -> dict[str, object]:
    return {
        "objective": "Complete the durable migration safely.",
        "constraints": ["Preserve existing behavior."],
        "verification": ["All migration checks pass."],
        "goals": [goal("G001", "Contract tests"), goal("G002", "Implementation")],
    }


def completion_evidence() -> dict[str, object]:
    return {
        "summary": "The goal is complete.",
        "artifacts": ["tests/result.txt"],
        "checks": [
            {
                "name": "focused check",
                "status": "passed",
                "evidence": "1 check passed",
            }
        ],
        "residual_risks": [],
    }


def blocker_evidence() -> dict[str, object]:
    return {
        "summary": "The external fixture is unavailable.",
        "blocker": "A credential-gated fixture is required.",
        "attempts": ["Checked local fixtures", "Checked recorded fixtures"],
        "needed_action": "Provide the fixture or authorize a replacement.",
    }


def quality_gate() -> dict[str, object]:
    return {
        "status": "passed",
        "implementation_changed": True,
        "requirements": [
            {
                "requirement": "Complete the durable migration safely.",
                "status": "proved",
                "evidence": "The final implementation satisfies the objective.",
            },
            {
                "requirement": "Preserve existing behavior.",
                "status": "proved",
                "evidence": "Regression checks passed.",
            },
            {
                "requirement": "Contract tests is complete.",
                "status": "proved",
                "evidence": "The contract-test checkpoint passed.",
            },
            {
                "requirement": "Implementation is complete.",
                "status": "proved",
                "evidence": "The implementation checkpoint passed.",
            },
        ],
        "verification": [
            {
                "name": "All migration checks pass.",
                "status": "passed",
                "evidence": "All migration checks passed.",
            },
            {
                "name": "Verify contract tests.",
                "status": "passed",
                "evidence": "The contract checks passed.",
            },
            {
                "name": "Verify implementation.",
                "status": "passed",
                "evidence": "The implementation checks passed.",
            },
        ],
        "review": {
            "status": "passed",
            "evidence": "Independent read-only review found no blocker.",
        },
        "residual_risks": [],
    }


class MilestoneRunnerStateTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.repo = Path(self.temporary.name)
        self.spec_path = self.write_json("spec.json", initial_spec())

    def tearDown(self):
        self.temporary.cleanup()

    def write_json(self, name: str, value: object) -> Path:
        path = self.repo / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def run_cli(self, *arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["AGENT_WORKFLOWS_NOW"] = "2026-07-20T00:00:00Z"
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo-root", str(self.repo), *arguments],
            text=True,
            capture_output=True,
            check=False,
            env=environment,
        )
        if check and result.returncode != 0:
            self.fail(f"command failed: {result.stderr}\n{result.stdout}")
        return result

    def payload(self, *arguments: str) -> dict[str, object]:
        return json.loads(self.run_cli(*arguments).stdout)

    def initialize(self) -> dict[str, object]:
        return self.payload("init", "--slug", "migration", "--spec", str(self.spec_path))

    def complete_goal(self, goal_id: str, revision: int, slug: str = "migration") -> int:
        started = self.payload(
            "start",
            "--slug",
            slug,
            "--expected-revision",
            str(revision),
            "--goal-id",
            goal_id,
        )
        evidence = self.write_json(f"{goal_id}-complete.json", completion_evidence())
        completed = self.payload(
            "checkpoint",
            "--slug",
            slug,
            "--expected-revision",
            str(started["revision"]),
            "--goal-id",
            goal_id,
            "--status",
            "complete",
            "--evidence-file",
            str(evidence),
        )
        return int(completed["revision"])

    def test_init_uses_only_the_agent_workflows_namespace(self):
        result = self.initialize()
        self.assertEqual(result["mode"], "goal")
        plan_dir = self.repo / ".agent-workflows" / "goals" / "migration"
        self.assertEqual(result["revision"], 1)
        self.assertTrue((plan_dir / "brief.md").is_file())
        self.assertTrue((plan_dir / "goals.json").is_file())
        self.assertTrue((plan_dir / "ledger.jsonl").is_file())
        self.assertFalse((self.repo / ".omx").exists())
        self.assertIn(".agent-workflows/goals/migration", result["aggregate_goal"])

    def test_brief_line_endings_do_not_change_the_stored_objective_or_proof(self):
        spec = initial_spec()
        spec.update(objective="첫 줄\r\n둘째 줄", constraints=["기존\r동작"], verification=["검증\r\n통과"])
        self.spec_path = self.write_json("spec.json", spec)
        directory = Path(self.initialize()["path"])
        self.payload("status", "--slug", "migration")
        plan = json.loads((directory / "goals.json").read_text())
        self.assertEqual(plan["objective"], spec["objective"])
        self.assertEqual(plan["constraints"], spec["constraints"])
        self.assertEqual(plan["global_verification"], spec["verification"])
        brief = directory / "brief.md"
        brief.write_bytes(brief.read_text().replace("\n", "\r\n").encode())
        self.payload("validate", "--slug", "migration")
        with self.assertRaisesRegex(state_helper.StateError, "objective does not match"):
            state_helper.completed_goal_snapshot({"objective": "첫 줄\n둘째 줄", "status": "complete"}, plan)

    def test_native_objective_keeps_outer_whitespace_through_gate_and_resume(self):
        objective = " \t첫 줄\r\n둘째 줄\u2028끝 \n"
        self.spec_path = self.write_json("spec.json", {**initial_spec(), "objective": objective})
        directory = Path(self.initialize()["path"])
        plan = directory / "goals.json"
        ledger = directory / "ledger.jsonl"
        self.assertEqual(json.loads(plan.read_text())["objective"], objective)
        revision = self.complete_goal("G002", self.complete_goal("G001", 1))
        before = plan.read_bytes(), ledger.read_bytes()
        gate = quality_gate()
        gate["requirements"][0]["requirement"] = objective.strip()
        gate_path = self.write_json("gate.json", gate)
        args = ("finalize", "--slug", "migration", "--expected-revision", str(revision),
                "--quality-gate-file", str(gate_path))
        rejected = self.run_cli(*args, "--check-only", check=False)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("does not prove required requirements", rejected.stderr)
        gate["requirements"][0]["requirement"] = objective
        self.write_json("gate.json", gate)
        self.assertTrue(self.payload(*args, "--check-only")["quality_gate_valid"])
        for mismatch in (objective.lstrip(), objective.rstrip(), objective.replace("\r\n", "\n")):
            snapshot = self.write_json("goal.json", {"objective": mismatch, "status": "complete"})
            rejected = self.run_cli(*args, "--goal-snapshot-file", str(snapshot), check=False)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("objective does not match", rejected.stderr)
        self.assertEqual((plan.read_bytes(), ledger.read_bytes()), before)

        proof = {"objective": objective, "status": "complete"}
        snapshot = self.write_json("goal.json", proof)
        self.assertEqual(self.payload(*args, "--goal-snapshot-file", str(snapshot))["status"], "complete")
        self.payload("validate", "--slug", "migration")
        stored = json.loads(plan.read_text())
        self.assertEqual(stored["final_gate"]["requirements"][0]["requirement"], objective)
        self.assertEqual(json.loads(ledger.read_text().splitlines()[-1])["details"]["native_goal"], proof)

    def test_blank_objective_and_inexact_gate_coverage_are_rejected(self):
        with self.assertRaisesRegex(state_helper.StateError, "objective must be a non-empty string"):
            state_helper.normalize_spec({**initial_spec(), "objective": " \t\r\n\u3000"})
        directory = Path(self.initialize()["path"])
        plan = json.loads((directory / "goals.json").read_text())
        gate = quality_gate()
        gate["requirements"][0]["requirement"] += " "
        with self.assertRaisesRegex(state_helper.StateError, "does not prove required requirements"):
            state_helper.validate_quality_gate(gate, plan)

    def test_padding_cannot_duplicate_proof_or_merge_distinct_requirements(self):
        spec = initial_spec()
        objective = spec["objective"]
        spec["objective"] = f" {objective}\n"
        self.spec_path = self.write_json("spec.json", spec)
        directory = Path(self.initialize()["path"])
        plan = json.loads((directory / "goals.json").read_text())
        gate = quality_gate()
        gate["requirements"][0]["requirement"] = plan["objective"]
        for label in (objective, plan["objective"], " " + plan["constraints"][0]):
            with self.subTest(duplicate=label):
                duplicate = {**gate["requirements"][0], "requirement": label}
                repeated = {**gate, "requirements": [*gate["requirements"], duplicate]}
                with self.assertRaisesRegex(state_helper.StateError, "must not contain duplicates"):
                    state_helper.validate_quality_gate(repeated, plan)
        plan["constraints"].append(objective)
        with self.assertRaisesRegex(state_helper.StateError, "does not prove required requirements"):
            state_helper.validate_quality_gate(gate, plan)
        gate["requirements"].append({**gate["requirements"][0], "requirement": objective})
        self.assertEqual(state_helper.validate_quality_gate(gate, plan), gate)

    def test_unicode_checkpoint_survives_resume_and_pending_recovery(self):
        directory = Path(self.initialize()["path"])
        self.payload("start", "--slug", "migration", "--expected-revision", "1")
        plan = directory / "goals.json"
        ledger = directory / "ledger.jsonl"
        previous_plan = plan.read_bytes()
        summary = "회귀\u2028테스트\u2029결과\u0085통과\r\n완료"
        evidence = self.write_json("done.json", {**completion_evidence(), "summary": summary})
        self.payload("checkpoint", "--slug", "migration", "--expected-revision", "2",
                     "--goal-id", "G001", "--status", "complete", "--evidence-file", str(evidence))
        self.assertEqual(self.payload("status", "--slug", "migration")["revision"], 3)
        entries = [json.loads(line) for line in ledger.read_text().splitlines()]
        self.assertEqual(entries[-1]["details"]["summary"], summary)

        # Older helpers wrote these Unicode characters literally inside each record.
        original = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in entries)
        ledger.write_bytes(original.encode())
        self.assertEqual(self.payload("validate", "--slug", "migration")["ledger_events"], 3)
        self.assertEqual(ledger.read_bytes(), original.encode())
        pending = directory / ".pending-transaction.json"
        pending.write_text(json.dumps({"schema_version": 1, "plan": json.loads(plan.read_text()),
                                       "ledger": entries}))
        plan.write_bytes(previous_plan)
        self.assertEqual(self.payload("status", "--slug", "migration")["current_goal"]["id"], "G002")
        self.assertFalse(pending.exists())
        self.assertEqual([json.loads(line) for line in ledger.read_text().splitlines()], entries)
        self.complete_goal("G002", 3)
        self.assertEqual(self.payload("validate", "--slug", "migration")["ledger_events"], 5)

    def test_ledger_rejects_physical_blank_lines(self):
        ledger = Path(self.initialize()["path"]) / "ledger.jsonl"
        ledger.write_bytes(ledger.read_bytes() + b"\r\n")
        result = self.run_cli("validate", "--slug", "migration", check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("ledger line 2 is empty", result.stderr)

    def test_cli_returns_utf8_json_even_with_ascii_stdout(self):
        spec = initial_spec()
        spec["goals"][0]["title"] = "검증할 목표"
        self.spec_path = self.write_json("spec.json", spec)
        with patch.dict(os.environ, PYTHONIOENCODING="ascii"):
            created = self.initialize()
            self.assertEqual(created["current_goal"]["title"], "검증할 목표")
            self.assertEqual(created, self.payload("status", "--slug", "migration"))

    def test_sequential_execution_and_revision_guard(self):
        self.initialize()
        wrong = self.run_cli(
            "start",
            "--slug",
            "migration",
            "--expected-revision",
            "1",
            "--goal-id",
            "G002",
            check=False,
        )
        self.assertEqual(wrong.returncode, 2)
        self.assertIn("next eligible goal is G001", wrong.stderr)

        revision = self.complete_goal("G001", 1)
        status = self.payload("status", "--slug", "migration")
        self.assertEqual(status["current_goal"]["id"], "G002")

        stale = self.run_cli(
            "start",
            "--slug",
            "migration",
            "--expected-revision",
            str(revision - 1),
            check=False,
        )
        self.assertEqual(stale.returncode, 2)
        self.assertIn("revision mismatch", stale.stderr)

    def test_blocked_goal_prevents_later_work_until_resume(self):
        self.initialize()
        started = self.payload(
            "start", "--slug", "migration", "--expected-revision", "1"
        )
        evidence = self.write_json("blocked.json", blocker_evidence())
        blocked = self.payload(
            "checkpoint",
            "--slug",
            "migration",
            "--expected-revision",
            str(started["revision"]),
            "--goal-id",
            "G001",
            "--status",
            "blocked",
            "--evidence-file",
            str(evidence),
        )
        later = self.run_cli(
            "start",
            "--slug",
            "migration",
            "--expected-revision",
            str(blocked["revision"]),
            "--goal-id",
            "G002",
            check=False,
        )
        self.assertEqual(later.returncode, 2)
        self.assertIn("next eligible goal is G001", later.stderr)

        resumed = self.payload(
            "resume",
            "--slug",
            "migration",
            "--expected-revision",
            str(blocked["revision"]),
            "--goal-id",
            "G001",
            "--reason",
            "The fixture is now available.",
        )
        self.assertEqual(resumed["current_goal"]["status"], "in_progress")
        self.assertEqual(resumed["current_goal"]["attempts"], 2)

    def test_replacement_preserves_the_superseded_goal(self):
        self.initialize()
        replacement = self.write_json("replacement.json", goal("G003", "Recorded fixture"))
        replaced = self.payload(
            "replace",
            "--slug",
            "migration",
            "--expected-revision",
            "1",
            "--goal-id",
            "G001",
            "--goal-file",
            str(replacement),
            "--reason",
            "The accepted fixture strategy changed.",
        )
        self.assertEqual(replaced["current_goal"]["id"], "G003")
        plan = json.loads(
            (self.repo / ".agent-workflows/goals/migration/goals.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(plan["goals"][0]["status"], "superseded")
        self.assertEqual(plan["goals"][1]["id"], "G003")
        self.payload("validate", "--slug", "migration")

    def test_replacing_future_work_preserves_an_earlier_blocker(self):
        self.initialize()
        started = self.payload(
            "start", "--slug", "migration", "--expected-revision", "1"
        )
        evidence = self.write_json("blocked.json", blocker_evidence())
        blocked = self.payload(
            "checkpoint",
            "--slug",
            "migration",
            "--expected-revision",
            str(started["revision"]),
            "--goal-id",
            "G001",
            "--status",
            "blocked",
            "--evidence-file",
            str(evidence),
        )
        replacement = self.write_json("replacement.json", goal("G003", "Safer rollout"))
        replaced = self.payload(
            "replace",
            "--slug",
            "migration",
            "--expected-revision",
            str(blocked["revision"]),
            "--goal-id",
            "G002",
            "--goal-file",
            str(replacement),
            "--reason",
            "The rollout contract changed without resolving the first blocker.",
        )
        self.assertEqual(replaced["status"], "blocked")
        self.assertEqual(replaced["current_goal"]["id"], "G001")
        self.payload("validate", "--slug", "migration")

    def test_append_records_a_valid_hash_chained_event(self):
        self.initialize()
        appended_goal = self.write_json("appended.json", goal("G003", "Release audit"))
        result = self.payload(
            "append",
            "--slug",
            "migration",
            "--expected-revision",
            "1",
            "--goal-file",
            str(appended_goal),
            "--reason",
            "The accepted release criteria require a final audit.",
        )
        self.assertEqual(result["current_goal"]["id"], "G001")
        validated = self.payload("validate", "--slug", "migration")
        self.assertEqual(validated["ledger_events"], 2)

    def test_pending_transaction_is_rolled_forward_on_resume(self):
        self.initialize()
        plan_dir = self.repo / ".agent-workflows/goals/migration"
        original_plan = (plan_dir / "goals.json").read_text(encoding="utf-8")
        original_ledger = (plan_dir / "ledger.jsonl").read_text(encoding="utf-8")
        started = self.payload(
            "start", "--slug", "migration", "--expected-revision", "1"
        )
        next_plan = json.loads((plan_dir / "goals.json").read_text(encoding="utf-8"))
        next_ledger = [
            json.loads(line)
            for line in (plan_dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        (plan_dir / "goals.json").write_text(original_plan, encoding="utf-8")
        (plan_dir / "ledger.jsonl").write_text(original_ledger, encoding="utf-8")
        (plan_dir / ".pending-transaction.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan": next_plan,
                    "ledger": next_ledger,
                }
            ),
            encoding="utf-8",
        )

        recovered = self.payload("status", "--slug", "migration")
        self.assertEqual(recovered["revision"], started["revision"])
        self.assertEqual(recovered["current_goal"]["status"], "in_progress")
        self.assertFalse((plan_dir / ".pending-transaction.json").exists())

    def test_stale_pending_transaction_cannot_roll_back_newer_state(self):
        self.initialize()
        plan_dir = self.repo / ".agent-workflows/goals/migration"
        self.payload("start", "--slug", "migration", "--expected-revision", "1")
        stale_transaction = {
            "schema_version": 1,
            "plan": json.loads((plan_dir / "goals.json").read_text(encoding="utf-8")),
            "ledger": [
                json.loads(line)
                for line in (plan_dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
            ],
        }
        evidence = self.write_json("G001-complete.json", completion_evidence())
        completed = self.payload(
            "checkpoint",
            "--slug",
            "migration",
            "--expected-revision",
            "2",
            "--goal-id",
            "G001",
            "--status",
            "complete",
            "--evidence-file",
            str(evidence),
        )
        (plan_dir / ".pending-transaction.json").write_text(
            json.dumps(stale_transaction),
            encoding="utf-8",
        )
        rejected = self.run_cli("status", "--slug", "migration", check=False)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("does not extend the current plan", rejected.stderr)
        current_plan = json.loads((plan_dir / "goals.json").read_text(encoding="utf-8"))
        self.assertEqual(current_plan["revision"], completed["revision"])

    def test_plan_slug_must_match_its_descriptor_opened_directory(self):
        self.initialize()
        source = self.repo / ".agent-workflows/goals/migration"
        copied = self.repo / ".agent-workflows/goals/copied-plan"
        shutil.copytree(source, copied)
        rejected = self.run_cli("status", "--slug", "copied-plan", check=False)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("does not match directory copied-plan", rejected.stderr)

    def test_symlinked_state_namespace_is_rejected(self):
        outside = self.repo / "outside-state"
        outside.mkdir()
        (self.repo / ".agent-workflows").symlink_to(outside, target_is_directory=True)
        result = self.run_cli(
            "init", "--slug", "migration", "--spec", str(self.spec_path), check=False
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot securely initialize", result.stderr)
        self.assertEqual(list(outside.iterdir()), [])

    def test_tampered_ledger_is_rejected(self):
        self.initialize()
        ledger = self.repo / ".agent-workflows/goals/migration/ledger.jsonl"
        entry = json.loads(ledger.read_text(encoding="utf-8"))
        entry["details"]["goal_count"] = 99
        ledger.write_text(json.dumps(entry) + "\n", encoding="utf-8")
        result = self.run_cli("validate", "--slug", "migration", check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid hash", result.stderr)

    def test_tampered_plan_projection_and_brief_are_rejected(self):
        self.initialize()
        plan_path = self.repo / ".agent-workflows/goals/migration/goals.json"
        original = plan_path.read_text(encoding="utf-8")
        plan = json.loads(original)
        plan["objective"] = "A different objective."
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        changed_plan = self.run_cli("validate", "--slug", "migration", check=False)
        self.assertEqual(changed_plan.returncode, 2)
        self.assertIn("projection hash", changed_plan.stderr)

        plan_path.write_text(original, encoding="utf-8")
        brief = self.repo / ".agent-workflows/goals/migration/brief.md"
        brief.write_text(brief.read_text(encoding="utf-8") + "\nEdited\n", encoding="utf-8")
        changed_brief = self.run_cli("validate", "--slug", "migration", check=False)
        self.assertEqual(changed_brief.returncode, 2)
        self.assertIn("brief.md does not match", changed_brief.stderr)

    def test_standalone_cli_accepts_the_documented_lifecycle(self):
        package = self.repo / "installed skill"
        shutil.copytree(
            SCRIPT.parents[1], package,
            ignore=shutil.ignore_patterns("__pycache__", "agents", "metadata.json"),
        )
        reference = (package / "references/state-contract.md").read_text(encoding="utf-8")
        spec, complete, blocked, gate = [
            self.write_json(f"example-{i}.json", json.loads(block))
            for i, block in enumerate(re.findall(r"```json\n(.*?)\n```", reference, re.S))
        ]
        target = self.repo / "project"
        target.mkdir()

        def run(command, *args):
            result = subprocess.run(
                [sys.executable, "-I", str(package / "scripts/goal_state.py"),
                 "--repo-root", str(target), command, "--slug", mode, *args],
                cwd=target, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        for mode in ("persistent", "local"):
            with self.subTest(mode=mode):
                run("init", "--mode", mode, "--spec", spec)
                run("start", "--expected-revision", "1")
                run("checkpoint", "--expected-revision", "2", "--goal-id", "G001",
                    "--status", "blocked", "--evidence-file", blocked)
                package = package.rename(self.repo / f"new install {mode}")
                resumed = run("status")
                self.assertEqual((resumed["mode"], resumed["status"]), (mode, "blocked"))
                run("resume", "--expected-revision", "3", "--goal-id", "G001",
                    "--reason", "Fixture ready")
                run("checkpoint", "--expected-revision", "4", "--goal-id", "G001",
                    "--status", "complete", "--evidence-file", complete)
                args = ("--expected-revision", "5", "--quality-gate-file", gate)
                self.assertTrue(run("finalize", *args, "--check-only")["quality_gate_valid"])
                self.assertEqual(run("finalize", *args)["status"], "complete")
                self.assertTrue(run("validate")["valid"])
        self.assertFalse((package / ".agent-workflows").exists())

    def test_persistent_mode_uses_the_same_gate_without_a_goal_object(self):
        self.assert_gate_without_native_goal("persistent")

    def test_local_mode_uses_the_same_gate_without_a_goal_object(self):
        self.assert_gate_without_native_goal("local")

    def assert_gate_without_native_goal(self, mode):
        created = self.payload(
            "init", "--slug", "migration", "--spec", str(self.spec_path), "--mode", mode
        )
        self.assertEqual(created["mode"], mode)
        gate = self.write_json("gate.json", quality_gate())
        revision = self.complete_goal("G001", 1)
        early = self.run_cli("finalize", "--slug", "migration", "--expected-revision", str(revision),
                             "--quality-gate-file", str(gate), "--check-only", check=False)
        self.assertIn("non-terminal goals", early.stderr)
        revision = self.complete_goal("G002", revision)
        args = ("finalize", "--slug", "migration", "--expected-revision", str(revision),
                "--quality-gate-file", str(gate))
        ledger = Path(created["path"]) / "ledger.jsonl"
        before = ledger.read_bytes()
        result = self.payload(*args, "--check-only")
        self.assertTrue(result["quality_gate_valid"])
        self.assertEqual(result["status"], "active")
        self.assertEqual(result["mode"], mode)
        self.assertIn(f"{mode} mode has no native goal snapshot", self.run_cli(
            *args, "--goal-snapshot-file", "unexpected.json", check=False
        ).stderr)
        invalid = quality_gate()
        invalid["review"]["status"] = "not_required"
        self.write_json("gate.json", invalid)
        self.assertIn("review status must be passed", self.run_cli(*args, check=False).stderr)
        for field, expected in (
            ("requirements", "does not prove required requirements"),
            ("verification", "does not cover required verification"),
        ):
            invalid = quality_gate()
            invalid[field].pop()
            self.write_json("gate.json", invalid)
            for extra in ((), ("--check-only",)):
                self.assertIn(expected, self.run_cli(*args, *extra, check=False).stderr)
        self.assertEqual(ledger.read_bytes(), before)
        self.write_json("gate.json", quality_gate())
        self.assertEqual(self.payload(*args)["status"], "complete")
        self.assertNotIn("native_goal", json.loads(ledger.read_text().splitlines()[-1])["details"])
        self.payload("validate", "--slug", "migration")

    def test_v1_plan_resumes_without_rehashing_or_weakening_native_proof(self):
        directory = Path(self.initialize()["path"])
        path = directory / "goals.json"
        plan = json.loads(path.read_text())
        plan.pop("mode")
        plan["schema_version"] = 1
        path.write_text(state_helper.json_text(plan))
        event = state_helper.build_event(
            [], "plan_created", None, {"goal_count": 2, "slug": "migration"},
            state_helper.plan_hash(plan), plan["created_at"]
        )
        ledger = directory / "ledger.jsonl"
        ledger.write_text(json.dumps(event, sort_keys=True) + "\n")
        self.assertEqual(self.payload("status", "--slug", "migration")["mode"], "goal")
        revision = self.complete_goal("G002", self.complete_goal("G001", 1))
        gate = self.write_json("gate.json", quality_gate())
        args = ("finalize", "--slug", "migration", "--expected-revision", str(revision),
                "--quality-gate-file", str(gate))
        self.assertTrue(self.payload(*args, "--check-only")["quality_gate_valid"])
        self.assertIn("requires --goal-snapshot-file", self.run_cli(*args, check=False).stderr)
        for objective, status, reason in (
            ("Another plan", "complete", "does not match"),
            (plan["objective"] + " ", "complete", "does not match"),
            (plan["objective"], "complete ", "status must be complete"),
        ):
            snapshot = self.write_json("goal.json", {"objective": objective, "status": status})
            self.assertIn(reason, self.run_cli(
                *args, "--goal-snapshot-file", str(snapshot), check=False
            ).stderr)
        snapshot = self.write_json("goal.json", {"objective": plan["objective"], "status": "complete"})
        self.assertEqual(self.payload(*args, "--goal-snapshot-file", str(snapshot))["status"], "complete")
        self.assertEqual(json.loads(ledger.read_text().splitlines()[0]), event)
        self.assertNotIn("mode", json.loads(path.read_text()))
        self.payload("validate", "--slug", "migration")

    def assert_recovery_rejected(self, directory, plan, entries, message):
        files = (directory / "goals.json", directory / "ledger.jsonl")
        before = [path.read_bytes() for path in files]
        pending = directory / ".pending-transaction.json"
        pending.write_text(json.dumps({"schema_version": 1, "plan": plan, "ledger": entries}))
        failure = self.run_cli("status", "--slug", directory.name, check=False)
        self.assertEqual(failure.returncode, 2)
        self.assertIn(message, failure.stderr)
        self.assertEqual([path.read_bytes() for path in files], before)
        self.assertTrue(pending.exists())

    def test_mode_cannot_change_during_pending_recovery(self):
        for original in ("goal", "persistent", "local"):
            created = self.payload("init", "--slug", original, "--spec", str(self.spec_path),
                                   "--mode", original)
            directory = Path(created["path"])
            plan = json.loads((directory / "goals.json").read_text())
            first = json.loads((directory / "ledger.jsonl").read_text())
            for replacement in {"goal", "persistent", "local"} - {original}:
                with self.subTest(original=original, replacement=replacement):
                    plan.update(mode=replacement, revision=2, last_event_sequence=2)
                    event = state_helper.build_event(
                        [first], "goal_started", "G001", {}, state_helper.plan_hash(plan),
                        plan["updated_at"],
                    )
                    self.assert_recovery_rejected(directory, plan, [first, event], "mode does not match")

    def test_resume_and_recovery_recheck_mode_specific_completion_proof(self):
        snapshot = {"objective": initial_spec()["objective"], "status": "complete"}
        gate = self.write_json("gate.json", quality_gate())
        native_args = ("--goal-snapshot-file", str(self.write_json("snapshot.json", snapshot)))
        for mode in ("goal", "persistent", "local"):
            created = self.payload("init", "--slug", mode, "--spec", str(self.spec_path), "--mode", mode)
            directory = Path(created["path"])
            revision = self.complete_goal("G001", 1, mode)
            revision = self.complete_goal("G002", revision, mode)
            plan = directory / "goals.json"
            ledger = directory / "ledger.jsonl"
            before = plan.read_bytes(), ledger.read_bytes()
            self.payload("finalize", "--slug", mode, "--expected-revision", str(revision),
                         "--quality-gate-file", str(gate), *(native_args if mode == "goal" else ()))
            completed = json.loads(plan.read_text())
            entries = [json.loads(line) for line in ledger.read_text().splitlines()]
            last = entries.pop()
            invalid = dict(last["details"])
            if mode == "goal":
                del invalid["native_goal"]
            else:
                invalid["native_goal"] = snapshot
            for details, message in (
                (invalid, "goal snapshot"),
                ({**last["details"], "quality_gate": {}}, "final quality gate"),
            ):
                with self.subTest(mode=mode, message=message):
                    # Keep hashes valid to exercise the completion checks themselves.
                    event = state_helper.build_event(
                        entries, "plan_completed", None, details, last["plan_hash"], last["timestamp"]
                    )
                    altered = [*entries, event]
                    plan.write_text(state_helper.json_text(completed))
                    ledger.write_text("".join(json.dumps(item) + "\n" for item in altered))
                    rejected = self.run_cli("validate", "--slug", mode, check=False)
                    self.assertEqual(rejected.returncode, 2)
                    self.assertIn(message, rejected.stderr)

                    plan.write_bytes(before[0])
                    ledger.write_bytes(before[1])
                    self.assert_recovery_rejected(directory, completed, altered, message)
                    (directory / ".pending-transaction.json").unlink()

    def test_atomic_split_and_reorder_preserve_coverage_and_active_work(self):
        directory = Path(self.initialize()["path"])
        self.payload("start", "--slug", "migration", "--expected-revision", "1")
        part = goal("G003", "First part")
        other = goal("G004", "Second part")
        first = self.write_json("first.json", part)
        second = self.write_json("second.json", other)
        split = ("replace", "--slug", "migration", "--goal-id", "G002",
                 "--expected-revision", "2", "--goal-file", str(first),
                 "--reason", "Two independent checks", "--goal-file", str(second))
        for field in ("acceptance_criteria", "verification"):
            self.assertIn(f"preserve all original {field}", self.run_cli(*split, check=False).stderr)
            other[field].extend(initial_spec()["goals"][1][field])
            self.write_json("second.json", other)
        self.write_json("second.json", {**other, "id": "G003"})
        self.assertIn("duplicate goal ID", self.run_cli(*split, check=False).stderr)
        self.write_json("second.json", other)
        result = self.payload(*split)
        self.assertEqual(result["revision"], 3)
        self.assertEqual(result["goal_counts"]["superseded"], 1)
        reorder = ("reorder", "--slug", "migration", "--reason", "Fixture now available",
                   "--expected-revision", "3", "--order")
        for invalid in (("G001", "G003"), ("G003",), ("G004", "G004"), ("G003", "G004")):
            self.assertEqual(self.run_cli(*reorder, *invalid, check=False).returncode, 2)
        updated = self.payload(*reorder, "G004", "G003")
        self.assertEqual(updated["current_goal"], result["current_goal"])
        self.assertIn("revision mismatch", self.run_cli(*reorder, "G003", "G004", check=False).stderr)
        plan = json.loads((directory / "goals.json").read_text())
        self.assertEqual([g["id"] for g in plan["goals"]], ["G001", "G002", "G004", "G003"])
        self.payload("validate", "--slug", "migration")

    def test_finalize_requires_completed_native_goal_and_quality_gate(self):
        self.initialize()
        revision = self.complete_goal("G001", 1)
        revision = self.complete_goal("G002", revision)
        status = self.payload("status", "--slug", "migration")
        self.assertTrue(status["ready_to_finalize"])

        gate_path = self.write_json("quality-gate.json", quality_gate())
        active_snapshot = self.write_json(
            "active-goal.json",
            {"objective": status["aggregate_goal"], "status": "active"},
        )
        rejected = self.run_cli(
            "finalize",
            "--slug",
            "migration",
            "--expected-revision",
            str(revision),
            "--quality-gate-file",
            str(gate_path),
            "--goal-snapshot-file",
            str(active_snapshot),
            check=False,
        )
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("status must be complete", rejected.stderr)

        incomplete_gate = quality_gate()
        incomplete_gate["requirements"] = incomplete_gate["requirements"][:-1]
        incomplete_gate_path = self.write_json("incomplete-gate.json", incomplete_gate)
        rejected_gate = self.run_cli(
            "finalize",
            "--slug",
            "migration",
            "--expected-revision",
            str(revision),
            "--quality-gate-file",
            str(incomplete_gate_path),
            "--goal-snapshot-file",
            str(
                self.write_json(
                    "early-complete-goal.json",
                    {"goal": {"objective": status["aggregate_goal"], "status": "complete"}},
                )
            ),
            check=False,
        )
        self.assertEqual(rejected_gate.returncode, 2)
        self.assertIn("does not prove required requirements", rejected_gate.stderr)

        complete_snapshot = self.write_json(
            "complete-goal.json",
            {"goal": {"objective": status["aggregate_goal"], "status": "complete"}},
        )
        final = self.payload(
            "finalize",
            "--slug",
            "migration",
            "--expected-revision",
            str(revision),
            "--quality-gate-file",
            str(gate_path),
            "--goal-snapshot-file",
            str(complete_snapshot),
        )
        self.assertEqual(final["status"], "complete")
        self.assertFalse(final["ready_to_finalize"])

    def test_goal_snapshot_rejects_ambiguous_nested_goal_objects(self):
        self.initialize()
        revision = self.complete_goal("G001", 1)
        revision = self.complete_goal("G002", revision)
        status = self.payload("status", "--slug", "migration")
        ambiguous = self.write_json(
            "ambiguous-goal.json",
            {
                "objective": status["aggregate_goal"],
                "status": "complete",
                "goal": {"objective": status["aggregate_goal"], "status": "complete"},
            },
        )
        rejected = self.run_cli(
            "finalize",
            "--slug",
            "migration",
            "--expected-revision",
            str(revision),
            "--quality-gate-file",
            str(self.write_json("quality-gate.json", quality_gate())),
            "--goal-snapshot-file",
            str(ambiguous),
            check=False,
        )
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("exactly one explicit goal object", rejected.stderr)

    def test_non_implementation_plan_uses_not_required_review(self):
        self.initialize()
        revision = self.complete_goal("G001", 1)
        revision = self.complete_goal("G002", revision)
        status = self.payload("status", "--slug", "migration")
        gate = quality_gate()
        gate["implementation_changed"] = False
        gate["review"] = {
            "status": "not_required",
            "evidence": "This fixture represents a documentation-only workflow.",
        }
        result = self.payload(
            "finalize",
            "--slug",
            "migration",
            "--expected-revision",
            str(revision),
            "--quality-gate-file",
            str(self.write_json("non-implementation-gate.json", gate)),
            "--goal-snapshot-file",
            str(
                self.write_json(
                    "non-implementation-goal.json",
                    {"objective": status["aggregate_goal"], "status": "complete"},
                )
            ),
        )
        self.assertEqual(result["status"], "complete")

    def test_init_refuses_overwrite_and_path_traversal(self):
        self.initialize()
        duplicate = self.run_cli(
            "init", "--slug", "migration", "--spec", str(self.spec_path), check=False
        )
        self.assertEqual(duplicate.returncode, 2)
        self.assertIn("already exists", duplicate.stderr)

        traversal = self.run_cli(
            "init", "--slug", "../escape", "--spec", str(self.spec_path), check=False
        )
        self.assertEqual(traversal.returncode, 2)
        self.assertIn("lowercase kebab-case", traversal.stderr)
        self.assertFalse((self.repo.parent / "escape").exists())

    def test_atomic_plan_publication_never_replaces_existing_directory(self):
        source = self.repo / "source-plan"
        destination = self.repo / "existing-plan"
        source.mkdir()
        destination.mkdir()
        (source / "source.txt").write_text("source", encoding="utf-8")
        (destination / "existing.txt").write_text("existing", encoding="utf-8")
        directory_fd = os.open(
            self.repo,
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
        )
        try:
            with self.assertRaises(state_helper.StateError):
                state_helper.rename_directory_noreplace(
                    directory_fd,
                    source.name,
                    destination.name,
                )
        finally:
            os.close(directory_fd)
        self.assertTrue((source / "source.txt").is_file())
        self.assertEqual(
            (destination / "existing.txt").read_text(encoding="utf-8"),
            "existing",
        )


if __name__ == "__main__":
    unittest.main()
