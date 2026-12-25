"""Check that relative links and anchors resolve and that every file names the same version. Offline."""

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(([^()\s]+)\)")
VERSION = r"(\d+\.\d+\.\d+)"
VERSIONS = {
    "ys-film-ai/SKILL.md": rf'^  version: "{VERSION}"$',
    "README.md": rf"SKILL\.md is installed and says version {VERSION}\.",
    ".claude-plugin/plugin.json": rf'^  "version": "{VERSION}",$',
    "VALIDATION.md": rf"\A# Validation for {VERSION}$",
}


def prose(path):
    return re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.M | re.S)


def anchors(path):
    found = set()
    for title in re.findall(r"^#{1,6} +(.+?) *$", prose(path), re.M):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        number, name = 0, slug
        while name in found:
            number += 1
            name = f"{slug}-{number}"
        found.add(name)
    return found


def main():
    problems = []
    names = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    for name in names.splitlines():
        page = ROOT / name
        for link in LINK.findall(re.sub(r"`[^`\n]*`", "", prose(page))):
            if re.match(r"[a-z]+:", link):
                continue
            target, _, anchor = link.partition("#")
            file = page.parent / unquote(target.partition("?")[0]) if target else page
            if not file.exists():
                problems.append(f"{name}: {link} does not exist")
            elif anchor and file.suffix == ".md" and anchor not in anchors(file):
                problems.append(f"{name}: {link} has no such heading")
    # Installers such as `npx skills` skip a skill whose unquoted description contains ": ".
    skill = (ROOT / "ys-film-ai/SKILL.md").read_text(encoding="utf-8")
    description = re.search(r"^description: (.*)$", skill, re.M)
    if not description or not re.fullmatch(r'"(?:[^"\\]|\\.)+"', description[1]):
        problems.append("ys-film-ai/SKILL.md: description must be one double-quoted line")
    versions = {}
    for name, pattern in VERSIONS.items():
        match = re.search(pattern, (ROOT / name).read_text(encoding="utf-8"), re.M)
        versions[name] = match[1] if match else None
    if len(set(versions.values())) != 1 or None in versions.values():
        problems.append(f"Versions differ: {versions}")
    print("\n".join(problems) or "Links and versions are consistent.")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
