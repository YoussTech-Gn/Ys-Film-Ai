#!/usr/bin/env python3
"""Check a planned generation request before it is quoted or paid for.

Exit 0 pass, 1 fail, 2 unverified. Warnings do not change the exit code.
Reads local files only. The live model catalog wins over specs/models.json.
"""

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


DEFAULT_MODELS = Path(__file__).resolve().parents[1] / "specs" / "models.json"
SNAPSHOT_MAX_AGE_DAYS = 14
PURPOSES = ("final", "draft", "test")
ROLES = ("image", "video", "audio", "start_frame", "end_frame")
FRAME_ROLES = ("start_frame", "end_frame")
REQUEST_FIELDS = {
    "model", "purpose", "resolution", "aspect_ratio", "seconds", "setup_seconds",
    "takes", "shots", "references", "deliveries", "prompt_path", "finalises", "repairs",
}
SHOT_FIELDS = {"shot_id", "seconds"}
REFERENCE_FIELDS = {"role", "element", "path", "seconds", "real_person"}

REQUEST_HELP = """\
planned request (JSON object, unknown fields are refused):

  model          required. Model id from the catalog, not "auto"
  purpose        required. "final": must reach the delivery size
                 "draft": can be finalised later by the same model
                 "test": a cheap look, never delivered
  resolution     required. A value the model offers, for example "1080p"
  aspect_ratio   optional. For example "9:16"
  seconds        required for video. Full generated length, setup included
  setup_seconds  optional, default 0. Paid footage that is cut later
  takes          optional, default 1. Each take is one paid job. Count takes
                 you will send now, not repeats you may need later
  shots          list of {"shot_id", "seconds"}. "seconds" is optional and
                 defaults to the frame range in shot-plan.csv
  references     list of {"role", "element", "path", "seconds", "real_person"}
                 role: image, video, audio, start_frame or end_frame
                 element: id from the contract
                 path: the exact file you send. Required without an element.
                 With one, it overrides the element's "reference" in the log
                 seconds: needed for video and audio
                 real_person: true if a real face or voice is present. Needed
                 when there is no element, or when a character or voice
                 element is "owned" or "licensed"
  deliveries     optional list of delivery ids. Default: all in the contract
  prompt_path    optional. Copied into the job log
  finalises      optional. job_id of the draft this request finalises
  repairs        optional. job_id of the take this request repeats. Only one
                 input may differ from that job: the prompt, one reference,
                 or one setting

example:

  {
    "model": "seedance_2_6",
    "purpose": "final",
    "resolution": "1080p",
    "aspect_ratio": "9:16",
    "seconds": 18,
    "setup_seconds": 2,
    "takes": 1,
    "shots": [{"shot_id": "S01"}, {"shot_id": "S02", "seconds": 6}],
    "references": [
      {"role": "image", "element": "@Mara"},
      {"role": "video", "path": "previs/s01.mp4", "seconds": 8, "real_person": false}
    ],
    "deliveries": ["social"],
    "prompt_path": "prompts/s01-s02.md"
  }
"""


class Report:
    def __init__(self):
        self.checks = []
        self.changed = None  # what a repair changes, set by check_repairs

    def add(self, status, check, message):
        self.checks.append({"check": check, "status": status, "message": message})

    def passed(self, check, message):
        self.add("PASS", check, message)

    def fail(self, check, message):
        self.add("FAIL", check, message)

    def warn(self, check, message):
        self.add("WARN", check, message)

    def unverified(self, check, message):
        self.add("UNVERIFIED", check, message)

    @property
    def status(self):
        found = {check["status"] for check in self.checks}
        return next((status for status in ("FAIL", "UNVERIFIED") if status in found), "PASS")

    def names(self, status):
        return sorted({check["check"] for check in self.checks if check["status"] == status})


def read_json(path):
    # utf-8-sig also reads files saved by Windows editors that add a BOM.
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), parse_float=Decimal)


