"""Notice when the contract schema differs from the recorded Director version. Offline.

To take a new schema from a Director checkout, run this one line from the skill folder:

    python tests/test_schema_pin.py --update PATH_TO_YS_DIRECTOR

It copies the schema committed at HEAD and rewrites assets/schema-pin.json.
"""

import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "ys-film-ai" / "assets"
SCHEMA = ASSETS / "production-contract.schema.json"
PIN = ASSETS / "schema-pin.json"
SOURCE_REPO = "https://github.com/YoussTech-Gn/Ys-Director"
SOURCE_PATH = "ys-director/assets/production-contract.schema.json"


def digest(data):
    """Hash with LF line endings, so a Windows checkout gives the same value."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def version(data):
    return json.loads(data)["properties"]["schema_version"]["const"]


def matches(data, pin):
    return digest(data) == pin["sha256"] and version(data) == pin["schema_version"]


def update(checkout):
    def git(*args):
        return subprocess.run(["git", "-C", checkout, *args], check=True, capture_output=True).stdout

    # Read the committed file, not the working copy, which may be edited or have CRLF endings.
    data = git("show", f"HEAD:{SOURCE_PATH}")
    commit = git("log", "-1", "--format=%H", "HEAD", "--", f":/{SOURCE_PATH}").decode().strip()
    pin = {
        "source_repo": SOURCE_REPO, "source_path": SOURCE_PATH, "commit": commit,
        "schema_version": version(data), "sha256": digest(data),
    }
    SCHEMA.write_bytes(data)
    PIN.write_bytes((json.dumps(pin, indent=2) + "\n").encode())


class SchemaPinTests(unittest.TestCase):
    def setUp(self):
        self.schema = SCHEMA.read_bytes()
        self.pin = json.loads(PIN.read_text(encoding="utf-8"))

    def test_local_copy_matches_the_pin(self):
        self.assertTrue(
            matches(self.schema, self.pin),
            "The schema changed. Do not edit it here. Update it from Director: "
            "python tests/test_schema_pin.py --update PATH_TO_YS_DIRECTOR",
        )

    def test_changed_schema_fails(self):
        changed = self.schema.replace(b'"minItems": 1', b'"minItems": 2')
        self.assertNotEqual(changed, self.schema)
        self.assertFalse(matches(changed, self.pin))

    def test_windows_line_endings_match(self):
        unix = self.schema.replace(b"\r\n", b"\n")
        self.assertTrue(matches(unix.replace(b"\n", b"\r\n"), self.pin))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--update"] and len(sys.argv) == 3:
        update(sys.argv[2])
    else:
        unittest.main()
