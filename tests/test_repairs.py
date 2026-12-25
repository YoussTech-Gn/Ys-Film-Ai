import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "ys-film-ai"


class RepairTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.contract = self.save("production-contract.json", json.dumps({
            "schema_version": "1.0.0", "project_id": "test", "mode": "narrative", "fps": "24",
            "shot_plan": "shot-plan.csv", "take_log": "take-log.csv", "job_log": "job-log.csv",
            "elements": [{"id": "@Watch", "kind": "prop", "rights": "synthetic", "reference": "watch.png"}],
            "deliveries": [{"id": "wide", "profile": "wide.json"}], "credit_cap": 100,
        }))
        self.save("wide.json", '{"width": 1920, "height": 1080}')
        self.save("shot-plan.csv", "shot_id,start_frame,end_frame\nS1,0,48\nS2,48,96\n")
        self.save("watch.png", "one")
        self.save("p1.md", "a closed door\n")
        self.save("p2.md", "an open door\n")
        self.request = {
            "model": "happy_wan", "purpose": "final", "resolution": "1080p", "aspect_ratio": "16:9", "seconds": 2,
            "shots": [{"shot_id": "S1"}], "prompt_path": "p1.md",
            "references": [{"role": "image", "element": "@Watch"}],
        }
        self.first = self.finished()

    def save(self, name, text):
        path = self.root / name
        path.write_bytes(text.encode())
        return path

    def ledger(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "ledger.py"), str(self.contract), *map(str, args)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def quote(self, code=0, **changes):
        request = self.save("request.json", json.dumps({**self.request, **changes}))
        return self.ledger("quote", request, "--cost-each", 1, code=code)

    def finished(self, **changes):
        job, = self.quote(**changes)["job_ids"]
        self.ledger("reserve", job)
        self.ledger("submit", job)
        self.ledger("complete", job, "--billed", 1, "--provider-job-id", "p-" + job)
        return job

    def said(self, result):
        return next(item for item in result["checks"] if item["check"] == "repairs")["message"]

    def settings(self, job):
        with (self.root / "job-log.csv").open(encoding="utf-8", newline="") as file:
            return next(json.loads(row["settings"]) for row in csv.DictReader(file) if row["job_id"] == job)

    def test_one_change_passes_and_is_recorded(self):
        job, = self.quote(repairs=self.first, prompt_path="p2.md")["job_ids"]
        settings = self.settings(job)
        self.assertEqual((settings["repairs"], settings["changed"]), (self.first, "prompt"))
        self.assertEqual(len(settings["prompt_sha256"]), 64)

    def test_two_changes_are_refused(self):
        result = self.quote(repairs=self.first, prompt_path="p2.md", resolution="720p", purpose="test", code=1)
        self.assertIn("2 things differ", self.said(result))
        self.save("watch.png", "two")
        result = self.quote(repairs=self.first, prompt_path="p2.md", code=1)
        self.assertIn("prompt, reference @Watch", self.said(result))

    def test_every_input_counts(self):
        for changes, name in (
            ({"model": "happy_wan_prime"}, "model"), ({"seconds": 3}, "seconds"),
            ({"aspect_ratio": "9:16"}, "aspect_ratio"),
            ({"references": []}, "reference @Watch"), ({"shots": [{"shot_id": "S2"}]}, "shots"),
        ):
            with self.subTest(name):
                self.assertIn(f"changes: {name}.", self.said(self.quote(repairs=self.first, **changes)))

    def test_a_new_file_at_the_same_path_is_seen(self):
        self.save("watch.png", "two")
        self.assertIn("reference @Watch", self.said(self.quote(repairs=self.first)))

    def test_a_swapped_path_reference_is_one_change(self):
        self.save("a.png", "a")
        self.save("b.png", "b")
        one, two = ([{"role": "image", "path": name, "real_person": False}] for name in ("a.png", "b.png"))
        first = self.finished(references=one)
        self.assertIn("a.png -> b.png", self.said(self.quote(repairs=first, references=two)))

    def test_windows_line_endings_are_not_a_change(self):
        self.save("p1.md", "a closed door\r\n")
        self.assertIn("changes: nothing.", self.said(self.quote(repairs=self.first)))

    def test_a_missing_hash_is_unverified(self):
        (self.root / "p2.md").unlink()
        self.assertIn("No hash", self.said(self.quote(repairs=self.first, prompt_path="p2.md", code=2)))

    def test_the_parent_must_be_finished(self):
        self.quote(repairs="job-gone", code=1)
        job, = self.quote()["job_ids"]
        self.quote(repairs=job, code=1)

    def chain(self):
        self.save("p3.md", "a half open door\n")
        self.save("p4.md", "no door\n")
        second = self.finished(repairs=self.first, prompt_path="p2.md")
        return second, self.finished(repairs=second, prompt_path="p3.md")

    def test_a_third_repair_by_the_same_method(self):
        second, third = self.chain()
        again = {"repairs": third, "prompt_path": "p4.md"}
        self.assertIn("take-log.csv does not say", self.said(self.quote(**again, code=2)))
        head = "shot_id,take_id,verdict,failure_class,job_id\n"
        rows = [f"S1,T{n},rejected,adherence,{job}\n" for n, job in enumerate((self.first, second, third))]
        self.save("take-log.csv", head + "".join(rows))
        self.assertIn("Switch method", self.said(self.quote(**again, code=1)))
        self.save("take-log.csv", head + "".join(rows[:2]) + rows[2].replace("adherence", "integrity"))
        self.quote(**again)

    def test_another_method_starts_a_new_count(self):
        _, third = self.chain()
        self.save("watch.png", "two")
        self.quote(repairs=third, prompt_path="p3.md")

    def test_the_same_request_is_not_sent_a_third_time(self):
        second = self.finished(repairs=self.first)
        self.assertIn("sent 2 times unchanged", self.said(self.quote(repairs=second, code=1)))

    def test_a_repeat_that_does_not_say_so_gets_a_warning(self):
        self.assertIn(self.first, self.said(self.quote(prompt_path="p2.md")))
        self.assertNotIn("repairs", [item["check"] for item in self.quote(shots=[{"shot_id": "S2"}])["checks"]])


if __name__ == "__main__":
    unittest.main()
