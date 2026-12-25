import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "ys-film-ai"
SCRIPTS = ROOT / "scripts"


class GuardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.contract = self.root / "production-contract.json"
        self.state = self.root / "job-log.csv.guard.json"
        self.calls = 0
        self.set_cap(100)
        (self.root / "social.json").write_text('{"width": 1080, "height": 1920}', encoding="utf-8")
        (self.root / "shot-plan.csv").write_text("shot_id,start_frame,end_frame\nS1,0,96\n", encoding="utf-8")

    def set_cap(self, cap):
        self.contract.write_text(json.dumps({
            "schema_version": "1.0.0", "project_id": "test", "mode": "narrative", "fps": "24",
            "shot_plan": "shot-plan.csv", "take_log": "take-log.csv", "job_log": "job-log.csv",
            "elements": [], "deliveries": [{"id": "social", "profile": "social.json"}], "credit_cap": cap,
        }), encoding="utf-8")

    def ledger(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "ledger.py"), str(self.contract), *map(str, args)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def guard(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "guard.py"), *map(str, args)],
            capture_output=True, text=True, stdin=subprocess.DEVNULL,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def raw_hook(self, text, agent="claude"):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "guard.py"), "hook", str(self.contract), "--agent", agent],
            input=text, capture_output=True, text=True,
        )

    def hook(self, event, tool, tool_input, answer=None, call="call-1", agent="claude"):
        payload = {
            "hook_event_name": event, "tool_name": f"mcp__Higgsfield__{tool}", "tool_input": tool_input,
            "tool_use_id": call, "tool_response": answer,
        }
        result = self.raw_hook(json.dumps(payload), agent)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else {}

    def estimate(self, ref, credits=40, **params):
        params = {"model": "seedance_2_6", "resolution": "1080p", "duration": 4, "prompt": "x", **params}
        text = json.dumps({"cost": {"credits": round(credits), "credits_exact": credits}, "quote_ref": ref})
        return self.hook("PostToolUse", "estimate_video_cost", {"params": params}, [{"type": "text", "text": text}])

    def quote(self, ref, *extra, code=0, **changes):
        request = self.root / "request.json"
        request.write_text(json.dumps({
            "model": "seedance_2_6", "purpose": "final", "resolution": "1080p", "seconds": 4,
            "shots": [{"shot_id": "S1"}], **changes,
        }), encoding="utf-8")
        result = self.ledger("quote", request, "--quote-ref", ref, *extra, code=code)
        return result.get("job_ids", result)

    def ready(self, ref, credits=40, **changes):
        self.estimate(ref, credits)
        jobs = self.quote(ref, **changes)
        self.ledger("reserve", *jobs)
        for job in jobs:
            self.ledger("submit", job)
        return jobs

    def send(self, ref, call="call-1", agent="claude", **extra):
        return self.hook("PreToolUse", "generate_video", {"params": {"ref": ref, **extra}}, call=call, agent=agent)

    def approve(self, cap="100"):
        state = json.loads(self.state.read_text(encoding="utf-8")) if self.state.exists() else {"quotes": {}}
        self.state.write_text(json.dumps({**state, "approved_cap": cap}), encoding="utf-8")

    def rows(self):
        with (self.root / "job-log.csv").open(encoding="utf-8", newline="") as handle:
            return {row["job_id"]: row for row in csv.DictReader(handle)}

    def denied(self, answer, words):
        self.assertEqual(answer.get("permissionDecision"), "deny", answer)
        self.assertIn(words, answer["permissionDecisionReason"])

    def test_a_reserved_job_passes_once(self):
        self.ready("quote:a")
        self.approve()
        self.assertEqual(self.send("quote:a"), {})
        self.denied(self.send("quote:a", call="call-2"), "already sent")

    def test_calls_without_a_reserved_quote_are_denied(self):
        self.approve()
        typed = {"params": {"model": "x", "prompt": "p"}}
        self.denied(self.hook("PreToolUse", "generate_video", typed), "nothing else")
        self.denied(self.hook("PreToolUse", "generate_video", {}), "nothing else")
        self.denied(self.send("quote:invented"), "No job in the log")
        self.estimate("quote:a")
        job, = self.quote("quote:a")
        self.denied(self.send("quote:a"), "not submitted yet")
        self.ledger("reserve", job)
        self.denied(self.send("quote:a"), "not submitted yet")
        self.ledger("submit", job)
        self.denied(self.send("quote:a", count=4), "nothing else")
        self.denied(self.send("sandbox:~/plan.json"), "nothing else")
        self.assertEqual(self.send("quote:a"), {})

    def test_released_and_finished_jobs_cannot_be_sent(self):
        self.estimate("quote:a")
        job, = self.quote("quote:a")
        self.ledger("release", job)
        self.denied(self.send("quote:a"), "already sent or closed")

    def test_lowering_the_cap_stops_a_job_already_held(self):
        self.ready("quote:a")
        self.approve()
        self.set_cap(39)
        self.denied(self.send("quote:a"), "Over the cap")

    def test_the_price_comes_from_the_estimate(self):
        self.estimate("quote:a", 40.5)
        self.assertIn("40.5", self.quote("quote:a", "--cost-each", "0.01", code=1)["error"])
        job, = self.quote("quote:a")
        self.assertEqual(self.rows()[job]["cost"], "40.5")
        self.assertEqual(json.loads(self.rows()[job]["settings"])["price_source"], "guard")

    def test_the_estimate_must_match_the_request(self):
        self.estimate("quote:cheap", 10, resolution="720p")
        self.assertIn("resolution", self.quote("quote:cheap", code=1)["error"])
        self.estimate("quote:short", 10, duration=5)
        self.assertIn("seconds", self.quote("quote:short", code=1)["error"])
        self.estimate("quote:two", 80, count=2)
        self.assertIn("count 1", self.quote("quote:two", code=1)["error"])

    def test_a_quote_is_recorded_once(self):
        self.estimate("quote:a")
        self.quote("quote:a")
        self.assertIn("already in the log", self.quote("quote:a", code=1)["error"])

    def test_a_price_the_guard_never_saw_cannot_be_sent(self):
        self.assertIn("--cost-each", self.quote("quote:a", code=1)["error"])
        job, = self.quote("quote:a", "--cost-each", "1")
        self.ledger("reserve", job)
        self.ledger("submit", job)
        self.approve()
        self.denied(self.send("quote:a"), "did not see the estimate")

    def test_a_price_edited_in_the_log_is_denied(self):
        self.ready("quote:a")
        self.approve()
        log = self.root / "job-log.csv"
        log.write_text(log.read_text(encoding="utf-8").replace(",40,credits", ",1,credits"), encoding="utf-8")
        self.denied(self.send("quote:a"), "holds 1 credits")

    def test_a_new_cap_asks_the_owner_and_only_once(self):
        self.ready("quote:a")
        answer = self.send("quote:a")
        self.assertEqual(answer["permissionDecision"], "ask")
        self.assertIn("100 credits", answer["permissionDecisionReason"])
        self.hook("PostToolUse", "generate_video", {}, {"job_id": "p1"})
        self.ready("quote:b")
        self.assertEqual(self.send("quote:b", call="call-2"), {})
        self.set_cap(500)
        self.ready("quote:c")
        self.assertEqual(self.send("quote:c", call="call-3")["permissionDecision"], "ask")

    def test_a_refused_cap_is_not_approved(self):
        self.ready("quote:a")
        self.send("quote:a")
        self.ready("quote:b")
        self.assertEqual(self.send("quote:b", call="call-2")["permissionDecision"], "ask")

    def test_codex_never_gets_ask(self):
        # Codex reports "ask" as an error and lets the call continue.
        self.ready("quote:a")
        self.denied(self.send("quote:a", agent="codex"), "approve-cap")
        self.denied(self.hook("PreToolUse", "execute_preset", {}, agent="codex"), "may cost credits")
        self.approve()
        self.assertEqual(self.send("quote:a", agent="codex"), {})

    def test_the_provider_id_is_recorded(self):
        shapes = [
            [{"type": "text", "text": json.dumps({"jobs": [{"id": "p1", "status": "queued"}]})}],
            {"content": [], "structuredContent": {"job_ids": ["p2"]}},
            {"job_id": "p3"},
            {"content": [], "structuredContent": {"results": [{"id": "p4", "type": "video", "status": "pending"}]}},
        ]
        self.set_cap(1000)
        self.approve("1000")
        for number, shape in enumerate(shapes, 1):
            job, = self.ready(f"quote:{number}")
            self.send(f"quote:{number}", call=f"call-{number}")
            self.hook("PostToolUse", "generate_video", {}, shape, call=f"call-{number}")
            self.assertEqual(self.rows()[job]["provider_job_id"], f"p{number}")

    def answer_in_words(self, count, *lines):
        """The form of the first real paid answer: words, no JSON."""
        self.approve()
        job, = self.ready("quote:a")
        self.send("quote:a")
        text = f"Submitted {count} job{'s' * (count > 1)}.\n" + "\n".join(lines)
        blocks = [{"type": "text", "text": text}, {"type": "text", "text": "Call jobs_wait to follow it."}]
        self.hook("PostToolUse", "generate_video", {}, blocks)
        return self.rows()[job]

    def test_the_provider_id_is_read_from_words(self):
        first = "7491cd6b-888d-47f1-8e0a-1cc1f1909f6a"
        self.assertEqual(self.answer_in_words(1, f'- {first} "Three shots"')["provider_job_id"], first)

    def test_an_id_inside_the_prompt_is_not_trusted(self):
        ids = [f"- {number}0000000-0000-0000-0000-000000000000" for number in (1, 2)]
        self.assertEqual(self.answer_in_words(1, f'{ids[0]} "A list:', f'{ids[1]}"')["provider_job_id"], "")

    def test_an_answer_without_an_id_is_reported(self):
        job, = self.ready("quote:a")
        self.approve()
        self.send("quote:a")
        answer = self.hook("PostToolUse", "generate_video", {}, {"unlim_choice": "ask the user"})
        self.assertIn(job, answer["additionalContext"])
        self.assertEqual(self.rows()[job]["status"], "submitted")

    def test_a_failed_call_becomes_unknown_and_stays_held(self):
        job, = self.ready("quote:a")
        self.approve()
        self.send("quote:a")
        self.hook("PostToolUseFailure", "generate_video", {})
        self.assertEqual(self.rows()[job]["status"], "unknown")
        self.assertEqual(self.ledger("summary")["held"], "40")
        self.denied(self.send("quote:a", call="call-2"), "already sent")

    def test_a_batch_passes_as_a_whole_or_not_at_all(self):
        first, = self.ready("quote:a")
        second, = self.ready("quote:b")
        self.approve()

        def batch(*refs):
            items = [{"index": n, "params": {"ref": ref}} for n, ref in enumerate(refs)]
            return self.hook("PreToolUse", "generate_video_batch", {"requests": items})

        self.denied(batch("quote:a", "quote:b", "quote:c"), "quote:c")
        self.denied(batch("quote:a", "quote:a"), "already sent")
        self.denied(self.hook("PreToolUse", "generate_video_batch", {"requests": {"ref": "sandbox:x"}}), "as a list")
        self.assertEqual(batch("quote:a", "quote:b"), {})
        self.hook("PostToolUse", "generate_video_batch", {}, {
            "jobs": [{"index": 1, "job_id": "p-b"}, {"index": 0, "job_id": "p-a"}],
        })
        self.assertEqual([self.rows()[job]["provider_job_id"] for job in (first, second)], ["p-a", "p-b"])

    def test_takes_of_one_quote_pass_once_each(self):
        self.ready("quote:a", takes=2)
        self.approve()
        self.assertEqual(self.send("quote:a", call="call-1"), {})
        self.assertEqual(self.send("quote:a", call="call-2"), {})
        self.denied(self.send("quote:a", call="call-3"), "already sent")

    def test_parallel_sends_pass_once(self):
        self.ready("quote:a")
        self.approve()
        with ThreadPoolExecutor(8) as pool:
            answers = list(pool.map(lambda n: self.send("quote:a", call=f"call-{n}"), range(8)))
        self.assertEqual(sum(answer == {} for answer in answers), 1)

    def test_other_tools(self):
        self.assertEqual(self.hook("PreToolUse", "balance", {}), {})
        self.assertEqual(self.hook("PreToolUse", "estimate_video_cost", {}), {})
        self.assertEqual(self.hook("PreToolUse", "upscale_video", {})["permissionDecision"], "ask")
        self.assertEqual(self.hook("PreToolUse", "a_tool_added_tomorrow", {})["permissionDecision"], "ask")

    def test_a_broken_guard_blocks(self):
        self.assertEqual(self.raw_hook("not json").returncode, 2)
        self.ready("quote:a")
        self.state.write_text("{", encoding="utf-8")
        event = {"hook_event_name": "PreToolUse", "tool_name": "mcp__h__generate_video",
                 "tool_input": {"params": {"ref": "quote:a"}}}
        self.assertEqual(self.raw_hook(json.dumps(event)).returncode, 2)
        self.contract.unlink()
        self.assertEqual(self.raw_hook(json.dumps(event)).returncode, 2)

    def test_status_tells_the_truth(self):
        self.assertEqual(self.guard("status", self.contract, code=2)["mode"], "ledger")
        self.estimate("quote:a")
        found = self.guard("status", self.contract)
        self.assertEqual((found["mode"], found["server"]), ("guard", "Higgsfield"))
        state = json.loads(self.state.read_text(encoding="utf-8"))
        self.state.write_text(json.dumps({**state, "last_seen": "2026-01-01T00:00:00Z"}), encoding="utf-8")
        self.assertEqual(self.guard("status", self.contract, code=2)["mode"], "ledger")

    def test_an_agent_cannot_approve_the_cap_through_a_pipe(self):
        self.assertIn("own terminal", self.guard("approve-cap", self.contract, code=1)["error"])
        cap = json.loads(self.contract.read_text(encoding="utf-8"))["credit_cap"]
        piped = subprocess.run(
            [sys.executable, str(SCRIPTS / "guard.py"), "approve-cap", str(self.contract)],
            input=f"{cap}\n", capture_output=True, text=True,
        )
        self.assertEqual(piped.returncode, 1, piped.stdout + piped.stderr)
        self.assertIn("own terminal", json.loads(piped.stdout)["error"])
        self.assertFalse(self.state.exists())

    def test_install_shows_first_and_keeps_other_settings(self):
        args = ("install", self.contract, "--agent", "claude", "--project", self.root)
        target = self.root / ".claude" / "settings.local.json"
        self.assertFalse(self.guard(*args)["written"])
        self.assertFalse(target.exists())
        target.parent.mkdir()
        other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "mine.sh"}]}
        target.write_text(json.dumps({"model": "x", "hooks": {"PreToolUse": [other]}}), encoding="utf-8")
        self.guard(*args, "--write")
        self.guard(*args, "--write")
        settings = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(settings["model"], "x")
        self.assertEqual(settings["hooks"]["PreToolUse"][0], other)
        self.assertEqual(len(settings["hooks"]["PreToolUse"]), 2)
        self.assertEqual(settings["hooks"]["PreToolUse"][1]["hooks"][0]["onFailure"], "block")
        self.assertEqual(set(settings["hooks"]), {"PreToolUse", "PostToolUse", "PostToolUseFailure"})

    def test_a_server_under_any_name_is_watched(self):
        def watched(tool, *extra):
            args = ("install", self.contract, "--agent", "claude", "--project", self.root, *extra)
            matcher = self.guard(*args)["add"]["hooks"]["PreToolUse"][0]["matcher"]
            return bool(re.fullmatch(matcher, tool))

        unnamed = "mcp__f629def2-2ace-4a82-8eec-1a4b3c574bd0__"
        for tool in ("estimate_video_cost", "generate_video", "generate_image_batch", "transactions", "upscale_video"):
            self.assertTrue(watched(unnamed + tool), tool)
        self.assertTrue(watched("mcp__claude_ai_Higgsfield__a_tool_added_tomorrow"))
        self.assertFalse(watched("mcp__github__create_issue"))
        self.assertTrue(watched(unnamed + "a_tool_added_tomorrow", "--server", "f629def2"))
        self.assertFalse(watched("mcp__other__generate_image", "--server", "f629def2"))

    def test_the_installed_command_runs(self):
        for agent in ("claude", "codex"):
            groups = self.guard("install", self.contract, "--agent", agent, "--project", self.root)["add"]["hooks"]
            handler = groups["PreToolUse"][0]["hooks"][0]
            command = [handler["command"], *handler["args"]] if agent == "claude" else handler["command"]
            event = {"hook_event_name": "PreToolUse", "tool_name": "mcp__Higgsfield__generate_video", "tool_input": {}}
            result = subprocess.run(
                command, shell=agent == "codex", input=json.dumps(event), capture_output=True, text=True,
            )
            self.assertIn("deny", result.stdout, result.stderr)

    def test_a_tool_is_in_one_list_only(self):
        tools = json.loads((ROOT / "specs" / "guard-tools.json").read_text(encoding="utf-8"))
        names = [name for value in tools.values() if isinstance(value, list) for name in value]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
