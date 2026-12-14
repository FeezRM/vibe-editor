"""Review the Git index before publishing. This checks the candidate diff, not all history."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root)


def check():
    git("diff", "--cached", "--check")
    paths = git("diff", "--cached", "--no-renames", "--diff-filter=ACMRT", "--name-only", "-z").decode().split("\0")
    private = re.compile(r"(^|/)(?:projects|outputs|exports|vendor|brand|\.venv[^/]*|node_modules|\.env[^/]*|"
                         r"settings\.local\.json|\.mcp\.json|raw|transcript|variants|\.codex)(/|$)", re.I)
    suspect = re.compile(r"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:Users|home)/[^/\s]+/|"
                         r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|gh[pousr]_[a-z0-9]{30,}|"
                         r"github_pat_\w{30,}|sk-[a-z0-9_-]{25,}|AKIA[A-Z0-9]{16}|"
                         r"(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*['\"][^\s'\"]{8,}|"
                         r"(?:https?://)[^\s/]+:[^\s/]+@)")
    issues = []
    for name in filter(None, paths):
        blob = git("show", ":"+name)
        # Only the reviewed, synthetic before/after preview may ship as binary media.
        if name == "docs/assets/demo.gif":
            if sha256(blob).hexdigest() != "a3b4326f86f17d80bc707b4a96cca1e7766f0bdb97843f45f0edabd5ef428482":
                issues.append(f"{name} — preview changed, review the source and update its digest")
            continue
        if (private.search(name) or Path(name).suffix.lower() not in
                {".py", ".md", ".txt", ".json", ".sh", ".yml", ".yaml", ".mjs", ".ps1", ".toml"}
                and name not in {".gitignore", ".gitattributes", "LICENSE", "uv.lock", "docs/assets/cover.svg"}
                or len(blob) > 500000 or b"\0" in blob):
            issues.append(f"{name} — unexpected file type, size or private location")
            continue
        for i, line in enumerate(blob.decode("utf8").splitlines(), 1):
            if suspect.search(line):
                issues.append(f"{name}:{i} — possible local path or secret")
    subprocess.run([sys.executable, "scripts/sync-skills.py", "--check"], cwd=root, check=True)
    if issues:
        sys.exit("\n".join(issues))
    print(f"Checked {len(paths)-1} staged files. Inspect the staged diff and outgoing commits manually too.")


if __name__ == "__main__":
    check()
