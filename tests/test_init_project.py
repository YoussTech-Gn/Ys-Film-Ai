import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1] / "ys-film-ai"
sys.path.insert(0, str(ROOT / "scripts"))
import init_project  # noqa: E402
import ledger  # noqa: E402
from preflight import read_csv  # noqa: E402


class InitProjectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.project = self.root / "films" / "one"
        self.profile = self.root / "social.json"
        self.profile.write_text('{"width": 1080, "height": 1920}', encoding="utf-8")

    def run_script(self, name, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / name), *map(str, args)], capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def init(self, *extra, code=0, project_id="film-one", fps="24", profile=None):
        return self.run_script(
            "init_project.py", self.project, "--project-id", project_id, "--fps", fps,
            "--profile", profile or self.profile, *extra, code=code,
        )

    def contract(self):
        return json.loads((self.project / "production-contract.json").read_text(encoding="utf-8"))

    def refused(self, *extra, **changes):
        result = self.init(*extra, code=1, **changes)
        self.assertFalse((self.root / "films").exists())
        return result["error"]

    def test_new_project(self):
        result = self.init()
        self.assertEqual(sorted(path.name for path in self.project.iterdir()), sorted(result["created"]))
        self.assertEqual((self.project / "social.json").read_bytes(), self.profile.read_bytes())
        contract = self.contract()
        self.assertEqual((contract["project_id"], contract["fps"]), ("film-one", "24"))
        self.assertEqual(contract["deliveries"], [{"id": "social", "profile": "social.json"}])
        self.assertEqual(read_csv(self.project / "job-log.csv"), (ledger.HEADER, []))
        self.assertIn("job_id", read_csv(self.project / "take-log.csv")[0])
        self.assertIn("spatial_control", read_csv(self.project / "shot-plan.csv")[0])

    def test_missing_approval_is_reported_and_not_stored(self):
        self.assertTrue(self.init()["creative_approval"].startswith("MISSING"))
        schema = json.loads((ROOT / "assets" / "production-contract.schema.json").read_text(encoding="utf-8"))
        self.assertLessEqual(set(schema["required"]), set(self.contract()))
        self.assertLessEqual(set(self.contract()), set(schema["properties"]))

    def test_director_plan_is_copied(self):
        plan = self.root / "plan.csv"
        plan.write_text("shot_id,reference_ids\nS1,@Mara;@Bag\n", encoding="utf-8")
        result = self.init("--shot-plan", plan)
        self.assertEqual((self.project / "shot-plan.csv").read_bytes(), plan.read_bytes())
        self.assertTrue(result["creative_approval"].startswith("NOT CHECKED"))
        self.assertIn("@Bag, @Mara", result["todo"][0])

    def test_cap_only_when_given(self):
        self.init()
        self.assertNotIn("credit_cap", self.contract())
        for name, text, value in (("two", "80", 80), ("three", "0", 0), ("four", "12.5", 12.5)):
            self.project = self.root / name
            self.init("--credit-cap", text)
            self.assertEqual(self.contract()["credit_cap"], value)

    def test_bad_cap(self):
        for text in ("nan", "inf", "1e999", "ten"):
            self.assertIn("credit_cap", self.refused("--credit-cap", text))
        self.assertIn("credit_cap", self.refused("--credit-cap=-1"))

    def test_ledger_reads_the_project(self):
        self.init("--credit-cap", "80")
        result = self.run_script("ledger.py", self.project / "production-contract.json", "summary")
        self.assertEqual((result["available"], result["spent"]), ("80", "0"))

    def test_any_existing_file_stops_everything(self):
        self.project.mkdir(parents=True)
        for name in ("production-contract.json", "shot-plan.csv", "take-log.csv", "job-log.csv", "social.json"):
            path = self.project / name
            path.write_text("keep", encoding="utf-8")
            self.assertIn(name, self.init(code=1)["error"])
            self.assertEqual([item.name for item in self.project.iterdir()], [name])
            self.assertEqual(path.read_text(encoding="utf-8"), "keep")
            path.unlink()

    def test_unrelated_files_are_left_alone(self):
        self.project.mkdir(parents=True)
        (self.project / "notes.txt").write_text("mine", encoding="utf-8")
        self.init()
        self.assertEqual((self.project / "notes.txt").read_text(encoding="utf-8"), "mine")

    def test_failed_write_leaves_nothing(self):
        real_open = Path.open

        def fail_on_job_log(path, *args, **kwargs):
            if path.name == "job-log.csv":
                raise OSError("disk full")
            return real_open(path, *args, **kwargs)

        with mock.patch.object(Path, "open", fail_on_job_log), self.assertRaises(OSError):
            init_project.create(self.project, {"take-log.csv": b"a", "job-log.csv": b"b"})
        self.assertFalse((self.root / "films").exists())
        self.assertTrue(self.root.exists())

    def test_bad_fps(self):
        for fps in ("0", "-24", "23.976", "24/0", "24\n", "", "fast"):
            self.assertIn("fps", self.refused(f"--fps={fps}"))

    def test_ntsc_fps(self):
        self.init(fps="24000/1001")
        self.assertEqual(self.contract()["fps"], "24000/1001")

    def test_bad_project_id(self):
        for project_id in ("Film", "my film", "../film", "-film", "", "a" * 65, "film\n"):
            self.assertIn("project id", self.refused(f"--project-id={project_id}"))

    def test_bad_profile(self):
        self.assertIn("not found", self.refused(profile=self.root / "none.json"))
        self.profile.write_text("[]", encoding="utf-8")
        self.assertIn("JSON object", self.refused())
        self.profile.write_text("{", encoding="utf-8")
        self.assertIn("JSONDecodeError", self.refused())
        self.profile.write_text('{"fps": "25"}', encoding="utf-8")
        self.assertIn("differs", self.refused())

    def test_profile_may_not_replace_a_project_file(self):
        clash = self.root / "Production-Contract.json"
        clash.write_text("{}", encoding="utf-8")
        self.assertIn("Rename", self.refused(profile=clash))


if __name__ == "__main__":
    unittest.main()
