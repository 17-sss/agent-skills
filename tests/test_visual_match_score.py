from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "skills" / "visual-match" / "scripts" / "score_visual_match.py"
SPEC = importlib.util.spec_from_file_location("visual_match_score", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
scorer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scorer)


def component_scores(**overrides: int) -> dict[str, int]:
    scores = {name: 100 for name in scorer.COMPONENT_WEIGHTS}
    scores.update(overrides)
    return scores


def difference(
    difference_id: str,
    *,
    priority: str,
    category: str,
) -> dict[str, str]:
    return {
        "id": difference_id,
        "priority": priority,
        "category": category,
        "observation": f"Observed {difference_id}",
        "evidence": f"Evidence for {difference_id}",
    }


def suggestion(difference_id: str) -> dict[str, str]:
    return {
        "difference_id": difference_id,
        "change": f"Fix {difference_id}",
        "next_check": f"Recheck {difference_id}",
    }


def target(
    target_id: str,
    *,
    capture_equivalent: bool = True,
    category_match: bool = True,
    components: dict[str, int] | None = None,
    differences: list[dict[str, str]] | None = None,
    suggestions: list[dict[str, str]] | None = None,
    confidence: str = "high",
    candidate_iteration: int = 1,
) -> dict[str, object]:
    return {
        "id": target_id,
        "reference_path": f"reference/{target_id}.png",
        "candidate_path": f"iterations/{candidate_iteration:03d}/{target_id}.png",
        "capture_equivalent": capture_equivalent,
        "category_match": category_match,
        "component_scores": (
            components
            if capture_equivalent
            else None
        ),
        "differences": differences or [],
        "suggestions": suggestions or [],
        "reasoning": f"Compared {target_id}",
        "confidence": confidence,
    }


def payload(iteration: int, *targets: dict[str, object]) -> dict[str, object]:
    return {"iteration": iteration, "targets": list(targets)}


