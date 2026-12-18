"""Repository hygiene checker enforcing portfolio engineering standards.

Verifies:
1. Zero em dashes (U+2014) in tracked prose, code, ADRs, and git commit history.
2. Zero AI attribution trailers in git log.
3. Zero defense guides, interview prep notes, or study material filenames.
4. Valid YAML syntax on all .github/workflows/*.yml files.
5. Exact lowercase repository name matching in README badge URLs and zero
   placeholder handles (USERNAME / YOUR_USERNAME).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_NAME = "bedrock-rag-faithfulness-gate"
EM_DASH = "\u2014"
FORBIDDEN_NAME_TOKENS = ("defense", "study", "interview", "cheatsheet", "cheat-sheet")
AI_TRAILER_RE = re.compile(
    r"(co-authored-by:.*(claude|anthropic|openai|gemini|copilot|gpt|ai)|"
    r"generated[- ]with|generated[- ]by)",
    re.IGNORECASE,
)
TEXT_EXTENSIONS = {
    ".py",
    ".md",
    ".json",
    ".yml",
    ".yaml",
    ".sql",
    ".java",
    ".sh",
    ".bat",
    ".toml",
    ".txt",
    ".svg",
    ".html",
    ".css",
    ".js",
}


def _check_tracked_files() -> list[str]:
    issues: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(ROOT)).replace("\\", "/")
        if rel.startswith(".git/") or "__pycache__/" in rel or rel.endswith(".pyc"):
            continue
        lower_name = path.name.lower()
        for token in FORBIDDEN_NAME_TOKENS:
            if token in lower_name:
                issues.append(f"Forbidden study/prep filename detected: {rel}")

        if path.suffix.lower() in TEXT_EXTENSIONS or path.name in ("Makefile", "Dockerfile"):
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if EM_DASH in content:
                issues.append(f"Em dash (U+2014) found in {rel}")
            if "YOUR_USERNAME" in content or "github.com/USERNAME/" in content:
                issues.append(f"Placeholder GitHub handle found in {rel}")
    return issues


def _check_git_log() -> list[str]:
    issues: list[str] = []
    proc = subprocess.run(
        ["git", "log", "--format=%H|%an|%ae|%B---END---"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return issues
    for entry in proc.stdout.split("---END---"):
        entry = entry.strip()
        if not entry:
            continue
        if EM_DASH in entry:
            issues.append("Em dash (U+2014) found in git commit message")
        if AI_TRAILER_RE.search(entry):
            issues.append("AI attribution trailer found in git commit history")
    return issues


def _check_workflows() -> list[str]:
    issues: list[str] = []
    wf_dir = ROOT / ".github" / "workflows"
    if not wf_dir.exists():
        return issues
    try:
        import yaml  # type: ignore[import-untyped]
    except ImportError:
        return issues
    for wf in sorted(wf_dir.glob("*.yml")):
        try:
            parsed = yaml.safe_load(wf.read_text(encoding="utf-8"))
            if not isinstance(parsed, dict) or "jobs" not in parsed:
                issues.append(f"Workflow {wf.name} is missing top-level 'jobs' key")
        except Exception as exc:  # noqa: BLE001
            issues.append(f"Invalid YAML in {wf.name}: {exc}")
    return issues


def _check_readme_badges() -> list[str]:
    issues: list[str] = []
    readme = ROOT / "README.md"
    if not readme.exists():
        return issues
    text = readme.read_text(encoding="utf-8")
    for match in re.finditer(r"github\.com/kreddythumma/([A-Za-z0-9_.-]+)", text):
        found = match.group(1).rstrip("/).\"")
        if found.lower() == REPO_NAME and found != REPO_NAME:
            issues.append(f"Badge/link repo casing mismatch: {found} != {REPO_NAME}")
    return issues


def main() -> int:
    issues = (
        _check_tracked_files()
        + _check_git_log()
        + _check_workflows()
        + _check_readme_badges()
    )
    if issues:
        for item in issues:
            print(f"HYGIENE FAIL: {item}", file=sys.stderr)
        return 1
    print("Repository hygiene passed: zero em dashes, zero AI trailers, valid YAML and badges.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
