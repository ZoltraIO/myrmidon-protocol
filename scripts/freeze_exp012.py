"""EXP-012 freeze hasher. Keeper (no task answers inside).

Walks tasks/J-01/attempt-2, hashes every frozen file, writes tasks/FREEZE.json.

EXP-012 runs ONE snapshot family: `J-01/attempt-2`, a read-only byte copy of
experiments/EXP-011/tasks/J-01/attempt-2/ (the snapshot EXP-011's property-level
lead was observed on -- brief.md section 2). EXP-011's tree and seal are never
written. Three independent statements are made, and each is verified rather than
asserted:

  1. EXP-011's own seal is INTACT  -> the source tree is still the frozen one
     (re-verified with scripts/freeze_exp011.py's own exclusion rules, its single
     source of truth for hashing).
  2. every EXP-012 file is byte-identical to its EXP-011 counterpart -> the copy
     is the frozen snapshot, not a re-edit of it.
  3. EXP-012's own seal covers the copy -> the gate can refuse a verdict if the
     copy is edited after freeze.

Worker-output paths (VERDICT.md, repro/, artifacts/, memory/) and bytecode/caches
are EXCLUDED so live runs don't invalidate the freeze (same rules as
freeze_exp011.py, imported rather than re-typed).

Usage:
  python3 scripts/freeze_exp012.py                      # write tasks/FREEZE.json
  python3 scripts/freeze_exp012.py --verify             # read-only: INTACT/TAMPERED
  python3 scripts/freeze_exp012.py --verify --tasks-root /tmp/x/tasks
  python3 scripts/freeze_exp012.py --tamper-test        # self-contained proof the
                                                        # hasher detects one flipped byte
  python3 scripts/freeze_exp012.py --help               # usage only; writes NOTHING

A BARE invocation is the WRITE path (by design: a fresh substrate must be sealed
before it can be used), so asking this script for `--help` used to seal the tree.
The observed effect was nil — the write is deterministic, so a re-freeze of an
untouched copy reproduces `FREEZE.json` byte for byte — but an instrument that
writes when you ask it a question is a footgun, and a 2026-09-12 lab tick fired
it. `--help`/`-h` now prints this docstring and exits 0 without touching disk.

--verify is read-only: recompute every digest and compare against tasks/FREEZE.json
without writing. Exit 0 = INTACT, 1 = TAMPERED. --tamper-test needs a scratch dir
only; it never touches experiments/EXP-011 or experiments/EXP-012 on disk.
"""

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent

DEFAULT_TASKS = LAB / "experiments" / "EXP-012" / "tasks"
SRC_EXP = LAB / "experiments" / "EXP-011"
SRC_ROOT = SRC_EXP / "tasks"          # EXP-011's frozen tree (read-only source)
SRC_SNAPSHOT = "J-01/attempt-2"

SNAPSHOTS = ("J-01/attempt-2",)

sys.path.insert(0, str(LAB / "scripts"))
import freeze_exp011  # noqa: E402  (keeper of the exclusion rules + digest_dir)


def digest_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def digest_dir(root):
    """EXP-011's exclusion rules, applied to whatever root is handed in."""
    files = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix in freeze_exp011.EXCLUDE_SUFFIX:
            continue
        if p.name in freeze_exp011.EXCLUDE_FILES:
            continue
        if any(part in freeze_exp011.EXCLUDE_DIRS for part in p.relative_to(root).parts):
            continue
        files[str(p.relative_to(root))] = digest_file(p)
    manifest = "\n".join(f"{k}:{v}" for k, v in files.items())
    return files, hashlib.sha256(manifest.encode()).hexdigest()


def compute_freeze(tasks_root):
    freeze = {"snapshots": {}}
    for snap in SNAPSHOTS:
        if not (tasks_root / snap).is_dir():
            raise SystemExit(f"REFUSING TO FREEZE: snapshot dir missing: tasks/{snap}")
        files, dh = digest_dir(tasks_root / snap)
        if not files:
            raise SystemExit(f"REFUSING TO FREEZE: snapshot has 0 files: tasks/{snap}")
        freeze["snapshots"][snap] = {"hash": dh, "files": files}
    return freeze


