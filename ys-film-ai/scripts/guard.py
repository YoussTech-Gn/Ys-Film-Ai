#!/usr/bin/env python3
"""Stop a paid Higgsfield call that the job log did not reserve.

Runs as a hook of Claude Code or Codex. Makes no network calls.
It covers calls made through the Higgsfield MCP tools of that agent, nothing else.
Exit 0 done, 1 refused, 2 unverified. As a hook, 2 blocks the call.
"""

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from ledger import (
    CLOCK_SKEW, Refused, amount, locked, plain, read_guard, read_log, set_provider_id, settings_of, stamp,
    swap_in, totals, write_guard, write_log,
)
from preflight import contract_file, load_contract, parse_utc, read_json


TOOLS = Path(__file__).resolve().parents[1] / "specs" / "guard-tools.json"
PRICED_FIELDS = ("model", "duration", "resolution", "aspect_ratio", "count", "batch_size")
LOCK_WAIT = 10
HOOK_TIMEOUT = 30
LIVE_WITHIN = timedelta(hours=1)
SUBMITTED = re.compile(r"\s*Submitted (\d+) jobs?\b")
JOB_LINE = re.compile(r"^\s*- ([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\b", re.MULTILINE)
SETTINGS_FILE = {"claude": ".claude/settings.local.json", "codex": ".codex/hooks.json"}
NEVER_SENT = "If it was never sent: ledger.py CONTRACT unknown JOB, then resolve JOB --outcome failed --billed 0."


def walk(value):
    """Every object inside a tool answer, including JSON kept as text."""
    if isinstance(value, str) and value.lstrip()[:1] in ("{", "["):
        try:
            value = json.loads(value, parse_float=Decimal)
        except ValueError:
            return
    if isinstance(value, dict):
        yield value
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from walk(item)


def texts(value):
    """Every piece of plain text inside a tool answer."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, (dict, list)):
        for item in value.values() if isinstance(value, dict) else value:
            yield from texts(item)


def jobs_in_text(answer):
    """Higgsfield answers a generation in words: "Submitted 1 job." and then one line "- ID" per job."""
    for text in texts(answer):
        count = SUBMITTED.match(text)
        found = JOB_LINE.findall(text) if count else []
        # The prompt stands in the same text. With any other number of ids, nobody knows which are jobs.
        if found and len(found) == int(count[1]):
            return [(None, job) for job in found]
    return []


def returned_jobs(answer):
    """(index or None, id) for each job the provider names."""
    for item in walk(answer):
        listed = next((item[name] for name in ("jobs", "results") if isinstance(item.get(name), list)), None)
        if listed is not None:
            jobs = [job for job in listed if isinstance(job, dict)]
            found = [(job.get("index"), job.get("job_id") or job.get("id")) for job in jobs]
        elif isinstance(item.get("job_ids"), list):
            found = [(None, job) for job in item["job_ids"]]
        elif item.get("job_id"):
            found = [(item.get("index"), item["job_id"])]
        else:
            continue
        found = [(index, job) for index, job in found if isinstance(job, str) and job]
        if found:
            return found
    return jobs_in_text(answer)


def record_estimate(event, state, now):
    answer = next((item for item in walk(event.get("tool_response")) if item.get("quote_ref")), None)
    cost = answer.get("cost") if answer else None
    if not isinstance(cost, dict):
        return "The guard could not read a price and a quote_ref in this answer, so this estimate cannot be used."
    credits = cost.get("credits_exact", cost.get("credits"))
    params = event.get("tool_input", {}).get("params")
    params = next(walk(params), {})
    state["quotes"][answer["quote_ref"]] = {
        "credits": plain(amount(credits, "Estimate")), "at": stamp(now),
        # A reference to other params hides what was priced, so nothing is claimed about it.
        "params": {} if "ref" in params else {name: params[name] for name in PRICED_FIELDS if name in params},
    }
    return None


def record_history(event, rows, state, now):
    """Keep the account's transactions for ledger.py reconcile, so the agent does not copy them by hand."""
    page = next((item for item in walk(event.get("tool_response")) if isinstance(item.get("items"), list)), None)
    if page is None or "next_cursor" not in page:
        return "The guard could not read this account history."
    items = [
        {**{name: item[name] for name in ("created_at", "display_name", "action")}, "credits": plain(item["credits"])}
        for item in page["items"]
    ]
    cursor = event.get("tool_input", {}).get("cursor")
    seen = state.get("transactions")
    if cursor:
        if not seen or seen["next"] != cursor:
            return "This page does not follow the last one the guard saw. Start again without a cursor."
    else:
        seen = {"read_at": stamp(now), "oldest": None, "items": []}
    times = [item["created_at"] for item in items]
    # Other work in the same account is not this project's business, so older entries are not kept.
    sent = [settings_of(row).get("submitted_at") for row in rows if row["status"] not in ("quoted", "released")]
    start = min((parse_utc(at) for at in sent if at), default=None) if all(sent) else None
    kept = [item for item in items if start is None or parse_utc(item["created_at"]) >= start - CLOCK_SKEW]
    state["transactions"] = {
        "read_at": seen["read_at"], "next": page["next_cursor"],
        "oldest": min(times, key=parse_utc) if times else seen["oldest"], "items": seen["items"] + kept,
    }
    return None