def is_number(value):
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool) and math.isfinite(value)


def show(value):
    return f"{float(value):g}"


def load_contract(path):
    contract = read_json(path)
    if not isinstance(contract, dict):
        raise ValueError("Contract must be a JSON object")
    if contract.get("schema_version") != "1.0.0":
        raise ValueError("Contract schema_version must be 1.0.0")
    for name in ("project_id", "fps", "shot_plan", "take_log", "elements", "deliveries"):
        if name not in contract:
            raise ValueError(f"Contract has no {name}")
    if Fraction(str(contract["fps"])) <= 0:
        raise ValueError("Contract fps must be positive")
    cap = contract.get("credit_cap")
    if cap is not None and (not is_number(cap) or cap < 0):
        raise ValueError("credit_cap must be a finite nonnegative number")
    return contract


def contract_file(contract_path, relative):
    return Path(contract_path).resolve().parent / relative


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, restval="")
        rows = list(reader)
        fields = list(reader.fieldnames or [])
    if len(fields) != len(set(fields)):
        raise ValueError(f"{path}: repeated column name")
    if any(None in row for row in rows):
        raise ValueError(f"{path}: a row has more cells than the header")
    return fields, rows


def split_ids(text):
    return [item.strip() for item in (text or "").split(";") if item.strip()]


def settings_of(row):
    try:
        settings = json.loads(row.get("settings") or "{}")
    except ValueError:
        return {}
    return settings if isinstance(settings, dict) else {}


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


def prompt_hash(request, contract_path):
    """SHA-256 of the prompt file, or None. Line endings do not count, because Git changes them on Windows."""
    if not request.get("prompt_path"):
        return None
    file = contract_file(contract_path, request["prompt_path"])
    if not file.is_file():
        return None
    return hashlib.sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def validate_request(request):
    """Raise ValueError on a malformed request, so a typo never skips a check."""
    if not isinstance(request, dict):
        raise ValueError("Request must be a JSON object")

    def known(item, allowed, label):
        if not isinstance(item, dict):
            raise ValueError(f"{label} must be a JSON object")
        extra = set(item) - allowed
        if extra:
            raise ValueError(f"Unknown {label} fields: " + ", ".join(sorted(extra)))

    def seconds(item, name, label, positive=True):
        value = item.get(name)
        if value is not None and (not is_number(value) or value < 0 or (positive and value == 0)):
            raise ValueError(f"{label} {name} must be a {'positive' if positive else 'nonnegative'} number")

    known(request, REQUEST_FIELDS, "request")
    for name in ("model", "purpose", "resolution"):
        if not isinstance(request.get(name), str) or not request[name]:
            raise ValueError(f"Request needs {name}")
    if request["purpose"] not in PURPOSES:
        raise ValueError("purpose must be one of: " + ", ".join(PURPOSES))
    for name in ("aspect_ratio", "prompt_path", "finalises", "repairs"):
        if name in request and (not isinstance(request[name], str) or not request[name]):
            raise ValueError(f"{name} must be a nonempty string")
    seconds(request, "seconds", "Request")
    seconds(request, "setup_seconds", "Request", positive=False)
    takes = request.get("takes", 1)
    if type(takes) is not int or takes < 1:
        raise ValueError("takes must be a positive integer")
    for name in ("shots", "references", "deliveries"):
        if not isinstance(request.get(name, []), list):
            raise ValueError(f"{name} must be a list")
    if not all(isinstance(item, str) for item in request.get("deliveries", [])):
        raise ValueError("deliveries must be a list of ids")

    for shot in request.get("shots", []):
        known(shot, SHOT_FIELDS, "shot")
        if not isinstance(shot.get("shot_id"), str) or not shot["shot_id"]:
            raise ValueError("Each shot needs a shot_id")
        seconds(shot, "seconds", shot["shot_id"])
    for reference in request.get("references", []):
        known(reference, REFERENCE_FIELDS, "reference")
        if reference.get("role") not in ROLES:
            raise ValueError("Reference role must be one of: " + ", ".join(ROLES))
        names = [reference[name] for name in ("element", "path") if name in reference]
        if not names or not all(isinstance(name, str) and name and ";" not in name for name in names):
            raise ValueError('Each reference needs an element or a path, without ";"')
        if "real_person" in reference and type(reference["real_person"]) is not bool:
            raise ValueError("real_person must be true or false")
        seconds(reference, "seconds", names[0])


