"""EXP-007 freeze hasher. Keeper (no task answers inside).

Walks tasks/T-01..T-04 (in-repo open set) and the sealed holdout dir
(outside the repo), hashes every frozen file, and writes tasks/FREEZE.json.
Worker-output paths (ACCOUNT.md, VERDICT.md, repro/, artifacts/, memory/)
and bytecode/caches are EXCLUDED so live runs don't invalidate the freeze.

Usage: python3 scripts/freeze_exp007.py [--verify]

--verify is read-only: recompute every digest and compare against
tasks/FREEZE.json without writing. Exit 0 = INTACT, 1 = TAMPERED.
(Added 2026-09-04: running the keeper in write mode to *check* the
seal was safe only because output is deterministic — this flag
removes the scare for EXP-008+.)
"""

import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
TASKS = LAB / "experiments" / "EXP-007" / "tasks"
HOLDOUT = Path("/Users/calebkotz/.hermes/myrmidon-holdout/EXP-007")

EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", "artifacts", "memory", "repro"}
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
    freeze = {"open": {}, "holdout": {}}
    for tid in ("T-01", "T-02", "T-03", "T-04"):
        files, dh = digest_dir(TASKS / tid)
        freeze["open"][tid] = {"hash": dh, "files": files}
    for hid in ("H-01", "H-02"):
        files, dh = digest_dir(HOLDOUT / hid)
        # Holdout contents stay sealed: commit per-file hashes + dir hash
        # (needed to verify the seal at gate evaluation), never the content.
        freeze["holdout"][hid] = {"hash": dh, "files": files}
    return freeze


def verify():
    import sys

    recorded = json.loads((TASKS / "FREEZE.json").read_text())
    fresh = compute_freeze()
    files = mismatches = 0
    for section in ("open", "holdout"):
        for tid, rec in recorded[section].items():
            files += len(rec["files"])
            cur = fresh[section].get(tid, {})
            if cur.get("hash") != rec["hash"] or cur.get("files") != rec["files"]:
                mismatches += 1
                print(f"MISMATCH {section} {tid}")
    print(f"seal check: {files} files, {mismatches} mismatches ->", "INTACT" if mismatches == 0 else "TAMPERED")
    sys.exit(0 if mismatches == 0 else 1)


def main():
    import sys

    if "--verify" in sys.argv:
        verify()
        return
    freeze = compute_freeze()
    out = TASKS / "FREEZE.json"
    out.write_text(json.dumps(freeze, indent=2, sort_keys=True) + "\n")
    print("wrote", out)
    for tid in ("T-01", "T-02", "T-03", "T-04"):
        print(f"open {tid}: {freeze['open'][tid]['hash']}")
    for hid in ("H-01", "H-02"):
        print(f"holdout {hid}: {freeze['holdout'][hid]['hash']}")


if __name__ == "__main__":
    main()