def refs_in(event):
    """The quote refs of one generation call, or Refused when it carries anything else."""
    given = event.get("tool_input", {})
    if "requests" in given:
        items = given["requests"]
        if not isinstance(items, list) or not items or not all(isinstance(item, dict) for item in items):
            raise Refused("Give requests as a list. Each item needs its index and params with one quote_ref.")
        pairs = [(item.get("index"), item.get("params")) for item in items]
    else:
        pairs = [(None, given.get("params"))]
    refs = []
    for index, params in pairs:
        ref = params.get("ref") if isinstance(params, dict) else None
        if not isinstance(ref, str) or not ref.startswith("quote:") or set(params) != {"ref"}:
            raise Refused(
                'Send params as {"ref": "QUOTE_REF"} and nothing else, so that what is sent is what was priced. '
                "Put every setting in the estimate. If this tool is not Higgsfield's, the owner can run "
                "guard.py install again with --server and the name of the Higgsfield server."
            )
        refs.append((index, ref))
    return refs


def claim(event, agent, contract, rows, state, now):
    """Use up one reserved row per job. Return the cap when the owner must approve it first."""
    chosen = []
    for index, ref in refs_in(event):
        same = [row for row in rows if settings_of(row).get("quote_ref") == ref]
        if not same:
            raise Refused(f"No job in the log has {ref}. Run ledger.py quote with --quote-ref, reserve, then submit.")
        waiting = [
            row for row in same
            if row["status"] == "submitted" and not settings_of(row).get("sent_at")
            and not row.get("provider_job_id") and row not in [item for _, item in chosen]
        ]
        if not waiting:
            held = [row["job_id"] for row in same if row["status"] in ("quoted", "reserved")]
            if held:
                raise Refused(f"{held[0]} is not submitted yet. Run reserve and submit for it, then send.")
            raise Refused(
                f"{ref} was already sent or closed. Do not send it again. Look for the job in recent generations."
            )
        row = waiting[0]
        seen = state["quotes"].get(ref)
        if seen is None:
            raise Refused(f"The guard did not see the estimate for {ref}. Take a new estimate and quote it.")
        if amount(row["cost"], "cost") != amount(seen["credits"], "Estimate"):
            raise Refused(f"{row['job_id']} holds {row['cost']} credits but the estimate said {seen['credits']}.")
        chosen.append((index, row))

    cap = contract.get("credit_cap")
    if cap is None:
        raise Refused("The contract has no credit_cap. Ask the owner for one.")
    cap = amount(cap, "credit_cap")
    spent, held = totals(rows)
    if spent + held > cap:
        raise Refused(f"Over the cap: spent {plain(spent)} + held {plain(held)} is more than {plain(cap)}.")
    approved = state.get("approved_cap")
    new_cap = approved is None or cap > amount(approved, "approved_cap")
    if new_cap and agent != "claude":
        raise Refused(
            f"The owner has not approved a cap of {plain(cap)} credits. "
            "Ask the owner to run guard.py approve-cap CONTRACT in their own terminal."
        )
    call = event.get("tool_use_id")
    for index, row in chosen:
        settings = {**settings_of(row), "sent_at": stamp(now), "sent_by": call}
        if index is not None:
            settings["sent_index"] = index
        row["settings"] = json.dumps(settings, sort_keys=True)
    if new_cap:
        state["asked_cap"] = {"call": call, "cap": plain(cap)}
        total = sum((amount(row["cost"], "cost") for _, row in chosen), Decimal(0))
        return (
            f"New credit cap for {contract['project_id']}: {plain(cap)} credits. This call uses {plain(total)}. "
            "Approving it also approves the cap. The guard will not ask again unless the cap goes up."
        )
    return None