def find_model(snapshot, model_id):
    return next((model for model in snapshot["models"] if model["id"] == model_id), None)


def check_age(report, model, today):
    age = (today - date.fromisoformat(model["verified_at"])).days
    if age > SNAPSHOT_MAX_AGE_DAYS:
        report.warn("snapshot_age", f"{model['id']} was verified {age} days ago. Confirm it in the live catalog.")


def check_length(report, request, limits, contract, contract_path):
    if request.get("seconds") is None:
        report.fail("length", "A video request needs seconds.")
        return
    total = Fraction(request["seconds"])
    setup = Fraction(request.get("setup_seconds") or 0)
    fps = Fraction(str(contract["fps"]))
    rows = {}
    if request.get("shots"):
        _, plan = read_csv(contract_file(contract_path, contract["shot_plan"]))
        rows = {row.get("shot_id", ""): row for row in plan}

    needed = setup
    attached = {reference.get("element") for reference in request.get("references", [])}
    seen = set()
    for shot in request.get("shots", []):
        shot_id = shot["shot_id"]
        if shot_id in seen:
            report.fail("shots", f"{shot_id} is listed twice.")
            continue
        seen.add(shot_id)
        row = rows.get(shot_id)
        if row is None:
            report.fail("shots", f"{shot_id} is not in the shot plan.")
            continue
        planned = None
        try:
            frames = int(row.get("end_frame") or "") - int(row.get("start_frame") or "")
            planned = Fraction(frames) / fps if frames > 0 else None
        except ValueError:
            pass
        length = Fraction(shot["seconds"]) if shot.get("seconds") is not None else planned
        if length is None:
            report.fail("shots", f"{shot_id} has no usable frame range. Give its seconds.")
            continue
        if planned is not None and length < planned:
            report.warn("shots", f"{shot_id} asks for {show(length)} s but the plan needs {show(planned)} s.")
        missing = set(split_ids(row.get("reference_ids"))) - attached
        if missing:
            report.warn("shots", f"{shot_id} plans {', '.join(sorted(missing))}, which the request does not attach.")
        needed += length
    if not request.get("shots"):
        report.warn("shots", "No shots listed, so the length was not compared with the shot plan.")

    if total < needed:
        report.fail("length", f"Shots plus setup need {show(needed)} s but the request is {show(total)} s.")
    longest = max(total, needed)
    low, high = limits.get("min_seconds"), limits.get("max_seconds")
    if high is None or low is None:
        report.unverified("length", "The snapshot has no confirmed length limit.")
    if high is not None and longest > high:
        report.fail(
            "length", f"{show(longest)} s with setup is over the {high} s limit. "
            "Split at a cut, never inside a continuous move.",
        )
    elif low is not None and total < low:
        report.fail("length", f"{show(total)} s is under the {low} s minimum.")
    elif limits.get("whole_seconds") and total.denominator != 1:
        report.fail("length", f"{show(total)} s is not a whole number of seconds.")
    elif high is not None and low is not None and total >= needed:
        report.passed("length", f"{show(total)} s fits {low} to {high} s.")


