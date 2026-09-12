"""EXP-010 freeze hasher. Keeper (no task answers inside).

Walks tasks/J-01 and tasks/J-02 (both attempts), hashes every frozen file,
and writes tasks/FREEZE.json. Worker-output paths (VERDICT.md, repro/,
artifacts/, memory/) and bytecode/caches are EXCLUDED so live runs don't
invalidate the freeze. Mirrors scripts/freeze_exp009.py exclusion rules.

Written in the EXP-010 design tick, BEFORE the snapshots exist (the runbook in
brief.md section 7 builds them next tick). Until then --verify reports the
snapshots missing and the gate's seal check refuses a verdict -- which is the
correct behaviour: no seal, no verdict.

Usage: python3 scripts/freeze_exp010.py [--verify]

--verify is read-only: recompute every digest and compare against
tasks/FREEZE.json without writing. Exit 0 = INTACT, 1 = TAMPERED.
"""

import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
TASKS = LAB / "experiments" / "EXP-010" / "tasks"

SNAPSHOTS = ("J-01/attempt-1", "J-01/attempt-2", "J-02/attempt-1", "J-02/attempt-2")

EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".hypothesis", "artifacts", "memory", "repro"}
EXCLUDE_FILES = {"ACCOUNT.md", "VERDICT.md"}
EXCLUDE_SUFFIX = {".pyc", ".pyo", ".db-shm", ".db-wal"}


def digest_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def digest_dir(root):
    files = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix in EXCLUDE_SUFFIX:
            continue
        if p.name in EXCLUDE_FILES:
            continue
        if any(part in EXCLUDE_DIRS for part in p.relative_to(root).parts):
            continue
        files[str(p.relative_to(root))] = digest_file(p)
    manifest = "\n".join(f"{k}:{v}" for k, v in files.items())
    return files, hashlib.sha256(manifest.encode()).hexdigest()


def compute_freeze():
    freeze = {"snapshots": {}}
    for snap in SNAPSHOTS:
        if not (TASKS / snap).is_dir():
            raise SystemExit(f"REFUSING TO FREEZE: snapshot dir missing: tasks/{snap}")
        files, dh = digest_dir(TASKS / snap)
        if not files:
            raise SystemExit(f"REFUSING TO FREEZE: snapshot has 0 files: tasks/{snap}")
        freeze["snapshots"][snap] = {"hash": dh, "files": files}
    return freeze


def main():
    import sys

    if "--verify" in sys.argv:
        recorded = json.loads((TASKS / "FREEZE.json").read_text())
        fresh = compute_freeze()
        files = mismatches = 0
        for snap, rec in recorded["snapshots"].items():
            files += len(rec["files"])
            cur = fresh["snapshots"].get(snap, {})
            if cur.get("hash") != rec["hash"] or cur.get("files") != rec["files"]:
                mismatches += 1
                print(f"MISMATCH {snap}")
        print(f"seal check: {files} files, {mismatches} mismatches ->",
              "INTACT" if mismatches == 0 else "TAMPERED")
        return 0 if mismatches == 0 else 1
    freeze = compute_freeze()
    (TASKS / "FREEZE.json").write_text(json.dumps(freeze, indent=2) + "\n")
    n = sum(len(v["files"]) for v in freeze["snapshots"].values())
    print(f"froze {n} files across {len(freeze['snapshots'])} snapshots -> tasks/FREEZE.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