def after_send(event, failed, rows, state, now):
    call = event.get("tool_use_id")
    asked = state.get("asked_cap")
    if asked and asked["call"] == call:
        state["approved_cap"] = asked["cap"]
        del state["asked_cap"]
    sent = [row for row in rows if call and settings_of(row).get("sent_by") == call and row["status"] == "submitted"]
    names = ", ".join(row["job_id"] for row in sent)
    if not sent:
        return "The guard found no job in the log for this call. Check the account's transactions."
    for row in sent:
        # The owner may take long to answer the guard's question, and the charge comes after that.
        row["settings"] = json.dumps({**settings_of(row), "answered_at": stamp(now)}, sort_keys=True)
    if failed:
        for row in sent:
            row["status"] = "unknown"
        return (
            f"{names} is now unknown and its credits stay held. Do not send it again. "
            "Look for the job in recent generations, then close it with ledger.py resolve."
        )
    jobs = returned_jobs(event.get("tool_response"))
    by_index = {index: job for index, job in jobs}
    missing = []
    for row in sent:
        index = settings_of(row).get("sent_index")
        job = jobs[0][1] if len(sent) == len(jobs) == 1 else by_index.get(index) if index is not None else None
        if job:
            set_provider_id(rows, row, job)
        else:
            missing.append(row["job_id"])
    if missing:
        return (
            f"No provider job id was matched to {', '.join(missing)}. Read the answer and add the id with "
            f"ledger.py submit JOB --provider-job-id ID. {NEVER_SENT}"
        )
    return f"Recorded the provider id of {names}."


def handle(event, contract_path, agent):
    """Return (decision, reason). decision is None, "ask" or "deny"."""
    name = str(event["tool_name"]).rsplit("__", 1)[-1]
    before = event["hook_event_name"] == "PreToolUse"
    failed = event["hook_event_name"] == "PostToolUseFailure"
    tools = read_json(TOOLS)
    if name in tools["free"]:
        return None, None
    if name not in tools["estimate"] + tools["generate"] + tools["history"]:
        if not before:
            return None, None
        reason = f"{name} may cost credits and cannot be tied to a reserved quote."
        if agent == "claude":
            return "ask", reason + " Approve it only if you know its price."
        return "deny", reason + " Use an estimate and a generate tool instead."
    if name not in tools["generate"] and (before or failed):
        return None, None

    contract = load_contract(contract_path)
    if not contract.get("job_log"):
        raise Refused("The contract has no job_log.")
    path = contract_file(contract_path, contract["job_log"])
    now = datetime.now(timezone.utc)
    with locked(path, LOCK_WAIT):
        fields, rows = read_log(path)
        state = read_guard(path) or {"quotes": {}}
        state["last_seen"] = stamp(now)
        state["server"] = str(event["tool_name"]).rsplit("__", 1)[0].removeprefix("mcp__")
        decision, message = None, None
        if name in tools["estimate"]:
            message = record_estimate(event, state, now)
        elif name in tools["history"]:
            message = record_history(event, rows, state, now)
        elif before:
            message = claim(event, agent, contract, rows, state, now)
            decision = "ask" if message else None
        else:
            message = after_send(event, failed, rows, state, now)
        # The state goes first. A crash in between leaves a job unsent in the log, never sent twice.
        write_guard(path, state)
        if name in tools["generate"]:
            write_log(path, fields, rows)
    return decision, message