def check_references(report, request, limits):
    references = request.get("references", [])
    by_role = {role: [item for item in references if item["role"] == role] for role in ROLES}
    frames = [item for role in FRAME_ROLES for item in by_role[role]]
    # Start and end frames share the image limit in the catalog.
    counted = {"image": by_role["image"] + frames, "video": by_role["video"], "audio": by_role["audio"]}

    for kind, items in counted.items():
        if not items:
            continue
        limit = limits.get(f"{kind}_references")
        if limit is None:
            report.unverified("reference_count", f"No confirmed limit for {kind} references.")
        elif len(items) > limit:
            report.fail("reference_count", f"{len(items)} {kind} references, limit {limit}.")
        else:
            report.passed("reference_count", f"{len(items)} of {limit} {kind} references.")

    for kind in ("video", "audio"):
        items = counted[kind]
        if not items:
            continue
        check = f"{kind}_reference_seconds"
        lengths = [item.get("seconds") for item in items]
        if None in lengths:
            report.unverified(check, f"Give the seconds of every {kind} reference.")
        known = [Fraction(length) for length in lengths if length is not None]
        limit = limits.get(f"{kind}_total_seconds")
        if limit is None:
            message = f"No confirmed limit for the total seconds of {kind} references."
            (report.unverified if kind == "video" else report.warn)(check, message)
        elif sum(known) > limit:
            report.fail(check, f"{kind.capitalize()} references total {show(sum(known))} s, limit {limit} s.")
        elif None not in lengths:
            report.passed(check, f"{show(sum(known))} of {limit} s used.")
        clip = limits.get(f"{kind}_clip_seconds")
        for length in known if clip else ():
            if not clip[0] <= length <= clip[1]:
                report.fail(check, f"A {kind} reference is {show(length)} s. Each must be {clip[0]} to {clip[1]} s.")

    for role in FRAME_ROLES:
        if len(by_role[role]) > 1:
            report.fail("frames", f"Only one {role} is possible.")
    if not frames:
        return
    supported = limits.get("frame_images")
    if supported is False:
        report.fail("frames", "This model takes no start or end frame.")
    elif supported is None:
        report.unverified("frames", "Start and end frame support is not confirmed.")
    elif len(frames) < len(references):
        combined = limits.get("frames_with_references")
        if combined is False:
            report.fail("frames", "This model does not combine a start or end frame with references.")
        elif combined is None:
            report.unverified("frames", "Combining a start or end frame with references is not confirmed.")
        else:
            report.passed("frames", "Start or end frame may be combined with references.")
    else:
        report.passed("frames", "Start or end frame used without other references.")


def pixels(resolution):
    """Area of a video tier, from its 16:9 size. Other ratios keep about the same area."""
    if resolution.lower() == "4k":
        return 3840 * 2160
    match = re.fullmatch(r"(\d+)p", resolution.lower())
    return int(match[1]) ** 2 * Fraction(16, 9) if match else None


