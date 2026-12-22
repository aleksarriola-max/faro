"""Stop a commit that carries a secret or a real person's contact. Standard library only. Run: python scripts/guard.py

Ideas from our night-desk (guard.sh) and Hult Edge (secret scan) projects. It prints the file and line, never the value.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}", "AWS key": r"\bAKIA[0-9A-Z]{16}\b",
    "API key": r"\b(?:sk|pk|gsk|xai|abx|mbx|pt_live)[-_][A-Za-z0-9_-]{20,}", "JWT": r"\beyJ[\w-]{15,}\.[\w-]{15,}\.[\w-]{10,}",
    "filled setting": r"(?m)^(?:export )?[A-Z_]*(?:API_KEY|SECRET|TOKEN|PASSWORD)=[^\s$<.\"']{8,}",
}
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
FAKE = re.compile(r"(?:^|\.)(?:example\.(?:com|org|net)|x\.com|ngo\.org|evil\.org|test|invalid|localhost)$")
PHONE = re.compile(r"(?<![\w.\-/=])\+\d[\d\s().-]{8,}\d")
TEXT = {".py", ".md", ".txt", ".jsonl", ".json", ".js", ".html", ".css", ".yml", ".toml", ".example", ".svg", ""}


def check(name: str, text: str) -> list[str]:
    bad = [(m.start(), kind) for kind, rx in SECRET.items() for m in re.finditer(rx, text)]
    bad += [(m.start(), "email of a real domain") for m in EMAIL.finditer(text) if not FAKE.search(m.group(1).lower())]
    bad += [(m.start(), "phone that is not a 555 number") for m in PHONE.finditer(text) if "555" not in m.group()]
    return [f"{name}:{text.count(chr(10), 0, at) + 1}: {kind}" for at, kind in sorted(bad)]


def main() -> int:
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    found = []
    for f in filter(None, files):
        p = ROOT / f
        if p.name == ".env" or p.suffix == ".pem":
            found.append(f"{f}: this file must not be in the repository")
        elif p.suffix in TEXT and p.is_file():
            found += check(f, p.read_text(errors="ignore"))
    print("\n".join(found) or f"clean: {len(files)} files")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