def hook(args):
    event = {}
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"), parse_float=Decimal)
        decision, message = handle(event, args.contract, args.agent)
    except Refused as error:
        decision, message = "deny", str(error)
    except Exception as error:  # noqa: BLE001 - any failure of the guard must block, never pass
        print(f"YS Film AI guard failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    if not message:
        return 0
    name = event["hook_event_name"]
    if name == "PreToolUse":
        output = {"permissionDecision": decision, "permissionDecisionReason": f"YS Film AI guard: {message}"}
    else:
        output = {"additionalContext": f"YS Film AI guard: {message}"}
    print(json.dumps({"hookSpecificOutput": {"hookEventName": name, **output}}))
    return 0


def report(code, **result):
    print(json.dumps({"status": {0: "PASS", 1: "FAIL", 2: "UNVERIFIED"}[code], **result}, indent=2))
    return code


def job_log_of(contract_path):
    contract = load_contract(contract_path)
    if not contract.get("job_log"):
        raise Refused("The contract has no job_log. Add one first.")
    return contract, contract_file(contract_path, contract["job_log"])


def is_ours(group):
    return any(
        "guard.py" in " ".join([str(item.get("command", "")), *map(str, item.get("args", []))])
        for item in group.get("hooks", [])
    )


def hook_groups(contract_path, agent, server):
    words = [
        sys.executable, str(Path(__file__).resolve()), "hook", str(Path(contract_path).resolve()), "--agent", agent,
    ]
    # A bare server name would be compared as an exact string, so the pattern always ends in .*
    if server and not re.fullmatch(r"[A-Za-z0-9_-]+", server):
        raise Refused("--server takes letters, digits, - and _ only, as in the tool names.")
    # The owner names the server, and an app may put a random id in its place. The tool names stay the same.
    tools = read_json(TOOLS)
    names = "|".join(tools["estimate"] + tools["generate"] + tools["history"] + tools["paid"])
    matcher = f"mcp__.*{server}.*__.*" if server else f"mcp__(.*[Hh]iggsfield.*__.*|.*__({names}))"
    if agent == "claude":
        base = {"type": "command", "command": words[0], "args": words[1:], "timeout": HOOK_TIMEOUT}
        handlers = {
            "PreToolUse": {**base, "onFailure": "block"}, "PostToolUse": base, "PostToolUseFailure": base,
        }
    else:
        command = subprocess.list2cmdline(words) if os.name == "nt" else shlex.join(words)
        base = {"type": "command", "command": command, "timeout": HOOK_TIMEOUT}
        handlers = {"PreToolUse": base, "PostToolUse": base}
    return {name: [{"matcher": matcher, "hooks": [handler]}] for name, handler in handlers.items()}


def install(args):
    job_log_of(args.contract)
    target = args.project.resolve() / SETTINGS_FILE[args.agent]
    settings = read_json(target) if target.exists() else {}
    if not isinstance(settings, dict) or not isinstance(settings.get("hooks", {}), dict):
        raise Refused(f"{target} is not a settings object. Fix it first.")
    groups = hook_groups(args.contract, args.agent, args.server)
    hooks = {
        name: [group for group in found if not is_ours(group)] for name, found in settings.get("hooks", {}).items()
    }
    for name, ours in groups.items():
        hooks.setdefault(name, []).extend(ours)
    settings["hooks"] = {name: found for name, found in hooks.items() if found}
    trust = {
        "claude": "Trust this folder when Claude Code asks", "codex": "Review and trust the hooks with /hooks",
    }[args.agent]
    steps = f"{trust}, start a new session, take one live estimate, then run status."
    if not args.write:
        return report(0, file=str(target), written=False, add={"hooks": groups}, next="Repeat with --write. " + steps)
    target.parent.mkdir(parents=True, exist_ok=True)
    swap_in(target, lambda file: json.dump(settings, file, indent=2, default=float))
    return report(0, file=str(target), written=True, next=steps)


def status(args):
    _, path = job_log_of(args.contract)
    state = read_guard(path) or {}
    seen = state.get("last_seen")
    live = bool(seen) and datetime.now(timezone.utc) - parse_utc(seen) <= LIVE_WITHIN
    return report(
        0 if live else 2, mode="guard" if live else "ledger", last_seen=seen, server=state.get("server"),
        estimates_seen=len(state.get("quotes", {})), approved_cap=state.get("approved_cap"),
        note="The guard saw a call in the last hour." if live else
        "Nothing shows that the guard is running. Take one live estimate, then run status again.",
    )


def approve_cap(args):
    contract, path = job_log_of(args.contract)
    if contract.get("credit_cap") is None:
        raise Refused("The contract has no credit_cap.")
    # Windows calls NUL a terminal, so the input alone proves nothing.
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise Refused("The owner must run this in their own terminal.")
    cap = plain(amount(contract["credit_cap"], "credit_cap"))
    print(f"Project {contract['project_id']} may spend up to {cap} credits.")
    print(f"Type {cap} to approve: ", end="", flush=True)
    if sys.stdin.readline().strip() != cap:
        raise Refused("Not approved.")
    with locked(path, LOCK_WAIT):
        state = read_guard(path) or {"quotes": {}}
        state["approved_cap"] = cap
        write_guard(path, state)
    return report(0, approved_cap=cap)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, action, help_text):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("contract", type=Path, help="production-contract.json")
        command.set_defaults(action=action)
        return command

    add("hook", hook, "called by the agent, not by hand").add_argument("--agent", choices=SETTINGS_FILE, required=True)
    command = add("install", install, "show the hook settings, or write them with --write")
    command.add_argument("--agent", choices=SETTINGS_FILE, required=True)
    command.add_argument("--project", type=Path, default=Path("."), help="folder you open in the agent")
    command.add_argument("--server", help="watch every tool of this MCP server and no other server")
    command.add_argument("--write", action="store_true")
    add("status", status, "show whether the guard is running")
    add("approve-cap", approve_cap, "the owner approves the cap by hand. Needed in Codex")
    args = parser.parse_args()
    if args.command == "hook":
        return hook(args)
    try:
        return args.action(args)
    except (Refused, OSError, ValueError, KeyError, TypeError, ArithmeticError) as error:
        return report(1, error=str(error) if isinstance(error, Refused) else f"{type(error).__name__}: {error}")


if __name__ == "__main__":
    sys.exit(main())