def check_resolution(report, request, model, contract, contract_path):
    limits = model["limits"]
    resolution = request["resolution"].lower()
    offered = [value.lower() for value in limits.get("resolutions") or []]
    if not offered:
        report.unverified("resolution", "The snapshot has no confirmed resolutions.")
    elif resolution not in offered:
        report.fail("resolution", f"{resolution} is not offered. Choose from {', '.join(offered)}.")
        return
    else:
        report.passed("resolution", f"{resolution} is offered.")

    draft = limits.get("draft")
    if request["purpose"] == "draft":
        if not draft:
            report.fail("draft", "This model has no draft that can be finalised. A second run is a new take.")
            return
        if resolution != draft["resolution"].lower():
            report.fail("draft", f"A draft must use {draft['resolution']}.")
            return
    elif draft and resolution == draft["resolution"].lower():
        report.warn("draft", f"{resolution} always creates a draft here, which expires. Use purpose draft to track it.")
    if model["output"] != "video":
        return

    deliveries = {item["id"]: item for item in contract["deliveries"]}
    wanted = request.get("deliveries") or list(deliveries)
    if not wanted:
        report.unverified("delivery", "The contract has no delivery to compare with.")
    for delivery_id in wanted:
        if delivery_id not in deliveries:
            report.fail("delivery", f"{delivery_id} is not in the contract.")
            continue
        profile = read_json(contract_file(contract_path, deliveries[delivery_id]["profile"]))
        if not isinstance(profile, dict):
            raise ValueError(f"Delivery profile {delivery_id} must be a JSON object")
        width, height = profile.get("width"), profile.get("height")
        if not all(type(side) is int and side > 0 for side in (width, height)):
            report.unverified("delivery", f"The {delivery_id} profile has no width and height.")
            continue
        size = f"{delivery_id} ({width}x{height})"
        reachable = [draft["resolution"].lower(), *draft["finalises_to"]] if request["purpose"] == "draft" else offered
        areas = [area for area in map(pixels, reachable) if area]
        chosen = pixels(resolution)
        if areas and max(areas) < width * height:
            report.fail("delivery", f"This model cannot reach {size} at any setting.")
        elif request["purpose"] == "test":
            report.passed("delivery", f"The model can reach {size}. This test is not a deliverable.")
        elif request["purpose"] == "draft":
            report.passed("delivery", f"The finalised draft can reach {size}.")
        elif chosen is None:
            report.unverified("delivery", f"The pixel size of {resolution} is not known.")
        elif chosen < width * height:
            report.fail("delivery", f"{resolution} is smaller than {size}.")
        else:
            report.passed("delivery", f"{resolution} covers {size}.")
            ratio = re.fullmatch(r"(\d+):(\d+)", request.get("aspect_ratio", ""))
            if ratio and int(ratio[1]) and int(ratio[2]):
                source = Fraction(int(ratio[1]), int(ratio[2]))
                source_width = math.sqrt(chosen * source)
                scale = max(width / source_width, height / (source_width / float(source)))
                if scale > 1.01:
                    report.warn("delivery", f"Cropping {ratio[0]} to {size} needs an upscale of about {scale:.2f}x.")


def check_consent(report, request, contract):
    elements = {element["id"]: element for element in contract["elements"]}
    before = len(report.checks)
    for reference in request.get("references", []):
        element_id = reference.get("element")
        real = reference.get("real_person")
        if element_id is None:
            name = reference["path"]
            if real is None:
                report.unverified("consent", f"{name}: state real_person, true or false.")
            elif real:
                report.fail("consent", f"{name}: a real face or voice needs a contract element with consent.")
            continue
        element = elements.get(element_id)
        if element is None:
            report.fail("consent", f"{element_id} is not in the contract.")
            continue
        rights = element.get("rights")
        personal = element.get("kind") in ("character", "voice")
        if rights not in ("owned", "licensed", "consented", "synthetic"):
            report.fail("consent", f"{element_id} has unknown rights.")
        elif rights == "consented":
            if not str(element.get("rights_ref") or "").strip():
                report.fail("consent", f"{element_id} is consented but has no rights_ref.")
        elif real:
            report.fail("consent", f"{element_id} shows a real person, so its rights must be consented, not {rights}.")
        elif personal and rights != "synthetic" and real is None:
            report.unverified("consent", f"{element_id} is {rights}. State real_person, true or false.")
    if len(report.checks) == before:
        report.passed("consent", "Every reference has usable rights.")


def parse_utc(text):
    """Read an ISO 8601 time that names its zone, and return it in UTC."""
    moment = datetime.fromisoformat(re.sub(r"[zZ]$", "+00:00", text.strip()))
    if moment.tzinfo is None:
        raise ValueError(f"{text} needs a time zone, for example 2026-12-29T10:00:00Z")
    return moment.astimezone(timezone.utc)


