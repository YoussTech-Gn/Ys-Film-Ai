#!/usr/bin/env python3
"""Record every paid job once and keep spending under the approved cap.

Writes only the job_log named in the contract. Makes no network calls.
Exit 0 done, 1 refused, 2 unverified.
"""

import argparse
import csv
import json
import os
import re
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
    DEFAULT_MODELS, contract_file, load_contract, parse_utc, preflight, prompt_hash, read_csv, read_json,
    reference_files, settings_of,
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
CLOCK_SKEW = timedelta(minutes=2)
CHARGED_WITHIN = timedelta(minutes=15)  # how long after sending a charge may appear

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
  reconcile  at the end of a session. Compares the account with the log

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
        for name in ("purpose", "resolution", "aspect_ratio", "finalises", "repairs") if name in request
    }
    cost_each, source = priced_by(args, contract, request, rows)
    settings.update(price_source=source, quoted=plain(cost_each))
    if report.changed:
        settings["changed"] = report.changed
    if args.quote_ref:
        settings["quote_ref"] = args.quote_ref
    settings["shots"] = [shot["shot_id"] for shot in request.get("shots", [])]
    if report.names("UNVERIFIED"):
        settings["accepted_unverified"] = report.names("UNVERIFIED")
    files, missing = reference_files(request, contract, args.contract)
    if files:
        settings["reference_files"] = files
    prompt = prompt_hash(request, args.contract)
    if prompt:
        settings["prompt_sha256"] = prompt
    elif request.get("prompt_path"):
        missing.append(request["prompt_path"])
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
    if row["status"] == "reserved":
        now = stamp(datetime.now(timezone.utc))
        row["settings"] = json.dumps({**settings_of(row), "submitted_at": now}, sort_keys=True)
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


def history(args, path):
    """Account transactions as (items, when they were read, whether older ones are missing before `oldest`)."""
    if args.transactions:
        pages = [read_json(file) for file in args.transactions]
        items = [item for page in pages for item in (page["items"] if isinstance(page, dict) else page)]
        complete = any(isinstance(page, dict) and page.get("next_cursor", 0) is None for page in pages)
        read_at, source = None, "file"
        oldest = min((parse_utc(item["created_at"]) for item in items), default=None)
    else:
        seen = (read_guard(path) or {}).get("transactions")
        if not seen:
            raise Refused(
                "The guard saw no account history. Call the transactions tool, or save its answers as JSON files "
                "and give them with --transactions."
            )
        items, complete, source = seen["items"], seen["next"] is None, "guard"
        read_at, oldest = parse_utc(seen["read_at"]), seen["oldest"] and parse_utc(seen["oldest"])
    unique = {(item["created_at"], item["display_name"], str(item["credits"]), item["action"]) for item in items}
    found = [
        {"at": parse_utc(at), "name": name, "credits": Decimal(credits), "action": action}
        for at, name, credits, action in unique
    ]
    return sorted(found, key=lambda item: item["at"]), read_at, None if complete else oldest, source


def model_named(name, models):
    """The model id a display name stands for: "Higgsfield Soul V2" is soul_2. The longest match wins."""
    def words(text):
        found = re.findall(r"[a-z]+|\d+", re.sub(r"\bv(?=\d)", "", text.lower()))
        return f" {' '.join(found)} "

    return max((model for model in models if words(model) in words(name)), key=len, default=None)


def sent_time(row):
    settings = settings_of(row)
    text = settings.get("sent_at") or settings.get("submitted_at")
    return parse_utc(text) if text else None


def answered_time(row):
    """When the provider answered the call. The guard logs it, because its question can hold a call back."""
    text = settings_of(row).get("answered_at")
    return parse_utc(text) if text else sent_time(row)


def without_refunds(items):
    """Charges that still stand. A refund cancels the latest earlier charge of the same size, same name first."""
    charges, loose = [], []
    for item in items:
        if not item["credits"]:
            continue
        if item["action"] != "refund":
            if item["credits"] < 0:
                charges.append({**item, "credits": -item["credits"]})
            continue
        same = [charge for charge in charges if charge["credits"] == abs(item["credits"])]
        same = [charge for charge in same if charge["name"] == item["name"]] or same
        if same:
            charges.remove(same[-1])
        else:
            loose.append(item)
    return charges, loose