class VisualMatchScoreTest(unittest.TestCase):
    def test_documented_evidence_example_is_valid_scorer_input(self):
        contract = (
            REPO_ROOT
            / "skills"
            / "visual-match"
            / "references"
            / "visual-verdict-contract.md"
        ).read_text(encoding="utf-8")
        example_match = re.search(
            r"## Evidence schema.*?```json\n(.*?)\n```",
            contract,
            re.DOTALL,
        )
        self.assertIsNotNone(example_match)
        report = scorer.calculate_report(
            json.loads(example_match.group(1)),
            90,
        )

        self.assertEqual(report["score"], 95)
        self.assertEqual(report["verdict"], "revise")
        self.assertFalse(report["visual_pass_candidate"])

    def test_lowest_paired_image_target_controls_the_report(self):
        mobile_differences = [
            difference("D1", priority="minor", category="layout_geometry"),
            difference("D2", priority="minor", category="spacing_shape"),
            difference("D3", priority="minor", category="responsive_states"),
        ]
        report = scorer.calculate_report(
            payload(
                1,
                target("desktop", components=component_scores()),
                target(
                    "mobile",
                    components=component_scores(
                        layout_geometry=95,
                        spacing_shape=95,
                        responsive_states=95,
                    ),
                    differences=mobile_differences,
                    suggestions=[
                        suggestion("D1"),
                        suggestion("D2"),
                        suggestion("D3"),
                    ],
                ),
            ),
            90,
        )

        self.assertEqual(
            [item["score"] for item in report["targets"]],
            [100, 98],
        )
        self.assertEqual(report["score"], 98)
        self.assertEqual(report["visual_similarity_percent"], 98)
        self.assertEqual(report["verdict"], "pass")
        self.assertTrue(report["visual_pass_candidate"])

    def test_major_difference_prevents_pass_above_threshold(self):
        report = scorer.calculate_report(
            payload(
                1,
                target(
                    "dialog",
                    components=component_scores(interaction_states=89),
                    differences=[
                        difference(
                            "D1",
                            priority="major",
                            category="interaction_states",
                        )
                    ],
                    suggestions=[suggestion("D1")],
                ),
            ),
            90,
        )

        self.assertEqual(report["score"], 99)
        self.assertEqual(report["verdict"], "revise")
        self.assertFalse(report["visual_pass_candidate"])

    def test_non_equivalent_capture_has_no_fidelity_score(self):
        report = scorer.calculate_report(
            payload(
                1,
                target(
                    "desktop",
                    capture_equivalent=False,
                    category_match=False,
                    differences=[
                        difference(
                            "D1",
                            priority="blocking",
                            category="layout_geometry",
                        )
                    ],
                    suggestions=[suggestion("D1")],
                ),
            ),
            90,
        )

        self.assertFalse(report["capture_equivalent"])
        self.assertIsNone(report["score"])
        self.assertEqual(report["verdict"], "fail")
        self.assertFalse(report["visual_pass_candidate"])

    def test_component_below_100_requires_visual_difference_evidence(self):
        with self.assertRaisesRegex(
            scorer.ScoreInputError,
            "below 100 lacks a difference",
        ):
            scorer.calculate_report(
                payload(
                    1,
                    target(
                        "desktop",
                        components=component_scores(layout_geometry=95),
                    ),
                ),
                90,
            )

    def test_every_difference_requires_linked_suggestion(self):
        with self.assertRaisesRegex(
            scorer.ScoreInputError,
            "differences lack suggestions",
        ):
            scorer.calculate_report(
                payload(
                    1,
                    target(
                        "desktop",
                        components=component_scores(layout_geometry=80),
                        differences=[
                            difference(
                                "D1",
                                priority="major",
                                category="layout_geometry",
                            )
                        ],
                    ),
                ),
                90,
            )

    def test_priority_and_component_score_must_agree(self):
        with self.assertRaisesRegex(
            scorer.ScoreInputError,
            "with a major difference must score at most 89",
        ):
            scorer.calculate_report(
                payload(
                    1,
                    target(
                        "desktop",
                        components=component_scores(layout_geometry=95),
                        differences=[
                            difference(
                                "D1",
                                priority="major",
                                category="layout_geometry",
                            )
                        ],
                        suggestions=[suggestion("D1")],
                    ),
                ),
                90,
            )

    def test_score_below_90_cannot_be_hidden_as_minor(self):
        with self.assertRaisesRegex(
            scorer.ScoreInputError,
            "below 90 without a blocking or major difference",
        ):
            scorer.calculate_report(
                payload(
                    1,
                    target(
                        "desktop",
                        components=component_scores(layout_geometry=85),
                        differences=[
                            difference(
                                "D1",
                                priority="minor",
                                category="layout_geometry",
                            )
                        ],
                        suggestions=[suggestion("D1")],
                    ),
                ),
                90,
            )

    def test_category_mismatch_requires_material_difference(self):
        with self.assertRaisesRegex(
            scorer.ScoreInputError,
            "category mismatch requires a blocking or major difference",
        ):
            scorer.calculate_report(
                payload(
                    1,
                    target(
                        "desktop",
                        category_match=False,
                        components=component_scores(),
                    ),
                ),
                90,
            )

    def test_previous_report_exposes_stalled_repeated_difference(self):
        first = scorer.calculate_report(
            payload(
                1,
                target(
                    "desktop",
                    components=component_scores(layout_geometry=80),
                    differences=[
                        difference(
                            "D1",
                            priority="major",
                            category="layout_geometry",
                        )
                    ],
                    suggestions=[suggestion("D1")],
                ),
            ),
            90,
        )
        second = scorer.calculate_report(
            payload(
                2,
                target(
                    "desktop",
                    components=component_scores(layout_geometry=80),
                    differences=[
                        difference(
                            "D1",
                            priority="major",
                            category="layout_geometry",
                        )
                    ],
                    suggestions=[suggestion("D1")],
                    candidate_iteration=2,
                ),
            ),
            90,
            first,
        )

        self.assertEqual(second["progress"]["score_delta"], 0)
        self.assertEqual(
            second["progress"]["repeated_material_difference_ids"],
            ["desktop:D1"],
        )
        self.assertTrue(second["progress"]["stalled"])

    def test_stall_detection_compares_target_and_issue_ids_separately(self):
        def view(name, iteration, issue=None):
            item = target(name, components=component_scores(), candidate_iteration=iteration)
            item["reference_path"] = item["reference_path"].replace(":", "-")
            item["candidate_path"] = item["candidate_path"].replace(":", "-")
            if issue:
                item["component_scores"] = component_scores(layout_geometry=80)
                item["differences"] = [difference(issue, priority="major", category="layout_geometry")]
                item["suggestions"] = [suggestion(issue)]
            return item

        first = scorer.calculate_report(
            payload(1, view("desktop", 1, "small:offset"), view("desktop:small", 1))
        )
        second = scorer.calculate_report(
            payload(2, view("desktop", 2), view("desktop:small", 2, "offset")),
            previous_report=first,
        )
        self.assertEqual(second["progress"]["score_delta"], 0)
        self.assertEqual(second["progress"]["repeated_material_difference_ids"], [])
        self.assertFalse(second["progress"]["stalled"])

    def test_previous_report_requires_fresh_candidate_artifact(self):
        first = scorer.calculate_report(
            payload(1, target("desktop", components=component_scores())),
            90,
        )

        with self.assertRaisesRegex(
            scorer.ScoreInputError,
            "must use a fresh candidate artifact path",
        ):
            scorer.calculate_report(
                payload(2, target("desktop", components=component_scores())),
                90,
                first,
            )

    def test_cli_inherits_the_accepted_threshold_and_rejects_drift(self):
        def sample(iteration):
            return payload(iteration, target(
                "desktop", components=component_scores(layout_geometry=94),
                differences=[difference("D1", priority="minor", category="layout_geometry")],
                suggestions=[suggestion("D1")], candidate_iteration=iteration,
            ))

        def invoke(iteration, *args):
            return subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "-", *args],
                input=json.dumps(sample(iteration)), text=True, capture_output=True,
            )

        with tempfile.TemporaryDirectory() as directory:
            previous = Path(directory) / "previous.json"
            first = invoke(1, "--threshold", "99")
            self.assertEqual(first.returncode, 0, first.stderr)
            previous.write_text(first.stdout, encoding="utf-8")
            for options in ([], ["--threshold", "99"]):
                result = invoke(2, "--previous", str(previous), *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual((report["threshold"], report["score"], report["verdict"]),
                                 (99, 98, "revise"))
            for threshold in ("90", "100"):
                result = invoke(2, "--previous", str(previous), "--threshold", threshold)
                self.assertEqual(result.returncode, 2)
                self.assertIn("threshold must remain fixed", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_report_requires_consecutive_iterations_and_recomputes_prior_evidence(self):
        first = scorer.calculate_report(payload(1, target("desktop", components=component_scores())))
        self.assertEqual(first["threshold"], 90)
        second = payload(2, target("desktop", components=component_scores(), candidate_iteration=2))
        with self.assertRaisesRegex(scorer.ScoreInputError, "--previous"):
            scorer.calculate_report(second)
        with self.assertRaisesRegex(scorer.ScoreInputError, "consecutive"):
            scorer.calculate_report(dict(second, iteration=3), None, first)
        for invalid in (
            dict(first, threshold=True), dict(first, score=50), dict(first, verdict="revise"),
            {k: v for k, v in first.items() if k != "progress"}, dict(first, progress={}),
            dict(first, targets=first["targets"] * 2), dict(first, targets=[None]),
            dict(first, targets=[dict(first["targets"][0], confidence=[])]),
            dict(first, targets=[dict(first["targets"][0], score=50)]),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(scorer.ScoreInputError):
                scorer.calculate_report(second, None, invalid)

    def test_truncated_or_contradictory_previous_progress_fails_before_scoring(self):
        def sample(iteration):
            return payload(iteration, target("desktop", components=component_scores(),
                                             candidate_iteration=iteration))

        first = scorer.calculate_report(sample(1))
        second = scorer.calculate_report(sample(2), previous_report=first)
        progress = second["progress"]
        for invalid in (
            None, {}, dict(progress, previous_iteration=2), dict(progress, stalled=True),
            dict(progress, score_delta=-1), dict(progress, score_delta=False),
            dict(progress, repeated_material_difference_ids=["desktop:unknown"]),
        ):
            with self.subTest(progress=invalid), self.assertRaises(scorer.ScoreInputError):
                scorer.calculate_report(sample(3), previous_report=dict(second, progress=invalid))

    def test_equivalent_reference_paths_stay_valid_across_iterations(self):
        first = scorer.calculate_report(payload(1, target("desktop", components=component_scores())))
        second_target = target("desktop", components=component_scores(), candidate_iteration=2)
        second_target["reference_path"] = str(Path(second_target["reference_path"]).absolute())
        second = scorer.calculate_report(payload(2, second_target), previous_report=first)
        third_target = target("desktop", components=component_scores(), candidate_iteration=3)
        third_target["reference_path"] = "reference/./desktop.png"
        third = scorer.calculate_report(payload(3, third_target), previous_report=second)
        self.assertEqual(third["progress"]["score_delta"], 0)

    def test_target_removal_reference_drift_and_recycled_paths_are_rejected(self):
        def pair(iteration):
            return [
                target(name, components=component_scores(), candidate_iteration=iteration)
                for name in ("desktop", "mobile")
            ]

        first = scorer.calculate_report(payload(1, *pair(1)))
        desktop, mobile = pair(2)
        for targets in (
            [desktop], [dict(desktop, reference_path="other.png"), mobile],
            [dict(desktop, candidate_path="iterations/001/./mobile.png"), mobile],
            [dict(desktop, candidate_path=str(Path("iterations/001/mobile.png").absolute())), mobile],
            [dict(desktop, candidate_path=str(Path(mobile["reference_path"]).absolute())), mobile],
            [dict(desktop, candidate_path=mobile["candidate_path"]), mobile],
            [dict(desktop, candidate_path=mobile["reference_path"]), mobile],
        ):
            with self.subTest(targets=targets), self.assertRaises(scorer.ScoreInputError):
                scorer.calculate_report(payload(2, *targets), None, first)
        second = scorer.calculate_report(payload(2, mobile, desktop), None, first)
        third = scorer.calculate_report(payload(3, *pair(3)), None, second)
        self.assertEqual(third["progress"]["previous_iteration"], 2)

    def test_report_contains_visual_verdict_contract(self):
        report = scorer.calculate_report(
            payload(1, target("desktop", components=component_scores())),
            90,
        )

        for field in (
            "score",
            "verdict",
            "category_match",
            "differences",
            "suggestions",
            "reasoning",
        ):
            self.assertIn(field, report)


if __name__ == "__main__":
    unittest.main()
