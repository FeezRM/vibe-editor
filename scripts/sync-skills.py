"""Mirror the first-party Claude skills as real files so Windows clones work too."""
import argparse
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
names = "reel cut captions pacing show sound study delivery".split()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
stale = []
for name in names:
    relative = Path("skills")/("ig-"+name)/"SKILL.md"
    source = root/".claude"/relative
    target = root/".agents"/relative
    data = source.read_bytes()
    if not target.exists() or target.read_bytes() != data:
        stale.append(name)
        if not args.check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
if stale and args.check:
    sys.exit(f"Outdated skill copies {stale}. Run python scripts/sync-skills.py")
print(f"{len(names)} skill pairs in sync")
