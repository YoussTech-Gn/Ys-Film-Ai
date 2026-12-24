#!/usr/bin/env python3
"""Record every paid job once and keep spending under the approved cap.

Writes only the job_log named in the contract. Makes no network calls.
Exit 0 done, 1 refused, 2 unverified.
"""

import argparse
import csv
import hashlib
import json
import os
import shutil
import socket
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from preflight import (
    DEFAULT_MODELS, contract_file, load_contract, parse_utc, preflight, read_csv, read_json,
)


HEADER = [
    "job_id", "provider_job_id", "status", "model_version", "settings", "prompt_path", "input_refs",
    "seconds", "setup_seconds", "cost", "currency", "expires_at", "output_path",
]
CURRENCY = "credits"
HELD = ("reserved", "submitted", "unknown")
FINAL = ("completed", "failed")
STATUSES = ("quoted", *HELD, *FINAL, "released")
DUE_WITHIN = timedelta(hours=48)

WORKFLOW = """\
order of work:

  quote      after a live estimate. Runs preflight and prints new job ids.
             Works without a credit_cap, so the owner can see the quotes first
  reserve    holds the credits, all listed jobs or none. Needs a credit_cap
  submit     run it BEFORE sending. Then send, and run it again with
             --provider-job-id to record the id the provider returned.
             With guard.py running, the id is recorded for you
  release    frees jobs that were never sent, all listed jobs or none
  complete   with the credits really billed
  fail       after the provider confirms the failure. --billed 0 if refunded
  unknown    after a timeout. The credits stay held. Search recent
             generations before sending anything again
  resolve    ends "unknown" once you know what happened
  refund     a finished job was refunded later

A job still "reserved" was never sent. A job "submitted" may have been.
"""


class Refused(Exception):
    pass


def amount(text, label):
    try:
        value = Decimal(str(text).strip())
    except InvalidOperation:
        raise Refused(f"{label} is not a number: {text!r}") from None
    if not value.is_finite() or value < 0:
        raise Refused(f"{label} must be a finite nonnegative number: {text!r}")
    return value


def plain(value):
    text = format(Decimal(value), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def cost_argument(text):
    try:
        return amount(text, "Amount")
    except Refused as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def time_argument(text):
    try:
        return parse_utc(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def retry_if_open(action):
    """On Windows a reader such as Excel can block a replace or delete for a moment."""
    for attempt in range(20):
        try:
            return action()
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.1)


@contextmanager
def locked(log_path, wait):
    """Hold LOG.lock. A lock left by someone else is reported and never removed."""
    lock = log_path.with_name(log_path.name + ".lock")
    deadline = time.monotonic() + wait
    while True:
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError) as error:
            # Windows raises PermissionError while another process removes its lock.
            if isinstance(error, PermissionError) and os.name != "nt":
                raise
            if time.monotonic() >= deadline:
                try:
                    owner = lock.read_text(encoding="utf-8").strip()
                except OSError:
                    owner = ""
                raise Refused(
                    f"Another writer holds {lock} ({owner or 'owner not recorded'}). "
                    "Wait for it. Remove the file by hand only if that process is gone."
                ) from None
            time.sleep(0.1)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(f"pid {os.getpid()} on {socket.gethostname()} since {stamp(datetime.now(timezone.utc))}\n")
        yield
    finally:
        retry_if_open(lambda: lock.unlink(missing_ok=True))


def read_log(path):
    if not path.exists():
        return list(HEADER), []
    fields, rows = read_csv(path)
    if not {"job_id", "status", "cost"} <= set(fields):
        raise Refused(f"{path} is not a job log. Check job_log in the contract.")
    seen = set()
    for row in rows:
        job_id = row["job_id"]
        if not job_id or job_id in seen:
            raise Refused(f"Missing or repeated job_id in {path}: {job_id!r}")
        seen.add(job_id)
        if row["status"] not in STATUSES:
            raise Refused(f"{job_id} has an unknown status: {row['status']!r}")
        amount(row["cost"], f"{job_id} cost")
        if row.get("currency") != CURRENCY:
            raise Refused(f"{job_id} is in {row.get('currency')!r}. The cap counts {CURRENCY} only.")
    return fields + [name for name in HEADER if name not in fields], rows