def check_finalises(report, request, contract, contract_path, now):
    """Finalising bills the whole draft, so it must exist, be alive and match."""
    job_id = request["finalises"]
    rows = []
    if contract.get("job_log"):
        path = contract_file(contract_path, contract["job_log"])
        rows = read_csv(path)[1] if path.exists() else []
    row = next((row for row in rows if row.get("job_id") == job_id), None)
    if row is None or row.get("status") != "completed":
        report.fail("finalises", f"{job_id} is not a completed job in the job log.")
        return
    problems = []
    if request["purpose"] != "final":
        problems.append("purpose must be final")
    if row.get("model_version") != request["model"]:
        problems.append(f"the draft was made with {row.get('model_version')}")
    if request.get("seconds") is None or Fraction(request["seconds"]) != Fraction(row.get("seconds") or 0):
        problems.append(f"the whole draft is billed, so seconds must be {row.get('seconds')}")
    if not row.get("expires_at"):
        report.unverified("finalises", f"{job_id} has no expires_at.")
    elif parse_utc(row["expires_at"]) <= now:
        problems.append(f"the draft expired at {row['expires_at']}")
    if problems:
        report.fail("finalises", f"{job_id}: " + "; ".join(problems) + ".")
    elif row.get("expires_at"):
        report.passed("finalises", f"{job_id} is still available.")


def changed_references(request, contract, contract_path, parent):
    """Names of the references that differ from the parent job, and names that cannot be compared."""
    def by_name(files, names):
        found = {name: [] for name in names}
        for item in files:
            found.setdefault(item["ref"], []).append(item)
        return found

    names = [item.get("element") or item["path"] for item in request.get("references", [])]
    new = by_name(reference_files(request, contract, contract_path)[0], names)
    old = by_name(settings_of(parent).get("reference_files", []), split_ids(parent.get("input_refs")))
    changed, unclear = [], []
    # A reference named by its path gets a new name with a new file. That is one swap, not two changes.
    gone, added = [name for name in old if name not in new], [name for name in new if name not in old]
    changed += [" -> ".join(pair) for pair in zip(gone, added)]
    changed += gone[len(added):] + added[len(gone):]
    for name in new:
        if name not in old:
            continue
        hashes = [sorted(item.get("sha256") or "" for item in side[name]) for side in (old, new)]
        if all(side and "" not in side for side in hashes):
            if hashes[0] != hashes[1]:
                changed.append(name)
        elif sorted(item["path"] for item in old[name]) != sorted(item["path"] for item in new[name]):
            changed.append(name)
        else:
            unclear.append(name)
    return changed, unclear


def defects(contract, contract_path, job_id):
    """(shot, failure class) of every defect logged for one job."""
    path = contract_file(contract_path, contract["take_log"])
    takes = read_csv(path)[1] if path.exists() else []
    return {
        (take.get("shot_id"), take["failure_class"]) for take in takes
        if take.get("job_id") == job_id and take.get("failure_class")
    }


