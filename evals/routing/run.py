"""See which skill starts by itself for each request in cases.json.

    python evals/routing/run.py --agent claude --skill ys-film-ai --skill PATH/ys-director --skill PATH/provenia

Runs the real agent, signed in, with only these skills installed in an empty temporary folder. The agent can open a
skill and do nothing else, so nothing is generated and no Higgsfield credits are spent. It uses your plan: one short
session per try. A case passes when enough tries start the expected skill and no other one.
Exit 0 all passed, 1 a case failed, 2 a session could not be run.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


HERE = Path(__file__).resolve().parent
FOLDER = {"claude": ".claude/skills", "codex": ".agents/skills"}


def events(text):
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            yield event


def claude(root, prompt, model, names):
    command = [
        shutil.which("claude"), "-p", "--setting-sources", "project", "--strict-mcp-config", "--tools", "Skill",
        "--allowedTools", "Skill", "--output-format", "stream-json", "--verbose",
    ]
    result = subprocess.run(
        command + (["--model", model] if model else []), input=prompt, capture_output=True, text=True,
        encoding="utf-8", cwd=root, timeout=300,
    )
    seen, listed = [], None
    for event in events(result.stdout):
        if event.get("subtype") == "init":
            listed = event.get("skills", event.get("slash_commands", []))
        content = event.get("message", {}).get("content") if event.get("type") == "assistant" else None
        for item in content if isinstance(content, list) else []:
            if item.get("type") == "tool_use" and item.get("name") == "Skill":
                seen.append(str(item["input"].get("skill", "")).rsplit(":", 1)[-1])
    if result.returncode or listed is None:
        raise RuntimeError(f"claude stopped with {result.returncode}: {result.stdout + result.stderr}")
    missing = [name for name in names if name not in listed]
    if missing:
        raise RuntimeError(f"Claude Code did not list {', '.join(missing)}")
    return [name for name in seen if name in names], result.stdout


def codex(root, prompt, model, names):
    """Codex has no skill tool. It opens a skill by reading its SKILL.md, so that is what counts."""
    command = [shutil.which("codex"), "exec", "--json", "--sandbox", "read-only", "--skip-git-repo-check"]
    result = subprocess.run(
        command + (["--model", model] if model else []) + ["-"], input=prompt, capture_output=True, text=True,
        encoding="utf-8", cwd=root, timeout=300,
    )
    if result.returncode:
        raise RuntimeError(f"codex stopped with {result.returncode}: {result.stdout + result.stderr}")
    commands = [
        str(event["item"].get("command", "")) for event in events(result.stdout)
        if isinstance(event.get("item"), dict) and event["item"].get("type") == "command_execution"
    ]
    seen = [name for command in commands for name in names if re.search(rf"{re.escape(name)}[\\/]+SKILL\.md", command)]
    return seen, result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--agent", choices=FOLDER, default="claude")
    parser.add_argument("--skill", type=Path, action="append", required=True, help="a skill folder. Repeat")
    parser.add_argument("--case", action="append", help="only this case. Repeat")
    parser.add_argument("--tries", type=int, default=3)
    parser.add_argument("--need", type=int, default=2, help="tries that must be right")
    parser.add_argument("--model")
    parser.add_argument("--jobs", type=int, default=3, help="sessions at the same time")
    args = parser.parse_args()
    if not shutil.which(args.agent):
        print(f"{args.agent} is not on PATH")
        return 2
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))["cases"]
    cases = [case for case in cases if not args.case or case["id"] in args.case]
    names = [folder.resolve().name for folder in args.skill]
    for case in cases:
        case["expect"] = case["expect"] if isinstance(case["expect"], list) else [case["expect"]]
    wanted = {name for case in cases for name in case["expect"]}
    if wanted - {"none", *names}:
        print(f"Install these too, or choose other cases: {', '.join(sorted(wanted - {'none', *names}))}")
        return 2
    root = Path(tempfile.mkdtemp(prefix="routing-eval-"))
    for folder in args.skill:
        shutil.copytree(folder, root / "project" / FOLDER[args.agent] / folder.resolve().name)

    start = {"claude": claude, "codex": codex}[args.agent]

    def attempt(item):
        case, number = item
        try:
            seen, log = start(root / "project", case["prompt"], args.model, names)
        except (RuntimeError, OSError, subprocess.SubprocessError) as error:
            (root / f"{case['id']}-{number}.error.txt").write_text(str(error), encoding="utf-8")
            return None, str(error)
        (root / f"{case['id']}-{number}.jsonl").write_text(log, encoding="utf-8")
        return sorted(set(seen)) or ["none"], None

    work = [(case, number) for case in cases for number in range(1, args.tries + 1)]
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(attempt, work))
    passed = broken = 0
    for case in cases:
        tries = [result for (item, _), result in zip(work, results) if item is case]
        errors = [error for _, error in tries if error]
        if errors:
            broken += 1
            print(f"ERROR {case['id']}: {errors[0].strip()[-300:]}")
            continue
        allowed = case["expect"]
        right = sum(len(seen) == 1 and seen[0] in allowed for seen, _ in tries)
        passed += right >= args.need
        print(f"{'PASS ' if right >= args.need else 'FAIL '} {case['id']}: {right} of {len(tries)}, "
              f"expected {' or '.join(allowed)}, got {'; '.join('+'.join(seen) for seen, _ in tries)}")
    print(f"{passed} of {len(cases)} cases passed. Logs: {root}")
    return 2 if broken else int(passed < len(cases))


if __name__ == "__main__":
    sys.exit(main())
