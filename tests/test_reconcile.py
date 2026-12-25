import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "ys-film-ai"
NOW = datetime.now(timezone.utc)


def at(minutes):
    return (NOW + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


def spend(credits, minutes, name="Happy Wan Video", action="spend"):
    return {"display_name": name, "credits": credits if action == "refund" else -credits, "action": action,
            "created_at": at(minutes)}


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.contract = self.root / "production-contract.json"
        self.contract.write_text(json.dumps({
            "schema_version": "1.0.0", "project_id": "test", "mode": "narrative", "fps": "24",
            "shot_plan": "shot-plan.csv", "take_log": "take-log.csv", "job_log": "job-log.csv",
            "elements": [], "deliveries": [], "credit_cap": 100,
        }), encoding="utf-8")

    def script(self, name, *args, code=0, given=None):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / name), *map(str, args)],
            capture_output=True, text=True, input=given,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def log(self, *jobs):
        """Each job is (id, status, cost, minutes or None) with optional changes."""
        header = ["job_id", "provider_job_id", "status", "model_version", "settings", "cost", "currency"]
        with (self.root / "job-log.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, header)
            writer.writeheader()
            for job_id, status, cost, minutes, *more in jobs:
                settings = {} if minutes is None else {"submitted_at": at(minutes)}
                settings.update(more[0] if more else {})
                writer.writerow({
                    "job_id": job_id, "status": status, "cost": cost, "currency": "credits",
                    "model_version": settings.pop("model", "happy_wan"), "settings": json.dumps(settings),
                })

    def reconcile(self, *items, code=0, args=(), next_cursor=None):
        (self.root / "page.json").write_text(json.dumps({"items": items, "next_cursor": next_cursor}), encoding="utf-8")
        return self.script(
            "ledger.py", self.contract, "reconcile", "--transactions", self.root / "page.json", *args, code=code)

    def test_every_charge_has_its_job(self):
        self.log(("a", "completed", 40, -60), ("b", "completed", 40, -30),
                 ("c", "failed", 0, -20), ("d", "quoted", 9, None))
        result = self.reconcile(spend(40, -29.9), spend(40, -59.9), spend(2, -600, "Nano Banana 3"))
        self.assertEqual([item["job_id"] for item in result["matched"]], ["a", "b"])
        self.assertEqual((result["account_total"], result["log_total"]), ("80", "80"))

    def test_a_late_yes_of_the_owner_moves_the_window(self):
        self.log(("a", "completed", 40, -90, {"sent_at": at(-90), "answered_at": at(-50)}))
        self.reconcile(spend(40, -50.1))
        self.log(("a", "completed", 40, -90, {"sent_at": at(-90)}))
        self.reconcile(spend(40, -50.1), code=1)

    def test_a_charge_without_a_job_fails(self):
        self.log(("a", "completed", 40, -60))
        result = self.reconcile(spend(40, -59.9), spend(40, -50), code=1)
        self.assertEqual(len(result["problems"]), 1)
        self.assertIn("Not in the log: Happy Wan Video, 40 credits", result["problems"][0])

    def test_the_owner_can_name_other_work(self):
        self.log(("a", "completed", 40, -60))
        other = spend(2, -50, "Nano Banana 3")
        self.reconcile(spend(40, -59.9), other, code=1)
        result = self.reconcile(spend(40, -59.9), other, args=("--not-ours", other["created_at"]))
        self.assertEqual(len(result["not_ours"]), 1)
        self.assertIn("No charge at", self.reconcile(
            spend(40, -59.9), other, args=("--not-ours", at(-49)), code=1)["error"])

    def test_a_job_without_a_charge_or_with_another_price_fails(self):
        self.log(("a", "completed", 40, -60))
        self.assertIn("no such charge", self.reconcile(code=1)["problems"][0])
        result = self.reconcile(spend(44, -59.9), code=1)
        self.assertEqual(len(result["problems"]), 1)
        self.assertIn("the log says 40 credits, the account shows Happy Wan Video, 44 credits", result["problems"][0])

    def test_a_charge_far_from_the_sending_time_is_not_that_job(self):
        self.log(("a", "completed", 40, -60))
        self.assertEqual(len(self.reconcile(spend(40, -30), code=1)["problems"]), 2)

    def test_a_failed_job_that_was_charged_is_named(self):
        self.log(("a", "failed", 0, -60, {"quoted": "40"}))
        self.assertIn("It may be a.", self.reconcile(spend(40, -59.9), code=1)["problems"][0])
        self.reconcile(spend(40, -59.9), spend(40, -58, action="refund"))

    def test_a_released_job_that_was_sent_is_named(self):
        self.log(("a", "completed", 9, -61), ("b", "released", 0, None, {"quoted": "40"}))
        self.assertIn("It may be b.", self.reconcile(spend(9, -61), spend(40, -30), code=1)["problems"][0])

    def test_open_jobs_are_never_a_pass(self):
        self.log(("a", "unknown", 40, -60))
        self.assertIn("a charge fits it", self.reconcile(spend(40, -59.9), code=2)["open"][0])
        self.assertIn("no charge fits it", self.reconcile(code=2)["open"][0])

    def test_two_open_twins_with_one_charge_stay_unclear(self):
        self.log(("a", "unknown", 40, -60), ("b", "unknown", 40, -59))
        self.assertTrue(any("either" in item for item in self.reconcile(spend(40, -58.9), code=2)["open"]))

    def test_a_finished_job_takes_the_charge_before_an_open_one(self):
        self.log(("a", "unknown", 40, -60), ("b", "completed", 40, -59))
        self.assertEqual(self.reconcile(spend(40, -58.9), code=2)["matched"][0]["job_id"], "b")

    def test_jobs_without_a_time_need_since_and_stay_unverified(self):
        self.log(("a", "completed", 40, None))
        self.assertIn("--since", self.reconcile(spend(40, -60), code=1)["error"])
        result = self.reconcile(spend(40, -60), args=("--since", at(-90)), code=2)
        self.assertEqual(result["matched"][0]["job_id"], "a")

    def test_a_history_that_stops_too_early_is_not_a_failure(self):
        self.log(("a", "completed", 40, -60), ("b", "completed", 40, -30))
        result = self.reconcile(spend(40, -29.9), next_cursor=1, code=2)
        self.assertEqual(result["problems"], [])
        self.assertTrue(any("older pages" in item for item in result["open"]))

    def test_names_find_the_most_exact_model(self):
        self.log(("a", "completed", 1, -60, {"model": "soul_2"}),
                 ("b", "completed", 40, -50, {"model": "happy_wan_prime"}))
        self.reconcile(spend(1, -60, "Higgsfield Soul V2"), spend(40, -50, "Happy Wan Prime"))
        self.reconcile(spend(1, -60, "Higgsfield Soul V2"), spend(40, -50, "Happy Wan Video"), code=1)
        result = self.reconcile(spend(1, -60, "Higgsfield Soul V2"), spend(40, -50, "Brand New Name"), code=2)
        self.assertIn("'Brand New Name'", result["open"][0])

    def read(self, items, next_cursor, cursor=None):
        event = {
            "hook_event_name": "PostToolUse", "tool_name": "mcp__Higgsfield__transactions", "tool_use_id": "x",
            "tool_input": {"cursor": cursor} if cursor else {},
            "tool_response": [{"type": "text", "text": json.dumps({"items": items, "next_cursor": next_cursor})}],
        }
        return self.script("guard.py", "hook", self.contract, "--agent", "claude", given=json.dumps(event))

    def test_the_guard_keeps_the_history_page_by_page(self):
        self.log(("a", "completed", 40, -60), ("b", "completed", "0.12", -30, {"model": "soul_2"}))
        self.assertIn("saw no account history", self.script("ledger.py", self.contract, "reconcile", code=1)["error"])
        self.read([spend(0.12, -29.9, "Higgsfield Soul V2")], 1)
        self.assertIn("older pages", self.script("ledger.py", self.contract, "reconcile", code=2)["open"][-1])
        self.assertIn("does not follow", json.dumps(self.read([], None, cursor=7)))
        self.read([spend(40, -59.9), spend(2, -900, "Private work")], 3, cursor=1)
        self.assertEqual(self.script("ledger.py", self.contract, "reconcile")["history"], "guard")
        self.assertNotIn("Private work", (self.root / "job-log.csv.guard.json").read_text(encoding="utf-8"))

    def test_a_history_read_before_the_charge_is_not_a_failure(self):
        self.log(("a", "completed", 40, -1))
        self.read([], None)
        result = self.script("ledger.py", self.contract, "reconcile", code=2)
        self.assertIn("Read the transactions again", result["open"][0])


if __name__ == "__main__":
    unittest.main()