def swap_in(path, write):
    """Write beside the file, then swap, so a crash leaves the old or the new file."""
    handle, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as file:
            write(file)
            file.flush()
            os.fsync(file.fileno())
        if path.exists():
            shutil.copymode(path, temporary)
        else:
            temporary.chmod(0o644)
        retry_if_open(lambda: os.replace(temporary, path))
    finally:
        temporary.unlink(missing_ok=True)


def write_log(path, fields, rows):
    def write(file):
        writer = csv.DictWriter(file, fields, restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    swap_in(path, write)


def guard_file(log_path):
    return log_path.with_name(log_path.name + ".guard.json")


def read_guard(log_path):
    """What guard.py saw, or None if it never ran for this log."""
    path = guard_file(log_path)
    if not path.exists():
        return None
    state = read_json(path)
    if not isinstance(state, dict) or not isinstance(state.get("quotes"), dict):
        raise Refused(f"{path} is damaged. Take new estimates after removing it by hand.")
    return state


def write_guard(log_path, state):
    swap_in(guard_file(log_path), lambda file: json.dump(state, file, indent=1, default=float))


def totals(rows):
    spent = sum((amount(row["cost"], "cost") for row in rows if row["status"] in FINAL), Decimal(0))
    held = sum((amount(row["cost"], "cost") for row in rows if row["status"] in HELD), Decimal(0))
    return spent, held


def settings_of(row):
    try:
        settings = json.loads(row.get("settings") or "{}")
    except ValueError:
        return {}
    return settings if isinstance(settings, dict) else {}


def find(rows, job_id, *allowed):
    row = next((row for row in rows if row["job_id"] == job_id), None)
    if row is None:
        raise Refused(f"No job {job_id}")
    if row["status"] not in allowed:
        raise Refused(f"{job_id} is {row['status']}. This step needs: {', '.join(allowed)}.")
    return row


def set_provider_id(rows, row, provider_job_id):
    if not provider_job_id:
        return
    if row.get("provider_job_id") not in ("", None, provider_job_id):
        raise Refused(f"{row['job_id']} already has provider id {row['provider_job_id']}")
    if any(other is not row and other.get("provider_job_id") == provider_job_id for other in rows):
        raise Refused(f"Provider id {provider_job_id} already belongs to another job")
    row["provider_job_id"] = provider_job_id


def reference_files(request, contract, contract_path):
    """The file behind each reference, with its hash if it can be read, and references with no file."""
    declared = {element["id"]: element.get("reference") for element in contract["elements"]}
    files, missing = [], []
    for reference in request.get("references", []):
        name = reference.get("element") or reference["path"]
        path = reference.get("path") or declared.get(name)
        if not path:
            missing.append(name)
            continue
        entry = {"ref": name, "path": path}
        file = contract_file(contract_path, path)
        if file.is_file():
            entry["sha256"] = hashlib.sha256(file.read_bytes()).hexdigest()
        files.append(entry)
    return files, missing


def priced_by(args, contract, request, rows):
    """The price of one take, and whether guard.py read it or the agent typed it."""
    typed = args.cost_each
    if not args.quote_ref:
        if typed is None:
            raise Refused("Give --cost-each with the live quote for one take")
        return typed, "typed"
    if any(settings_of(row).get("quote_ref") == args.quote_ref and row["status"] != "released" for row in rows):
        raise Refused(f"{args.quote_ref} is already in the log. Take a new estimate for a new job.")
    state = read_guard(contract_file(args.contract, contract["job_log"]))
    seen = state["quotes"].get(args.quote_ref) if state else None
    if seen is None:
        if typed is None:
            raise Refused("The guard did not see this estimate. Give --cost-each as well")
        return typed, "typed"
    priced = seen["params"]
    if any(priced.get(name, 1) != 1 for name in ("count", "batch_size")):
        raise Refused("That estimate covers several results. Take one with count 1.")
    for ours, theirs in (
        ("model", "model"), ("seconds", "duration"), ("resolution", "resolution"), ("aspect_ratio", "aspect_ratio"),
    ):
        if ours in request and theirs in priced and priced[theirs] != "auto":
            a, b = request[ours], priced[theirs]
            if (a.lower() != b.lower()) if isinstance(a, str) and isinstance(b, str) else a != b:
                raise Refused(f"The request says {ours} {a} but the estimate was for {b}.")
    credits = amount(seen["credits"], "Estimate")
    if typed is not None and typed != credits:
        raise Refused(f"--cost-each is {plain(typed)} but the estimate said {plain(credits)}.")
    return credits, "guard"


def quote(args, contract, rows):
    request = read_json(args.request)
    report = preflight(request, contract, args.contract, read_json(args.models))
    accepted = set(args.accept_unverified)
    open_checks = [name for name in report.names("UNVERIFIED") if name not in accepted]
    result = {"preflight": report.status, "checks": report.checks}
    if report.status == "FAIL":
        return 1, {**result, "error": "Preflight failed. Nothing was recorded."}
    if open_checks:
        return 2, {
            **result, "error": "Confirm these against a live source, then repeat with --accept-unverified NAME: "
            + ", ".join(open_checks),
        }
    settings = {
        name: request[name]
        for name in ("purpose", "resolution", "aspect_ratio", "finalises") if name in request
    }
    cost_each, source = priced_by(args, contract, request, rows)
    settings["price_source"] = source
    if args.quote_ref:
        settings["quote_ref"] = args.quote_ref
    settings["shots"] = [shot["shot_id"] for shot in request.get("shots", [])]
    if report.names("UNVERIFIED"):
        settings["accepted_unverified"] = report.names("UNVERIFIED")
    files, missing = reference_files(request, contract, args.contract)
    if files:
        settings["reference_files"] = files
    if missing:
        result["note"] = "No file is recorded for " + ", ".join(missing) + ". Give its path in the request."
    references = dict.fromkeys(
        reference.get("element") or reference["path"] for reference in request.get("references", [])
    )
    created = []
    for _ in range(request.get("takes", 1)):
        row = dict.fromkeys(HEADER, "")
        row.update(
            job_id="job-" + uuid.uuid4().hex[:12], status="quoted", model_version=request["model"],
            settings=json.dumps(settings, sort_keys=True), prompt_path=request.get("prompt_path", ""),
            input_refs=";".join(references), cost=plain(cost_each), currency=CURRENCY,
            seconds=plain(request["seconds"]) if request.get("seconds") is not None else "",
            setup_seconds=plain(request.get("setup_seconds") or 0),
        )
        rows.append(row)
        created.append(row["job_id"])
    return 0, {**result, "job_ids": created, "total_quote": plain(cost_each * len(created)), "price_source": source}


def reserve(args, contract, rows):
    cap = contract.get("credit_cap")
    if cap is None:
        raise Refused("The contract has no credit_cap. Ask the owner for one before any paid job.")
    if len(set(args.job_ids)) != len(args.job_ids):
        raise Refused("A job is listed twice")
    chosen = [find(rows, job_id, "quoted") for job_id in args.job_ids]
    spent, held = totals(rows)
    wanted = sum((amount(row["cost"], "cost") for row in chosen), Decimal(0))
    if spent + held + wanted > Decimal(cap):
        raise Refused(
            f"Over the cap: spent {plain(spent)} + held {plain(held)} + quote {plain(wanted)} "
            f"is more than {plain(cap)}. Nothing was reserved."
        )
    for row in chosen:
        row["status"] = "reserved"
    return 0, {"reserved": args.job_ids, "held_now": plain(wanted)}


def release(args, contract, rows):
    if len(set(args.job_ids)) != len(args.job_ids):
        raise Refused("A job is listed twice")
    for row in [find(rows, job_id, "quoted", "reserved") for job_id in args.job_ids]:
        row.update(status="released", cost="0")
    return 0, {"released": args.job_ids}


def submit(args, contract, rows):
    row = find(rows, args.job_id, "reserved", "submitted")
    if row["status"] == "submitted" and not args.provider_job_id:
        raise Refused(f"{args.job_id} is already submitted. Do not send it again.")
    set_provider_id(rows, row, args.provider_job_id)
    row["status"] = "submitted"
    return 0, {"job_id": args.job_id, "job_status": "submitted"}


def finish(row, rows, args, status):
    if args.billed is None:
        raise Refused("Give --billed with the credits really charged, 0 if none")
    set_provider_id(rows, row, args.provider_job_id)
    if status == "completed":
        if not row.get("provider_job_id"):
            raise Refused("A completed job needs --provider-job-id")
        if settings_of(row).get("purpose") == "draft" and not args.expires_at:
            raise Refused("A draft expires. Give --expires-at")
        if args.expires_at:
            row["expires_at"] = stamp(args.expires_at)
        if args.output_path:
            row["output_path"] = args.output_path
    row["status"] = status
    row["cost"] = plain(args.billed)
    return 0, {"job_id": row["job_id"], "job_status": status, "billed": row["cost"]}


def complete(args, contract, rows):
    return finish(find(rows, args.job_id, "submitted"), rows, args, "completed")


def fail(args, contract, rows):
    if any(row["job_id"] == args.job_id and row["status"] == "reserved" for row in rows):
        raise Refused(f"{args.job_id} was never sent, so it cannot have failed. Use release.")
    return finish(find(rows, args.job_id, "submitted"), rows, args, "failed")


def unknown(args, contract, rows):
    find(rows, args.job_id, "submitted")["status"] = "unknown"
    return 0, {
        "job_id": args.job_id, "job_status": "unknown",
        "next": "The credits stay held. Look for this job in recent generations before sending again.",
    }


def resolve(args, contract, rows):
    row = find(rows, args.job_id, "unknown")
    if args.outcome != "submitted":
        return finish(row, rows, args, args.outcome)
    set_provider_id(rows, row, args.provider_job_id)
    if not row.get("provider_job_id"):
        raise Refused("A job found running needs --provider-job-id")
    row["status"] = "submitted"
    return 0, {"job_id": args.job_id, "job_status": "submitted"}


def refund(args, contract, rows):
    row = find(rows, args.job_id, *FINAL)
    returned = row["cost"]
    row["cost"] = "0"
    return 0, {"job_id": args.job_id, "job_status": row["status"], "refunded": returned}


def kept_seconds(contract, contract_path, rows):
    """Seconds of selected and waived takes per job, and takes that cannot be measured."""
    path = contract_file(contract_path, contract["take_log"])
    takes = read_csv(path)[1] if path.exists() else []
    fps = Fraction(str(contract["fps"]))
    jobs = {row["job_id"] for row in rows}
    kept, problems = {}, []
    for take in takes:
        if take.get("verdict") not in ("selected", "waived") or not take.get("job_id"):
            continue
        name = f"{take.get('shot_id')}/{take.get('take_id')}"
        try:
            frames = int(take.get("src_end_frame") or "") - int(take.get("src_start_frame") or "")
        except ValueError:
            frames = 0
        if take["job_id"] not in jobs:
            problems.append(f"{name}: job {take['job_id']} is not in the job log")
        elif frames <= 0:
            problems.append(f"{name}: no usable source frame range")
        else:
            kept[take["job_id"]] = kept.get(take["job_id"], Fraction(0)) + frames / fps
    return kept, problems


def due(args, contract, rows):
    now = args.now or datetime.now(timezone.utc)
    kept, _ = kept_seconds(contract, args.contract, rows)
    finalised = {
        settings_of(row).get("finalises") for row in rows if row["status"] in ("submitted", "unknown", "completed")
    }
    expiring, expired = [], []
    for row in rows:
        if row["status"] != "completed" or not row.get("expires_at") or row["job_id"] in finalised:
            continue
        left = parse_utc(row["expires_at"]) - now
        if left >= DUE_WITHIN:
            continue
        item = {
            "job_id": row["job_id"], "expires_at": row["expires_at"],
            "hours_left": round(left.total_seconds() / 3600, 1),
            # Finalising bills the whole draft, so show what is really used.
            "seconds_billed_to_finalise": row.get("seconds", ""),
            "seconds_kept": float(round(kept.get(row["job_id"], 0), 3)),
        }
        (expiring if left > timedelta(0) else expired).append(item)
    return 0, {"due": sorted(expiring, key=lambda item: item["hours_left"]), "expired": expired}


def summary(args, contract, rows):
    spent, held = totals(rows)
    cap = contract.get("credit_cap")
    kept, problems = kept_seconds(contract, args.contract, rows)
    seconds = sum(kept.values(), Fraction(0))
    result = {
        "jobs": {status: sum(row["status"] == status for row in rows) for status in STATUSES},
        "spent": plain(spent), "held": plain(held),
        "credit_cap": None if cap is None else plain(cap),
        "available": None if cap is None else plain(Decimal(cap) - spent - held),
        "usable_seconds": float(round(seconds, 3)),
        "cost_per_usable_second": None,
    }
    if problems:
        result["cost_note"] = "Cannot be calculated. Fix the take log: " + "; ".join(problems)
    elif not seconds:
        result["cost_note"] = "Cannot be calculated. No take from a paid job is selected or waived."
    else:
        result["cost_per_usable_second"] = float(round(Fraction(spent) / seconds, 4))
        if held:
            result["cost_note"] = "Held credits are not included. The cost can still rise."
    return 0, result


READ_ONLY = {"due": due, "summary": summary}
WRITERS = {
    "quote": quote, "reserve": reserve, "release": release, "submit": submit,
    "complete": complete, "fail": fail, "unknown": unknown, "resolve": resolve, "refund": refund,
}


def build_parser():
    parser = argparse.ArgumentParser(
        description=__doc__, epilog=WORKFLOW, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("contract", type=Path, help="production-contract.json")
    parser.add_argument("--lock-wait", type=float, default=5, help="seconds to wait for another writer")
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("quote", help="record a live estimate for a planned request")
    command.add_argument("request", type=Path, help="planned request JSON, see preflight.py --help")
    command.add_argument(
        "--cost-each", type=cost_argument, help="live quote for one take, in credits. Optional when the guard saw it",
    )
    command.add_argument("--quote-ref", default="", help="quote_ref of the live estimate. guard.py needs it")
    command.add_argument("--models", type=Path, default=DEFAULT_MODELS)
    command.add_argument(
        "--accept-unverified", action="append", default=[], metavar="CHECK",
        help="a preflight check you confirmed against a live source. Repeat as needed",
    )
    command = commands.add_parser("reserve", help="hold credits for quoted jobs, all or none")
    command.add_argument("job_ids", nargs="+", metavar="JOB_ID")
    command = commands.add_parser("release", help="free quoted or reserved jobs that will never be sent, all or none")
    command.add_argument("job_ids", nargs="+", metavar="JOB_ID")

    def job_command(name, help_text, billed=False, required=True):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("job_id")
        if name not in ("unknown", "refund"):
            command.add_argument("--provider-job-id", default="")
        if billed:
            command.add_argument("--billed", type=cost_argument, required=required, help="credits really charged")
            command.add_argument("--expires-at", type=time_argument, help="ISO 8601 with a zone. Needed for drafts")
            command.add_argument("--output-path", default="")
        return command

    job_command("submit", "mark as sent, or add the provider id")
    job_command("complete", "record a finished job", billed=True)
    job_command("fail", "record a confirmed failure", billed=True)
    job_command("unknown", "record a timeout and keep the credits held")
    command = job_command("resolve", "end an unknown job", billed=True, required=False)
    command.add_argument("--outcome", choices=("submitted", "completed", "failed"), required=True)
    job_command("refund", "set the cost of a finished job to 0 after a confirmed refund")

    command = commands.add_parser("due", help="list drafts with under 48 hours left")
    command.add_argument("--now", type=time_argument, help="use this time instead of the clock")
    commands.add_parser("summary", help="show spending and cost per usable second")
    return parser


def run(args):
    contract = load_contract(args.contract)
    if not contract.get("job_log"):
        raise Refused("The contract has no job_log. Add one before any paid job.")
    path = contract_file(args.contract, contract["job_log"])
    if args.command in READ_ONLY:
        return READ_ONLY[args.command](args, contract, read_log(path)[1])
    with locked(path, args.lock_wait):
        fields, rows = read_log(path)
        code, result = WRITERS[args.command](args, contract, rows)
        if code == 0:
            write_log(path, fields, rows)
            spent, held = totals(rows)
            cap = contract.get("credit_cap")
            result.update(spent=plain(spent), held=plain(held))
            if cap is not None and spent + held > Decimal(cap):
                result["warning"] = f"Spending is over the cap of {plain(cap)}. No new job can be reserved."
        return code, result


def main():
    args = build_parser().parse_args()
    try:
        code, result = run(args)
    except (Refused, OSError, ValueError, KeyError, TypeError, ArithmeticError) as error:
        message = str(error) if isinstance(error, Refused) else f"{type(error).__name__}: {error}"
        code, result = 1, {"error": message}
    print(json.dumps({"status": {0: "PASS", 1: "FAIL", 2: "UNVERIFIED"}[code], **result}, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