def source_problems():
    """EXP-011 seal INTACT + EXP-012 copy byte-identical to the EXP-011 source.

    Returns a list of problem strings ([] == the copy is provably the frozen snapshot).
    """
    problems = []
    try:
        src_seal = json.loads((SRC_EXP / "tasks" / "FREEZE.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        return [f"cannot read EXP-011 FREEZE.json: {e}"]
    # 1. the source is still the frozen source
    for snap in freeze_exp011.SNAPSHOTS:
        try:
            files, dh = freeze_exp011.digest_dir(SRC_ROOT / snap)
        except FileNotFoundError:
            problems.append(f"source {snap}: directory missing")
            continue
        rec = src_seal["snapshots"].get(snap)
        if rec is None:
            problems.append(f"source {snap}: not in EXP-011 FREEZE.json")
        elif dh != rec["hash"] or files != rec["files"]:
            problems.append(f"source {snap}: EXP-011 seal TAMPERED — the copy has no "
                            "frozen source to be a copy of")
    # 2. the copy equals the source, file for file
    for snap in SNAPSHOTS:
        dst = DEFAULT_TASKS / snap
        src = SRC_ROOT / snap
        if not dst.is_dir():
            problems.append(f"copy {snap}: directory missing")
            continue
        if not src.is_dir():
            problems.append(f"copy {snap}: source directory missing")
            continue
        dfiles, _ = digest_dir(dst)
        sfiles, _ = digest_dir(src)
        for rel in sorted(set(sfiles) | set(dfiles)):
            if rel not in dfiles:
                problems.append(f"copy {snap}/{rel}: missing from EXP-012")
            elif rel not in sfiles:
                problems.append(f"copy {snap}/{rel}: extra file, not in the frozen source")
            elif dfiles[rel] != sfiles[rel]:
                problems.append(f"copy {snap}/{rel}: bytes differ from the frozen source")
    return problems


def verify(tasks_root, seal_path=None):
    seal_path = seal_path or (tasks_root / "FREEZE.json")
    try:
        recorded = json.loads(seal_path.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"seal check: NO SEAL at {seal_path} ({e})")
        return 1
    fresh = compute_freeze(tasks_root)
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


def tamper_test():
    """Prove the hasher detects a single flipped byte, on a /tmp copy."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "tasks"
        shutil.copytree(DEFAULT_TASKS, root)
        rc_clean = verify(root)
        victim = root / SNAPSHOTS[0] / "app" / "ingestor.py"
        blob = bytearray(victim.read_bytes())
        blob[0] = blob[0] ^ 0x01          # one flipped bit
        victim.write_bytes(bytes(blob))
        rc_flip = verify(root)
        print(f"tamper test: unflipped exit={rc_clean} (want 0), "
              f"one-bit-flip exit={rc_flip} (want 1)")
        return 0 if (rc_clean == 0 and rc_flip == 1) else 1


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        # Asking this instrument a question must never seal a tree (2026-09-12).
        print(__doc__)
        return 0
    if "--tamper-test" in args:
        return tamper_test()

    tasks_root = DEFAULT_TASKS
    if "--tasks-root" in args:
        tasks_root = Path(args[args.index("--tasks-root") + 1]).resolve()

    if "--verify" in args:
        # the real seal check also states where the copy came from
        if tasks_root == DEFAULT_TASKS:
            problems = source_problems()
            if problems:
                print("SOURCE CHECK: FAILED")
                for p in problems:
                    print(f"  ! {p}")
                return 1
            print(f"source check: EXP-011 seal INTACT, copy byte-identical "
                  f"({SRC_SNAPSHOT})")
        return verify(tasks_root)

    problems = source_problems()
    if problems:
        print("REFUSING TO FREEZE — the copy is not a byte copy of a sealed source:")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print(f"source check: EXP-011 seal INTACT, copy byte-identical ({SRC_SNAPSHOT})")
    freeze = compute_freeze(tasks_root)
    (tasks_root / "FREEZE.json").write_text(json.dumps(freeze, indent=2) + "\n")
    n = sum(len(v["files"]) for v in freeze["snapshots"].values())
    print(f"froze {n} files across {len(freeze['snapshots'])} snapshots -> tasks/FREEZE.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
