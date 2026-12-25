import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1] / "ys-film-ai"
sys.path.insert(0, str(ROOT / "scripts"))
import ledger  # noqa: E402


class LedgerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = self.root / "job-log.csv"
        self.lock = self.root / "job-log.csv.lock"
        self.contract = {
            "schema_version": "1.0.0", "project_id": "test", "mode": "narrative", "fps": "24",
            "shot_plan": "shot-plan.csv", "take_log": "take-log.csv", "job_log": "job-log.csv",
            "elements": [], "deliveries": [{"id": "social", "profile": "social.json"}], "credit_cap": 100,
        }
        self.save("production-contract.json", self.contract)
        self.save("social.json", {"width": 1080, "height": 1920})
        lines = ["shot_id,start_frame,end_frame"] + [f"S{n},{n * 48},{n * 48 + 48}" for n in range(1, 8)]
        (self.root / "shot-plan.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def save(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf-8")

    def command(self, *args):
        return [sys.executable, str(ROOT / "scripts" / "ledger.py"), str(self.root / "production-contract.json"),
                "--lock-wait", "0.2", *map(str, args)]

    def call(self, *args, code=0):
        result = subprocess.run(self.command(*args), capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def quote(self, cost, code=0, extra=(), **changes):
        request = {"model": "seedance_2_6", "purpose": "final", "resolution": "1080p",
                   "seconds": 4, "shots": [{"shot_id": "S1"}], **changes}
        self.save("request.json", request)
        result = self.call("quote", self.root / "request.json", "--cost-each", cost, *extra, code=code)
        return result.get("job_ids", result)

    def submitted(self, cost, **changes):
        job, = self.quote(cost, **changes)
        self.call("reserve", job)
        self.call("submit", job)
        return job

    def rows(self):
        with self.log.open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def takes(self, *rows):
        lines = ["shot_id,take_id,verdict,job_id,src_start_frame,src_end_frame", *rows]
        (self.root / "take-log.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_seven_shots_in_one_job_count_once(self):
        shots = [{"shot_id": f"S{n}"} for n in range(1, 8)]
        job = self.submitted(18, seconds=18, setup_seconds=2, shots=shots)
        self.call("complete", job, "--billed", 18, "--provider-job-id", "p1")
        verdicts = ["selected", "rejected", "waived", "usable", "selected", "rejected", "selected"]
        self.takes(*(f"S{n + 1},T1,{v},{job},{48 + n * 48},{96 + n * 48}" for n, v in enumerate(verdicts)))
        result = self.call("summary")
        self.assertEqual((result["spent"], len(self.rows())), ("18", 1))
        self.assertEqual(result["usable_seconds"], 8)
        self.assertEqual(result["cost_per_usable_second"], 2.25)

    def test_rejected_jobs_raise_the_cost_per_usable_second(self):
        good, bad = self.submitted(8), self.submitted(4)
        self.call("complete", good, "--billed", 8, "--provider-job-id", "p1")
        self.call("complete", bad, "--billed", 4, "--provider-job-id", "p2")
        self.takes(f"S1,T1,rejected,{bad},0,48")
        result = self.call("summary")
        self.assertIsNone(result["cost_per_usable_second"])
        self.assertIn("Cannot be calculated", result["cost_note"])
        self.takes(f"S1,T1,rejected,{bad},0,48", f"S1,T2,selected,{good},0,48")
        self.assertEqual(self.call("summary")["cost_per_usable_second"], 6)
        self.takes("S1,T1,selected,job-gone,0,48")
        self.assertIsNone(self.call("summary")["cost_per_usable_second"])

    def test_four_takes_reserve_four_times_or_not_at_all(self):
        jobs = self.quote(25, takes=4)
        self.assertEqual(len(set(jobs)), 4)
        self.assertEqual(self.call("reserve", *jobs)["held"], "100")
        self.setUp()
        jobs = self.quote(26, takes=4)
        self.assertIn("Over the cap", self.call("reserve", *jobs, code=1)["error"])
        self.assertEqual({row["status"] for row in self.rows()}, {"quoted"})

    def test_cap_counts_spent_and_every_held_status(self):
        done = self.submitted(30)
        self.call("complete", done, "--billed", 30, "--provider-job-id", "p1")
        lost = self.submitted(30)
        self.call("unknown", lost)
        self.submitted(20)
        reserved, = self.quote(20)
        self.call("reserve", reserved)
        extra, = self.quote("0.1")
        self.call("reserve", extra, code=1)

    def test_decimal_costs_are_exact(self):
        self.save("production-contract.json", {**self.contract, "credit_cap": 0.3})
        jobs = self.quote("0.1", takes=3)
        self.assertEqual(self.call("reserve", *jobs)["held"], "0.3")

    def test_quote_before_the_cap_then_reserve_after_it(self):
        cap = self.contract.pop("credit_cap")
        self.save("production-contract.json", self.contract)
        job, = self.quote(1)
        before = self.log.read_bytes()
        self.assertIn("credit_cap", self.call("reserve", job, code=1)["error"])
        self.assertEqual(self.log.read_bytes(), before)
        self.save("production-contract.json", {**self.contract, "credit_cap": cap})
        self.assertEqual(self.call("reserve", job)["held"], "1")

    def test_preflight_failure_records_nothing(self):
        self.quote(1, code=1, seconds=31)
        self.assertFalse(self.log.exists())
        self.assertFalse(self.lock.exists())

    def test_unverified_needs_to_be_accepted_by_name(self):
        self.quote(1, code=2, model="new_model")
        self.assertFalse(self.log.exists())
        self.quote(1, extra=["--accept-unverified", "model"], model="new_model")
        self.assertEqual(json.loads(self.rows()[0]["settings"])["accepted_unverified"], ["model"])

    def test_timeout_then_found(self):
        job = self.submitted(60)
        self.assertEqual(self.call("unknown", job)["held"], "60")
        other, = self.quote(60)
        self.call("reserve", other, code=1)
        self.call("submit", job, code=1)
        self.call("resolve", job, "--outcome", "submitted", code=1)
        self.call("resolve", job, "--outcome", "submitted", "--provider-job-id", "p1")
        result = self.call("complete", job, "--billed", 55)
        self.assertEqual((result["spent"], result["held"]), ("55", "0"))
        self.assertEqual(self.rows()[0]["provider_job_id"], "p1")

    def test_timeout_then_confirmed_failure_releases(self):
        job = self.submitted(60)
        self.call("unknown", job)
        self.call("resolve", job, "--outcome", "failed", code=1)
        result = self.call("resolve", job, "--outcome", "failed", "--billed", 0)
        self.assertEqual((result["spent"], result["held"]), ("0", "0"))

    def test_steps_cannot_be_skipped(self):
        job, = self.quote(1)
        for step in (["submit", job], ["complete", job, "--billed", 1], ["fail", job, "--billed", 0],
                     ["unknown", job], ["refund", job]):
            self.call(*step, code=1)
        self.call("reserve", job)
        self.call("reserve", job, code=1)
        for step in (["complete", job, "--billed", 1], ["unknown", job], ["fail", job, "--billed", 0]):
            self.call(*step, code=1)
        self.call("submit", job)
        self.call("submit", job, code=1)
        self.call("submit", job, "--provider-job-id", "p1")
        self.call("complete", job, "--billed", 1)
        self.call("fail", job, "--billed", 0, code=1)
        self.assertEqual(self.call("refund", job)["spent"], "0")

    def test_released_jobs_free_the_credits_and_are_not_failures(self):
        first, second, third = self.quote(30, takes=3)
        self.call("reserve", first, second)
        self.assertIn("release", self.call("fail", first, "--billed", 0, code=1)["error"])
        result = self.call("release", first, third)
        self.assertEqual((result["spent"], result["held"]), ("0", "30"))
        jobs = self.call("summary")["jobs"]
        self.assertEqual((jobs["released"], jobs["failed"], jobs["reserved"]), (2, 0, 1))
        for step in (["submit", first], ["reserve", first], ["refund", first], ["release", first]):
            self.call(*step, code=1)

    def test_release_is_all_or_none_and_never_takes_a_sent_job(self):
        sent = self.submitted(10)
        held, = self.quote(10)
        self.call("reserve", held)
        self.call("release", held, sent, code=1)
        self.call("release", held, held, code=1)
        self.assertEqual([row["status"] for row in self.rows()], ["submitted", "reserved"])

    def test_the_log_names_the_exact_reference_files(self):
        def element(name, **extra):
            return {"id": name, "kind": "prop", "state": "clean", "rights": "synthetic", **extra}
        self.save("production-contract.json", {**self.contract, "elements": [
            element("@Watch", reference="watch.png"), element("@Lamp", reference="gone.png"), element("@Shop"),
        ]})
        (self.root / "watch.png").write_bytes(b"full")
        (self.root / "watch-crop.png").write_bytes(b"crop")

        def files(*references):
            self.save("request.json", {
                "model": "seedance_2_6", "purpose": "final", "resolution": "1080p", "seconds": 4,
                "shots": [{"shot_id": "S1"}], "references": [{"role": "image", **item} for item in references],
            })
            result = self.call("quote", self.root / "request.json", "--cost-each", 1)
            return result, json.loads(self.rows()[-1]["settings"]).get("reference_files")

        result, recorded = files({"element": "@Watch"}, {"element": "@Watch", "path": "watch-crop.png"})
        self.assertNotIn("note", result)
        self.assertEqual(recorded, [
            {"ref": "@Watch", "path": "watch.png", "sha256": hashlib.sha256(b"full").hexdigest()},
            {"ref": "@Watch", "path": "watch-crop.png", "sha256": hashlib.sha256(b"crop").hexdigest()},
        ])
        self.assertEqual(self.rows()[-1]["input_refs"], "@Watch")
        result, recorded = files({"element": "@Lamp"}, {"element": "@Shop"})
        self.assertEqual(recorded, [{"ref": "@Lamp", "path": "gone.png"}])
        self.assertIn("@Shop", result["note"])
        self.assertNotIn("@Lamp", result["note"])

    def test_provider_id_belongs_to_one_job(self):
        first, second = self.submitted(1), self.submitted(1)
        self.call("submit", first, "--provider-job-id", "p1")
        self.call("submit", second, "--provider-job-id", "p1", code=1)

    def test_bill_over_the_cap_is_recorded_with_a_warning(self):
        job = self.submitted(90)
        result = self.call("complete", job, "--billed", 120, "--provider-job-id", "p1")
        self.assertEqual(result["spent"], "120")
        self.assertIn("over the cap", result["warning"])

    def test_expiring_drafts(self):
        def draft(provider, expires):
            job = self.submitted(5, model="seedance_2_5", purpose="draft", resolution="480p")
            self.call("complete", job, "--billed", 5, "--provider-job-id", provider, code=1)
            self.call("complete", job, "--billed", 5, "--provider-job-id", provider, "--expires-at", expires)
            return job
        soon = draft("p1", "2099-01-02T23:59:00Z")
        draft("p2", "2099-01-03T00:00:00Z")
        gone = draft("p3", "2098-12-31T23:00:00Z")
        self.takes(f"S1,T1,selected,{soon},0,48")
        result = self.call("due", "--now", "2099-01-01T00:00:00Z")
        self.assertEqual([item["job_id"] for item in result["due"]], [soon])
        self.assertEqual([item["job_id"] for item in result["expired"]], [gone])
        self.assertEqual((result["due"][0]["seconds_billed_to_finalise"], result["due"][0]["seconds_kept"]), ("4", 2))
        self.submitted(5, model="seedance_2_5", finalises=soon)
        self.assertEqual(self.call("due", "--now", "2099-01-01T00:00:00Z")["due"], [])

    def test_second_writer_is_blocked_and_the_lock_survives(self):
        job, = self.quote(1)
        before = self.log.read_bytes()
        self.lock.write_text("pid 1 on elsewhere\n", encoding="utf-8")
        self.assertIn("pid 1 on elsewhere", self.call("reserve", job, code=1)["error"])
        self.assertTrue(self.lock.exists())
        self.assertEqual(self.log.read_bytes(), before)
        self.call("summary")
        self.lock.unlink()
        self.call("reserve", job)
        self.assertFalse(self.lock.exists())

    def test_parallel_writers_never_pass_the_cap(self):
        jobs = self.quote(30, takes=6)
        running = [
            subprocess.Popen(["--lock-wait=30" if arg == "0.2" else arg for arg in self.command("reserve", job)
                              if arg != "--lock-wait"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            for job in jobs
        ]
        codes = []
        for process in running:
            process.communicate()
            codes.append(process.returncode)
        self.assertEqual(sorted(codes), [0, 0, 0, 1, 1, 1])
        self.assertEqual(sum(row["status"] == "reserved" for row in self.rows()), 3)

    def test_interrupted_write_keeps_the_old_log(self):
        self.quote(1)
        before = self.log.read_bytes()
        fields, rows = ledger.read_log(self.log)
        rows[0]["status"] = "reserved"
        with mock.patch.object(os, "replace", side_effect=OSError("stopped")), self.assertRaises(OSError):
            ledger.write_log(self.log, fields, rows)
        self.assertEqual(self.log.read_bytes(), before)
        self.assertEqual(list(self.root.glob("*.tmp")), [])

    def test_unreadable_logs_are_refused(self):
        header = "job_id,status,cost,currency\n"
        for text in (
            "shot_id,take_id\nS1,T1\n", header + "a,completed,1,credits\na,completed,1,credits\n",
            header + "a,paid,1,credits\n", header + "a,completed,,credits\n", header + "a,completed,NaN,credits\n",
            header + "a,completed,-1,credits\n", header + "a,completed,1,USD\n",
        ):
            with self.subTest(text):
                self.log.write_text(text, encoding="utf-8")
                self.call("summary", code=1)

    def test_header_matches_the_shared_interface(self):
        self.quote(1)
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines()[0], (
            "job_id,provider_job_id,status,model_version,settings,prompt_path,input_refs,"
            "seconds,setup_seconds,cost,currency,expires_at,output_path"
        ))


if __name__ == "__main__":
    unittest.main()
