#!/usr/bin/env python3
"""Create a new project: contract, shot plan, take log, job log and delivery profile.

Never overwrites. If any target file exists, nothing is created.
Exit 0 created, 1 refused. Makes no network calls.
"""

import argparse
import csv
import json
import math
import os
import re
import sys
from fractions import Fraction
from pathlib import Path

from preflight import read_csv, split_ids


ASSETS = Path(__file__).resolve().parents[1] / "assets"
CONTRACT, SHOT_PLAN, TAKE_LOG, JOB_LOG = (
    "production-contract.json", "shot-plan.csv", "take-log.csv", "job-log.csv",
)
SHOT_PLAN_HEADER = (
    "shot_id,story_purpose,start_frame,end_frame,source_pts,reference_ids,entry_state,action,exit_state,"
    "camera,lighting,audio_hit,method,risk,approval,evidence,dialogue,dialogue_lang,spatial_control"
)


class Refused(Exception):
    pass


def parse_json(data):
    def reject(name):
        raise ValueError(f"{name} is not valid JSON")

    return json.loads(data.decode("utf-8-sig"), parse_constant=reject)


def read_profile(path, fps):
    """Return the profile bytes. Director's validate_contract.py checks every field later."""
    if not path.is_file():
        raise Refused(f"Delivery profile not found: {path}")
    data = path.read_bytes()
    profile = parse_json(data)
    if not isinstance(profile, dict):
        raise Refused(f"Delivery profile must be a JSON object: {path}")
    if "fps" in profile and Fraction(str(profile["fps"])) != Fraction(fps):
        raise Refused(f"Profile fps {profile['fps']} differs from project fps {fps}")
    return data


def read_shot_plan(path):
    """Return the plan bytes and the element ids it uses."""
    if not path.is_file():
        raise Refused(f"Shot plan not found: {path}")
    fields, rows = read_csv(path)
    if "shot_id" not in fields:
        raise Refused(f"No shot_id column in {path}")
    return path.read_bytes(), sorted({name for row in rows for name in split_ids(row.get("reference_ids"))})


def parse_cap(text):
    try:
        cap = float(text)
    except ValueError:
        cap = math.nan
    if not math.isfinite(cap) or cap < 0:
        raise Refused(f"credit_cap must be a finite nonnegative number: {text!r}")
    return int(cap) if cap.is_integer() else cap


def create(folder, files):
    """Write every file or none. Only removes what this call created."""
    taken = [name for name in files if os.path.lexists(folder / name)]
    if taken:
        raise Refused(f"Already in {folder}: {', '.join(taken)}. Nothing was created.")
    new_folders = [path for path in (folder, *folder.parents) if not path.exists()]
    written = []
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            # Mode "x" also refuses a file that appeared after the check above.
            with (folder / name).open("xb") as handle:
                written.append(folder / name)
                handle.write(data)
    except BaseException:
        for path in written:
            path.unlink(missing_ok=True)
        for path in new_folders:
            try:
                path.rmdir()
            except OSError:
                break
        raise


def init_project(args):
    schema = parse_json((ASSETS / "production-contract.schema.json").read_bytes())
    fields = schema["properties"]
    if not re.fullmatch(fields["project_id"]["pattern"], args.project_id):
        raise Refused(
            f"Bad project id: {args.project_id!r}. Use 1 to 64 lowercase letters, digits and hyphens, "
            "starting with a letter or digit."
        )
    if not re.fullmatch(fields["fps"]["pattern"], args.fps):
        raise Refused(f"Bad fps: {args.fps!r}. Use a whole number or a fraction, for example 24 or 24000/1001.")
    cap = None if args.credit_cap is None else parse_cap(args.credit_cap)
    profile = read_profile(args.profile, args.fps)
    profile_name = args.profile.name
    if profile_name.casefold() in (CONTRACT, SHOT_PLAN, TAKE_LOG, JOB_LOG):
        raise Refused(f"Rename the profile. {profile_name} is the name of another project file.")

    todo = []
    if args.shot_plan:
        shot_plan, used = read_shot_plan(args.shot_plan)
        approval = f"NOT CHECKED. Read the approval column of {SHOT_PLAN}."
        if used:
            todo.append("Declare these in the contract elements, with kind and rights: " + ", ".join(used))
    else:
        shot_plan = (SHOT_PLAN_HEADER + "\n").encode()
        approval = "MISSING. No Director plan was given, so nobody has approved the creative direction."
    if cap is None:
        todo.append("No credit_cap. Paid jobs are refused until the owner sets one.")

    contract = {
        "schema_version": fields["schema_version"]["const"],
        "project_id": args.project_id,
        "mode": args.mode,
        "fps": args.fps,
        "shot_plan": SHOT_PLAN,
        "take_log": TAKE_LOG,
        "job_log": JOB_LOG,
        "elements": [],
        "deliveries": [{"id": args.profile.stem, "profile": profile_name}],
    }
    if cap is not None:
        contract["credit_cap"] = cap

    folder = args.folder.resolve()
    # The contract goes last, so an interrupted run never looks like a project.
    files = {
        profile_name: profile,
        SHOT_PLAN: shot_plan,
        TAKE_LOG: (ASSETS / TAKE_LOG).read_bytes(),
        JOB_LOG: (ASSETS / JOB_LOG).read_bytes(),
        CONTRACT: (json.dumps(contract, indent=2, ensure_ascii=False) + "\n").encode(),
    }
    create(folder, files)
    return {
        "project": str(folder), "created": list(files), "mode": args.mode,
        "creative_approval": approval, "todo": todo,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="project folder, created if needed")
    parser.add_argument("--project-id", required=True, help="lowercase letters, digits and hyphens")
    parser.add_argument("--fps", required=True, help="for example 24 or 24000/1001")
    parser.add_argument("--profile", type=Path, required=True, help="existing delivery profile JSON, copied in")
    parser.add_argument("--mode", choices=("narrative", "commercial", "hybrid"), default="hybrid",
                        help="default: hybrid")
    parser.add_argument("--credit-cap", help="only the limit the owner approved. Left out when not given")
    parser.add_argument("--shot-plan", type=Path, help="Director's shot-plan.csv, copied in")
    args = parser.parse_args()
    try:
        code, result = 0, init_project(args)
    except (Refused, OSError, ValueError, ArithmeticError, csv.Error) as error:
        message = str(error) if isinstance(error, Refused) else f"{type(error).__name__}: {error}"
        code, result = 1, {"error": message}
    print(json.dumps({"status": "FAIL" if code else "PASS", **result}, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
