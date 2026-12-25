import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "ys-film-ai"
sys.path.insert(0, str(ROOT / "scripts"))
import preflight  # noqa: E402


NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)
ELEMENTS = [
    {"id": "@Mara", "kind": "character", "rights": "synthetic"},
    {"id": "@Actor", "kind": "character", "rights": "consented", "rights_ref": "releases/actor.pdf"},
    {"id": "@NoRef", "kind": "voice", "rights": "consented"},
    {"id": "@Stock", "kind": "character", "rights": "licensed"},
    {"id": "@Mystery", "kind": "prop", "rights": "unknown"},
    {"id": "@Street", "kind": "location", "rights": "owned"},
]


class PreflightTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.contract_path = self.root / "production-contract.json"
        self.contract = {
            "schema_version": "1.0.0", "project_id": "test", "mode": "narrative", "fps": "24",
            "shot_plan": "shot-plan.csv", "take_log": "take-log.csv", "job_log": "job-log.csv",
            "elements": ELEMENTS, "deliveries": [{"id": "social", "profile": "social.json"}],
            "credit_cap": 100,
        }
        self.write("social.json", {"width": 1080, "height": 1920})
        lines = ["shot_id,start_frame,end_frame,reference_ids"]
        lines += [f"S{n},{(n - 1) * 72},{n * 72}," for n in range(1, 11)]
        (self.root / "shot-plan.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.snapshot = preflight.read_json(preflight.DEFAULT_MODELS)

    def write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def check(self, now=NOW, **changes):
        request = {
            "model": "seedance_2_6", "purpose": "final", "resolution": "1080p", "aspect_ratio": "9:16",
            "seconds": 6, "shots": [{"shot_id": "S1"}, {"shot_id": "S2"}],
        }
        request.update(changes)
        request = {name: value for name, value in request.items() if value is not None}
        return preflight.preflight(request, self.contract, self.contract_path, self.snapshot, now)

    def assertResult(self, report, status, check):
        self.assertEqual(report.status, status, report.checks)
        self.assertIn(check, report.names(status), report.checks)

    def test_good_request_passes(self):
        self.assertEqual(self.check().status, "PASS")

    def test_shots_plus_setup_over_the_limit(self):
        shots = [{"shot_id": f"S{n}"} for n in range(1, 11)]
        self.assertEqual(self.check(seconds=30, shots=shots).status, "PASS")
        self.assertResult(self.check(seconds=30, setup_seconds=2, shots=shots), "FAIL", "length")
        self.assertResult(self.check(seconds=32, setup_seconds=2, shots=shots), "FAIL", "length")

    def test_length_rules(self):
        self.assertResult(self.check(seconds=6, setup_seconds=1), "FAIL", "length")
        self.assertResult(self.check(seconds=3, shots=[{"shot_id": "S1"}]), "FAIL", "length")
        self.assertResult(self.check(seconds=6.5), "FAIL", "length")
        self.assertResult(self.check(seconds=None), "FAIL", "length")
        self.assertResult(self.check(shots=[{"shot_id": "S99"}]), "FAIL", "shots")

    def test_reference_counts_include_frames(self):
        images = [{"role": "image", "element": "@Mara"}] * 30
        self.assertEqual(self.check(references=images).status, "PASS")
        frame = {"role": "start_frame", "element": "@Mara"}
        self.assertResult(self.check(references=images + [frame]), "FAIL", "reference_count")

    def test_too_many_reference_seconds(self):
        def videos(*seconds):
            return [{"role": "video", "path": f"{n}.mp4", "seconds": s, "real_person": False}
                    for n, s in enumerate(seconds)]
        self.assertEqual(self.check(references=videos(15, 15)).status, "PASS")
        self.assertResult(self.check(references=videos(15, 16)), "FAIL", "video_reference_seconds")
        self.assertEqual(self.check(model="happy_wan", references=videos(15, 30)).status, "PASS")
        self.assertResult(self.check(model="happy_wan", references=videos(16, 30)), "FAIL", "video_reference_seconds")
        self.assertResult(self.check(references=videos(None)), "UNVERIFIED", "video_reference_seconds")
        voices = [{"role": "audio", "path": f"{n}.wav", "seconds": 23, "real_person": False} for n in range(2)]
        self.assertResult(self.check(model="happy_wan", references=voices), "FAIL", "audio_reference_seconds")

    def test_frames_combined_with_references(self):
        frame = {"role": "start_frame", "element": "@Street"}
        image = {"role": "image", "element": "@Mara"}
        end = {"role": "end_frame", "element": "@Street"}
        self.assertEqual(self.check(model="happy_wan", references=[frame, end]).status, "PASS")
        self.assertResult(self.check(model="happy_wan", references=[frame, image]), "FAIL", "frames")
        self.assertResult(self.check(model="happy_wan", references=[end, image]), "FAIL", "frames")
        # Sources disagree for Seedance, so the snapshot holds null.
        self.assertResult(self.check(references=[frame, image]), "UNVERIFIED", "frames")
        self.assertResult(self.check(model="muse_video_2_0", resolution="720p", references=[frame]), "FAIL", "frames")

    def test_resolution_against_the_delivery(self):
        self.assertResult(self.check(model="muse_video_2_0", resolution="720p"), "FAIL", "delivery")
        self.assertResult(self.check(resolution="720p"), "FAIL", "delivery")
        self.assertEqual(self.check(resolution="720p", purpose="test").status, "PASS")
        self.assertResult(self.check(resolution="480p"), "FAIL", "resolution")
        self.write("social.json", {"width": 720, "height": 1280})
        self.assertEqual(self.check(model="muse_video_2_0", resolution="720p").status, "PASS")

    def test_cropping_warns(self):
        self.assertIn("delivery", self.check(aspect_ratio="16:9").names("WARN"))

    def test_drafts(self):
        self.assertEqual(self.check(model="seedance_2_5", purpose="draft", resolution="480p").status, "PASS")
        self.assertResult(self.check(model="seedance_2_5", purpose="draft", resolution="720p"), "FAIL", "draft")
        self.assertResult(self.check(model="happy_wan", purpose="draft", resolution="480p"), "FAIL", "draft")

    def test_finalising_a_draft(self):
        def result(expires, seconds=10):
            (self.root / "job-log.csv").write_text(
                "job_id,status,model_version,seconds,cost,currency,expires_at\n"
                f"job-1,completed,seedance_2_5,10,5,credits,{expires}\n", encoding="utf-8",
            )
            return self.check(model="seedance_2_5", finalises="job-1", seconds=seconds)
        self.assertEqual(result("2026-12-23T00:00:00Z").status, "PASS")
        self.assertResult(result("2026-12-22T11:00:00Z"), "FAIL", "finalises")
        self.assertResult(result("2026-12-23T00:00:00Z", seconds=6), "FAIL", "finalises")

    def test_unknown_limits_are_unverified(self):
        model = preflight.find_model(self.snapshot, "seedance_2_6")
        model["limits"]["max_seconds"] = None
        self.assertResult(self.check(), "UNVERIFIED", "length")
        model["limits"]["image_references"] = None
        self.assertResult(self.check(references=[{"role": "image", "element": "@Mara"}]), "UNVERIFIED", "reference_count")
        self.assertResult(self.check(model="auto"), "UNVERIFIED", "model")

    def test_consent(self):
        def use(element, **extra):
            return self.check(references=[{"role": "image", "element": element, **extra}])
        self.assertEqual(use("@Actor", real_person=True).status, "PASS")
        self.assertResult(use("@NoRef"), "FAIL", "consent")
        self.assertResult(use("@Stock", real_person=True), "FAIL", "consent")
        self.assertResult(use("@Stock"), "UNVERIFIED", "consent")
        self.assertEqual(use("@Stock", real_person=False).status, "PASS")
        self.assertResult(use("@Street", real_person=True), "FAIL", "consent")
        self.assertResult(use("@Mystery"), "FAIL", "consent")
        self.assertResult(use("@Missing"), "FAIL", "consent")
        self.assertEqual(self.check().status, "PASS", "an unused unknown element must not block")

    def test_reference_without_an_element(self):
        def use(**extra):
            return self.check(references=[{"role": "image", "path": "a.png", **extra}])
        self.assertResult(use(), "UNVERIFIED", "consent")
        self.assertResult(use(real_person=True), "FAIL", "consent")
        self.assertEqual(use(real_person=False).status, "PASS")

    def test_no_cap_warns_only(self):
        del self.contract["credit_cap"]
        report = self.check()
        self.assertEqual(report.status, "PASS")
        self.assertIn("credit_cap", report.names("WARN"))

    def test_old_snapshot_warns_only(self):
        self.assertNotIn("snapshot_age", self.check(now=NOW + timedelta(days=14)).names("WARN"))
        report = self.check(now=NOW + timedelta(days=15))
        self.assertEqual(report.status, "PASS")
        self.assertIn("snapshot_age", report.names("WARN"))

    def test_typos_are_refused(self):
        for changes in (
            {"setup_second": 2}, {"purpose": "finale"}, {"takes": 0}, {"seconds": float("nan")},
            {"references": [{"role": "image"}]}, {"references": [{"role": "photo", "path": "a"}]},
        ):
            with self.subTest(changes), self.assertRaises(ValueError):
                self.check(**changes)

    def test_command_line(self):
        contract = self.write("production-contract.json", self.contract)
        base = {"model": "seedance_2_6", "purpose": "final", "resolution": "1080p",
                "seconds": 6, "shots": [{"shot_id": "S1"}]}
        for changes, code in (({}, 0), ({"seconds": 31}, 1), ({"model": "auto"}, 2), ({"typo": 1}, 1)):
            request = self.write("request.json", {**base, **changes})
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "preflight.py"), str(contract), str(request)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
            json.loads(result.stdout)

    def test_snapshot_is_complete_and_has_no_prices(self):
        text = preflight.DEFAULT_MODELS.read_text(encoding="utf-8").lower()
        for word in ("credit", "cost", "usd", "$", "cr/s"):
            self.assertNotIn(word, text)
        for model in self.snapshot["models"]:
            self.assertEqual(set(model), {"id", "output", "limits", "source", "verified_at", "notes"})
            self.assertTrue(model["source"])


if __name__ == "__main__":
    unittest.main()