def reconcile(args, contract, rows):
    """Compare every charge in the account with the log. The account names no job, so model, size and time decide."""
    path = contract_file(args.contract, contract["job_log"])
    items, read_at, oldest, source = history(args, path)
    sent = [row for row in rows if row["status"] in ("submitted", "unknown", *FINAL)]
    # A log older than 2.3.0 also calls a job "failed" that was never sent.
    times = [sent_time(row) for row in sent if sent_time(row)]
    timeless = [row["job_id"] for row in sent if not sent_time(row) and amount(row["cost"], "cost")]
    if args.since is None and (timeless or not times):
        raise Refused("Give --since. " + (f"No sending time is logged for {', '.join(timeless)}." if timeless
                                          else "No job in this log was sent, so there is no start to count from."))
    since = args.since or min(times) - CLOCK_SKEW
    items = [item for item in items if item["at"] >= since and (args.until is None or item["at"] <= args.until)]
    sent = [row for row in sent if not sent_time(row) or (
        sent_time(row) >= since and (args.until is None or sent_time(row) <= args.until))]
    charges, loose = without_refunds(items)
    models = {row["model_version"] for row in rows} | {model["id"] for model in read_json(args.models)["models"]}
    for charge in charges:
        charge["model"] = model_named(charge["name"], models)

    def label(charge):
        return f"{charge['name']}, {plain(charge['credits'])} credits at {charge['at'].isoformat()}"

    def in_time(row, charge):
        time_sent = sent_time(row)
        return time_sent is None or time_sent - CLOCK_SKEW <= charge["at"] <= answered_time(row) + CHARGED_WITHIN

    problems, open_points, matched, left = [], [], [], list(charges)
    ended = [row for row in sent if row["status"] in FINAL and amount(row["cost"], "cost")]
    waiting = [row for row in sent if row["status"] in ("submitted", "unknown")]
    order = datetime.max.replace(tzinfo=timezone.utc)
    lost = []
    for group in (ended, waiting):
        for row in sorted(group, key=lambda row: sent_time(row) or order):
            cost = amount(row["cost"], "cost")
            fits = [c for c in left if c["credits"] == cost and in_time(row, c)]
            named = [c for c in fits if c["model"] == row["model_version"]]
            unnamed = [c for c in fits if c["model"] is None]
            fits = named or unnamed
            if fits:
                if not named:
                    open_points.append(f"{row['job_id']}: is {fits[0]['name']!r} the model {row['model_version']}?")
                left.remove(fits[0])
                matched.append({"job_id": row["job_id"], "credits": plain(cost), "charged_at": stamp(fits[0]["at"])})
                if not sent_time(row):
                    open_points.append(f"{row['job_id']}: matched by model and price only, no sending time is logged.")
                if row in waiting:
                    open_points.append(f"{row['job_id']} is {row['status']} and a charge fits it. Settle it.")
            else:
                lost.append(row)
    for row in lost:
        name, cost = row["job_id"], plain(amount(row["cost"], "cost"))
        other = next((c for c in left if c["model"] == row["model_version"] and in_time(row, c)), None)
        time_sent = sent_time(row)
        if row in waiting:
            twins = [
                item["job_id"] for item in waiting if item is not row and item not in lost
                and (item["model_version"], item["cost"]) == (row["model_version"], row["cost"])
            ]
            open_points.append(f"{name} is {row['status']} and no charge fits it. " + (
                f"{twins[0]} looks the same, so the charge may belong to either." if twins
                else "Check recent generations before you close it."))
        elif (oldest and (time_sent or since) < oldest) or (
            read_at and time_sent and answered_time(row) > read_at - CHARGED_WITHIN
        ):
            open_points.append(f"{name}: the history does not cover it. Read the transactions again, all pages.")
        elif other:
            left.remove(other)
            problems.append(f"{name}: the log says {cost} credits, the account shows {label(other)}.")
        else:
            problems.append(f"{name}: the log says {cost} credits, the account shows no such charge.")

    explained = []
    for charge in left:
        if charge["at"] in args.not_ours:
            explained.append(label(charge))
            continue
        hint = next((
            row["job_id"] for row in rows if row["model_version"] == charge["model"]
            and settings_of(row).get("quoted", row["cost"]) == plain(charge["credits"])
            and row["job_id"] not in [item["job_id"] for item in matched] and in_time(row, charge)
        ), None)
        problems.append(f"Not in the log: {label(charge)}." + (f" It may be {hint}." if hint else ""))
    unused = [at for at in args.not_ours if at not in [charge["at"] for charge in charges]]
    if unused:
        raise Refused(f"No charge at {unused[0].isoformat()}. Copy the time exactly.")
    open_points += [f"A refund fits no charge: {label(item)}." for item in loose]
    if oldest and oldest > since:
        open_points.append(f"The history starts at {stamp(oldest)}, after {stamp(since)}. Read the older pages.")
    result = {
        "history": source, "since": stamp(since), "matched": matched,
        "account_total": plain(sum((charge["credits"] for charge in charges), Decimal(0))),
        "log_total": plain(sum((amount(row["cost"], "cost") for row in ended), Decimal(0))),
        "problems": problems, "open": open_points,
    }
    if explained:
        result["not_ours"] = explained
    return 1 if problems else 2 if open_points else 0, result


READ_ONLY = {"due": due, "summary": summary, "reconcile": reconcile}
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
    command = commands.add_parser(
        "reconcile", help="compare the account's charges with the log",
        description="Exit 1: a charge or a job has no partner. Exit 2: something is still open.",
    )
    command.add_argument(
        "--transactions", type=Path, nargs="+", metavar="FILE",
        help="saved answers of the transactions tool. Not needed when the guard saw them",
    )
    command.add_argument("--since", type=time_argument, help="ignore older charges. Default: the first job sent")
    command.add_argument("--until", type=time_argument, help="ignore newer charges")
    command.add_argument(
        "--not-ours", type=time_argument, action="append", default=[], metavar="CREATED_AT",
        help="a charge the owner says belongs to other work. Repeat as needed",
    )
    command.add_argument("--models", type=Path, default=DEFAULT_MODELS)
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
