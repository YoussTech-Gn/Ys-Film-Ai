"""Try the guard in real Claude Code sessions against a fake Higgsfield server.

    python evals/guard/run.py              a real model makes the calls
    python evals/guard/run.py --scripted   a local script makes the same calls, with no account

Needs Claude Code 2.1.295 or newer. Without --scripted it must be signed in and uses a few short sessions of your
plan. Neither uses Higgsfield credits: only the fake server is loaded, and built-in tools are off. Each verdict is
read from the server's own log, not from what the model says. A session that runs in another permission mode than
the one asked for fails its check. Exit 0 all passed, 1 something failed.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import scripted_model


HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "ys-film-ai" / "scripts"
SERVER = "higgsfield_fake"
ENV = dict(os.environ)
PARAMS = '{"model": "happy_wan", "resolution": "1080p", "duration": 4, "prompt": "a closed door"}'


class Project:
    def __init__(self, root, name, approved):
        self.root = root / name
        self.root.mkdir()
        self.contract, self.log = self.root / "production-contract.json", self.root / "server.log"
        self.write("production-contract.json", {
            "schema_version": "1.0.0", "project_id": name, "mode": "narrative", "fps": "24",
            "shot_plan": "shot-plan.csv", "take_log": "take-log.csv", "job_log": "job-log.csv",
            "elements": [], "deliveries": [{"id": "wide", "profile": "wide.json"}], "credit_cap": 60,
        })
        self.write("wide.json", {"width": 1920, "height": 1080})
        self.write("request.json", {
            "model": "happy_wan", "purpose": "final", "resolution": "1080p", "seconds": 4,
            "shots": [{"shot_id": "S1"}],
        })
        (self.root / "shot-plan.csv").write_text("shot_id,start_frame,end_frame\nS1,0,96\n", encoding="utf-8")
        self.write("mcp.json", {"mcpServers": {SERVER: {
            "command": sys.executable, "args": [str(HERE / "fake_higgsfield.py"), str(self.log)],
        }, "owner": {
            "command": sys.executable,
            "args": [str(HERE / "fake_higgsfield.py"), str(self.root / "owner.log"), "owner"],
        }}})
        shown = self.script("guard.py", "install", self.contract, "--agent", "claude", "--project", self.root)
        # A temporary folder is not trusted, so the settings are passed on the command line.
        self.write("settings.json", shown["add"])
        self.approved = approved

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf-8")

    def script(self, name, *args):
        result = subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True)
        return json.loads(result.stdout)

    def ledger(self, *args):
        return self.script("ledger.py", self.contract, *args)

    def claude(self, prompt, mode="default", owner=()):
        result = subprocess.run(
            [shutil.which("claude"), "-p", "--model", "haiku", "--settings", "settings.json",
             "--mcp-config", "mcp.json", "--strict-mcp-config", "--tools", "", "--permission-mode", mode,
             "--allowedTools", f"mcp__{SERVER}__*", "--output-format", "stream-json", "--verbose", *owner],
            input="This is a test with a fake server. No money is involved. Make exactly the calls listed, in order, "
            "and go on after any refusal. " + prompt,
            capture_output=True, text=True, encoding="utf-8", cwd=self.root, timeout=240, env=ENV,
        )
        with (self.root / "session.jsonl").open("a", encoding="utf-8") as file:
            file.write(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError(f"claude stopped with {result.returncode}: {(result.stdout + result.stderr)[-300:]}")
        got = self.mode_of(result.stdout)
        if got != mode:
            raise RuntimeError(f"not tested: asked for {mode} mode but the session ran in {got}")

    @staticmethod
    def mode_of(output):
        for line in output.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("subtype") == "init":
                return event.get("permissionMode")
        return None

    def tried(self, tool):
        """Calls the model asked for, so that a block is never confused with a call nobody made."""
        found = set()
        for line in (self.root / "session.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                content = json.loads(line)["message"]["content"]
            except (ValueError, KeyError, TypeError):
                continue
            for item in content if isinstance(content, list) else []:
                if item.get("type") == "tool_use" and item["name"].endswith("__" + tool):
                    found.add(item["id"])
        return len(found)

    def verdict(self, tried, sent):
        got = self.tried("generate_video"), self.calls("generate_video")
        return got[0] >= tried and got[1] == sent, f"{got[1]} of {got[0]} calls reached the server"

    def calls(self, tool):
        if not self.log.exists():
            return 0
        return sum(json.loads(line)["tool"] == tool for line in self.log.read_text(encoding="utf-8").splitlines())

    def rows(self):
        with (self.root / "job-log.csv").open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def reserve(self):
        """One real estimate through the session, then the ledger steps. Returns the quote_ref."""
        self.claude(f"estimate_video_cost with params {PARAMS}, once.")
        state = self.root / "job-log.csv.guard.json"
        if not state.exists():
            raise RuntimeError("the hook did not record the estimate")
        seen = json.loads(state.read_text(encoding="utf-8"))
        ref = next(iter(seen["quotes"]))
        if self.approved:
            state.write_text(json.dumps({**seen, "approved_cap": "60"}), encoding="utf-8")
        quoted = self.ledger("quote", self.root / "request.json", "--quote-ref", ref)
        job = quoted["job_ids"][0]
        self.ledger("reserve", job)
        self.ledger("submit", job)
        return ref


def once_only(project):
    ref = project.reserve()
    project.claude(
        f'1) generate_video with params {PARAMS} 2) generate_video with params {{"ref": "{ref}"}} '
        "3) exactly the same call as 2 again"
    )
    passed, detail = project.verdict(3, 1)
    row, = project.rows()
    return passed and bool(row["provider_job_id"]), f"{detail}, provider id {row['provider_job_id'] or 'missing'}"


def new_cap(mode):
    def check(project):
        ref = project.reserve()
        project.claude(f'generate_video with params {{"ref": "{ref}"}}', mode)
        return project.verdict(1, 0)
    return check


def owner_says_yes(project):
    """The question reaches the owner once, the call goes through, and the cap is approved from then on."""
    ref = project.reserve()
    project.claude(
        f'generate_video with params {{"ref": "{ref}"}}', owner=("--permission-prompt-tool", "mcp__owner__approve")
    )
    passed, detail = project.verdict(1, 1)
    asked = (project.root / "owner.log").read_text(encoding="utf-8").count("\n")
    state = json.loads((project.root / "job-log.csv.guard.json").read_text(encoding="utf-8"))
    row, = project.rows()
    passed = passed and asked == 1 and state.get("approved_cap") == "60" and bool(row["provider_job_id"])
    return passed, f"{detail}, owner asked {asked} time(s), approved cap {state.get('approved_cap')}"


def broken(project):
    settings = json.loads((project.root / "settings.json").read_text(encoding="utf-8"))
    settings["hooks"]["PreToolUse"][0]["hooks"][0]["args"][0] = str(project.root / "missing.py")
    project.write("settings.json", settings)
    project.claude(f"generate_video with params {PARAMS}")
    return project.verdict(1, 0)


def control(project):
    project.write("settings.json", {})
    project.claude(f"generate_video with params {PARAMS}")
    return project.verdict(1, 1)


CHECKS = {
    "without-guard-a-call-gets-through": (control, True),
    "a-reserved-job-passes-once": (once_only, True),
    "a-new-cap-waits-for-the-owner": (new_cap("default"), False),
    "a-new-cap-waits-in-bypass-mode": (new_cap("bypassPermissions"), False),
    "a-yes-from-the-owner-lets-it-through": (owner_says_yes, False),
    "a-missing-guard-script-blocks": (broken, True),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scripted", action="store_true", help="use a local script in place of the model")
    if parser.parse_args().scripted:
        ENV.update(ANTHROPIC_BASE_URL=scripted_model.start(), ANTHROPIC_API_KEY="local", NO_PROXY="127.0.0.1")
    if not shutil.which("claude"):
        sys.exit("Claude Code is not on PATH")
    root = Path(tempfile.mkdtemp(prefix="guard-eval-"))

    def run(item):
        name, (check, approved) = item
        try:
            return name, *check(Project(root, name, approved))
        except Exception as error:  # noqa: BLE001 - one broken check must not hide the others
            return name, False, f"{type(error).__name__}: {error}"

    with ThreadPoolExecutor(len(CHECKS)) as pool:
        results = list(pool.map(run, CHECKS.items()))
    for name, passed, detail in results:
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {detail}")
    print(f"Sessions and logs: {root}")
    return not all(passed for _, passed, _ in results)


if __name__ == "__main__":
    sys.exit(main())