def check_repairs(report, request, contract, contract_path):
    """A repair changes one input of a finished job, and the same method is not tried a third time."""
    rows = []
    if contract.get("job_log"):
        path = contract_file(contract_path, contract["job_log"])
        rows = read_csv(path)[1] if path.exists() else []
    jobs = {row.get("job_id"): row for row in rows}
    if not request.get("repairs"):
        shots = {shot["shot_id"] for shot in request.get("shots", [])}
        for row in rows:
            settings = settings_of(row)
            again = shots & set(settings.get("shots", []))
            if (
                again and row.get("status") == "completed" and settings.get("purpose") == request["purpose"]
                and row.get("job_id") != request.get("finalises")
            ):
                report.warn(
                    "repairs", f"{', '.join(sorted(again))} was already generated in {row['job_id']}. "
                    "If this repeats that take, name the job in repairs.",
                )
                break
        return
    parent = jobs.get(request["repairs"])
    if parent is None or parent.get("status") != "completed":
        report.fail("repairs", f"{request['repairs']} is not a completed job in the job log.")
        return

    before, changed, unclear = settings_of(parent), [], []
    old_prompt, new_prompt = before.get("prompt_sha256"), prompt_hash(request, contract_path)
    if old_prompt and new_prompt:
        changed += ["prompt"] if old_prompt != new_prompt else []
    elif parent.get("prompt_path") or request.get("prompt_path"):
        unclear.append("prompt")
    references, unknown = changed_references(request, contract, contract_path, parent)
    changed += [f"reference {name}" for name in references]
    unclear += [f"reference {name}" for name in unknown]
    changed += ["model"] if parent.get("model_version") != request["model"] else []
    for name in ("resolution", "aspect_ratio"):
        if str(before.get(name, "")).lower() != str(request.get(name, "")).lower():
            changed.append(name)
    if Fraction(parent.get("seconds") or 0) != Fraction(request.get("seconds") or 0):
        changed.append("seconds")
    if set(before.get("shots", [])) != {shot["shot_id"] for shot in request.get("shots", [])}:
        changed.append("shots")

    if len(changed) > 1:
        report.fail(
            "repairs", f"{len(changed)} things differ from {parent['job_id']}: {', '.join(changed)}. Change one. "
            "If the plan really changes, it is a new approach: leave repairs out and tell the owner.",
        )
        return
    if unclear:
        report.unverified(
            "repairs", f"No hash to compare for {', '.join(unclear)}. Confirm that only one thing differs.",
        )
    report.changed = method = changed[0].split(" ")[0] if changed else "nothing"

    # Walk back over the repairs that used the same method.
    chain, row = [parent["job_id"]], parent
    while settings_of(row).get("changed") == method:
        row = jobs.get(settings_of(row).get("repairs"))
        if row is None or row["job_id"] in chain:
            break
        chain.append(row["job_id"])
    if method == "nothing" and len(chain) > 1:
        report.fail("repairs", f"This request was already sent {len(chain)} times unchanged. Switch method.")
    elif len(chain) > 2:
        found = [defects(contract, contract_path, job) for job in chain[:3]]
        if set.intersection(*found):
            report.fail(
                "repairs", f"The same defect came back after {len(chain) - 1} repairs of the {method}. Switch method.",
            )
        elif not all(found):
            report.unverified(
                "repairs", f"The {method} was already repaired {len(chain) - 1} times and take-log.csv does not say "
                "whether the defect is the same. If it is, switch method.",
            )
    if "repairs" not in report.names("FAIL") + report.names("UNVERIFIED"):
        report.passed("repairs", f"Compared with {parent['job_id']}, this changes: {''.join(changed) or 'nothing'}.")


def preflight(request, contract, contract_path, snapshot, now=None):
    """Check one planned request and return a Report."""
    validate_request(request)
    now = now or datetime.now(timezone.utc)
    report = Report()
    if contract.get("credit_cap") is None:
        report.warn("credit_cap", "The contract has no credit_cap. You can plan and record quotes, but reserve refuses.")
    check_consent(report, request, contract)
    if request.get("finalises"):
        check_finalises(report, request, contract, contract_path, now)
    check_repairs(report, request, contract, contract_path)
    model = find_model(snapshot, request["model"])
    if model is None:
        report.unverified("model", f"{request['model']} is not in the snapshot, so its limits were not checked.")
        return report
    check_age(report, model, now.date())
    if model["output"] == "video":
        check_length(report, request, model["limits"], contract, contract_path)
    check_references(report, request, model["limits"])
    check_resolution(report, request, model, contract, contract_path)
    return report


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, epilog=REQUEST_HELP, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("contract", type=Path, help="production-contract.json")
    parser.add_argument("request", type=Path, help="planned request, described below")
    parser.add_argument("--models", type=Path, default=DEFAULT_MODELS, help="model snapshot to use")
    args = parser.parse_args()
    try:
        contract = load_contract(args.contract)
        report = preflight(read_json(args.request), contract, args.contract, read_json(args.models))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as error:
        print(json.dumps({"status": "FAIL", "error": f"{type(error).__name__}: {error}"}, indent=2))
        return 1
    print(json.dumps({"status": report.status, "checks": report.checks}, indent=2, ensure_ascii=True))
    return {"PASS": 0, "FAIL": 1, "UNVERIFIED": 2}[report.status]


if __name__ == "__main__":
    sys.exit(main())
