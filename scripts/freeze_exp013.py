"""EXP-013 freeze hasher. Keeper (no task answers inside).

Walks tasks/J-01/attempt-2, hashes every frozen file, writes tasks/FREEZE.json.

EXP-013 runs ONE snapshot family: `J-01/attempt-2`, a read-only byte copy of
experiments/EXP-011/tasks/J-01/attempt-2/ (the snapshot EXP-011's property-level lead
and EXP-012's replication were measured on -- brief.md section 2). It is the THIRD link
in a chain on one frozen artifact (EXP-011 -> EXP-012 -> EXP-013); no prior tree or seal
is ever written. Five independent statements are made, and each is verified rather than
asserted:

  1. EXP-011's own seal is INTACT  -> the source tree is still the frozen one
     (re-verified with scripts/freeze_exp011.py's own exclusion rules + digest_dir, its
     single source of truth for hashing, over BOTH of its snapshots).
  2. EXP-012's own seal is INTACT  -> the second link in the chain is still the frozen
     one (re-verified with scripts/freeze_exp012.py's own digest_dir).
  3. every EXP-013 file is byte-identical to its EXP-011 counterpart -> the copy is the
     frozen snapshot, not a re-edit of it.
  4. every EXP-013 file is byte-identical to its EXP-012 counterpart -> the control arm
     is a replication ON THE SAME BYTES, not merely a same-named tree (brief section 2).
  5. EXP-013's own seal covers the copy -> the gate can refuse a verdict if the copy is
     edited after freeze; and tasks/J-01/COPY-MANIFEST-013.json's recorded digests equal
     the copy's actual bytes (the provenance document is itself checked).

Worker-output paths (VERDICT.md, repro/, artifacts/, memory/) and bytecode/caches are
EXCLUDED so live runs don't invalidate the freeze (same rules as freeze_exp011.py,
imported rather than re-typed).

Usage:
  python3 scripts/freeze_exp013.py                      # write tasks/FREEZE.json
  python3 scripts/freeze_exp013.py --verify             # read-only: INTACT/TAMPERED
  python3 scripts/freeze_exp013.py --verify --tasks-root /tmp/x/tasks
  python3 scripts/freeze_exp013.py --tamper-test        # self-contained proof the
                                                        # hasher detects one flipped byte
  python3 scripts/freeze_exp013.py --copy-guard-test    # self-contained proof the
                                                        # copy comparisons FIRE (on /tmp)
  python3 scripts/freeze_exp013.py --help               # usage only; writes NOTHING

Like its two predecessors, a BARE invocation is the WRITE path (a fresh substrate must be
sealed before it can be used), so asking this instrument `--help` prints this docstring
and exits 0 without touching disk (the 2026-09-12 footgun, not repeated).

--verify is read-only: recompute every digest and compare against tasks/FREEZE.json
without writing. Exit 0 = INTACT, 1 = TAMPERED. --tamper-test needs a scratch dir only;
it never touches experiments/EXP-011, EXP-012 or EXP-013 on disk.
"""

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent

DEFAULT_TASKS = LAB / "experiments" / "EXP-013" / "tasks"
SRC_EXP = LAB / "experiments" / "EXP-011"
SRC_ROOT = SRC_EXP / "tasks"          # EXP-011's frozen tree (read-only source)
SRC_SNAPSHOT = "J-01/attempt-2"
SECOND_EXP = LAB / "experiments" / "EXP-012"
SECOND_ROOT = SECOND_EXP / "tasks"    # EXP-012's frozen copy (read-only second witness)
MANIFEST = DEFAULT_TASKS / "J-01" / "COPY-MANIFEST-013.json"

SNAPSHOTS = ("J-01/attempt-2",)

sys.path.insert(0, str(LAB / "scripts"))
import freeze_exp011  # noqa: E402  (keeper of the exclusion rules + digest_dir)
import freeze_exp012  # noqa: E402  (keeper of the second link's digest_dir + SNAPSHOTS)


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


def _seal_intact(exp_dir, module, label, problems):
    """Recompute a prior experiment's own seal with its own hasher. Read-only."""
    try:
        seal = json.loads((exp_dir / "tasks" / "FREEZE.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        problems.append(f"cannot read {label} FREEZE.json: {e}")
        return
    for snap in module.SNAPSHOTS:
        try:
            files, dh = module.digest_dir(exp_dir / "tasks" / snap)
        except FileNotFoundError:
            problems.append(f"{label} {snap}: directory missing")
            continue
        rec = seal["snapshots"].get(snap)
        if rec is None:
            problems.append(f"{label} {snap}: not in its FREEZE.json")
        elif dh != rec["hash"] or files != rec["files"]:
            problems.append(f"{label} {snap}: seal TAMPERED — the copy has no frozen "
                            "source to be a copy of")


def _copy_equals(other_root, label, problems):
    """Byte-for-byte comparison of EXP-013's copy against another tree."""
    for snap in SNAPSHOTS:
        dst, src = DEFAULT_TASKS / snap, other_root / snap
        if not dst.is_dir():
            problems.append(f"copy {snap}: directory missing")
            continue
        if not src.is_dir():
            problems.append(f"copy {snap}: {label} directory missing")
            continue
        dfiles, _ = digest_dir(dst)
        sfiles, _ = digest_dir(src)
        for rel in sorted(set(sfiles) | set(dfiles)):
            if rel not in dfiles:
                problems.append(f"copy {snap}/{rel}: missing from EXP-013")
            elif rel not in sfiles:
                problems.append(f"copy {snap}/{rel}: extra file, not in {label}")
            elif dfiles[rel] != sfiles[rel]:
                problems.append(f"copy {snap}/{rel}: bytes differ from {label}")


def _manifest_matches(problems):
    """The provenance document must describe the bytes it claims to describe."""
    try:
        man = json.loads(MANIFEST.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        problems.append(f"cannot read {MANIFEST.name}: {e}")
        return
    for snap in SNAPSHOTS:
        files, _ = digest_dir(DEFAULT_TASKS / snap)
        for rel, rec in man.get("files", {}).items():
            if rel not in files:
                problems.append(f"manifest {rel}: recorded but absent from the copy")
            elif files[rel] != rec.get("sha256"):
                problems.append(f"manifest {rel}: recorded digest != the copy's bytes")
        for rel in sorted(set(files) - set(man.get("files", {}))):
            problems.append(f"manifest {rel}: in the copy but not recorded")


def source_problems():
    """All five statements except the seal's own coverage. [] == the copy is provable."""
    problems = []
    _seal_intact(SRC_EXP, freeze_exp011, "EXP-011", problems)
    _seal_intact(SECOND_EXP, freeze_exp012, "EXP-012", problems)
    _copy_equals(SRC_ROOT, "the frozen EXP-011 source", problems)
    _copy_equals(SECOND_ROOT, "EXP-012's byte copy", problems)
    _manifest_matches(problems)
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


def copy_guard_test():
    """Prove statements 3/4 fire, on a /tmp copy: a substrate that is NOT a byte copy of
    the frozen sources must refuse to freeze.

    The live tree is never touched: this test re-points the module's DEFAULT_TASKS/MANIFEST
    at a scratch copy of EXP-013's substrate, perturbs ONE file there (a live-run-style
    artifact the copy must not carry), and asserts `source_problems()` reports it. A hasher
    whose comparison never fires is the `all([])` defect wearing a different coat.
    """
    with tempfile.TemporaryDirectory() as td:
        global DEFAULT_TASKS, MANIFEST
        scratch = Path(td) / "EXP-013"
        shutil.copytree(DEFAULT_TASKS, scratch / "tasks")
        live_tasks, live_manifest = DEFAULT_TASKS, MANIFEST
        DEFAULT_TASKS = scratch / "tasks"
        MANIFEST = DEFAULT_TASKS / "J-01" / "COPY-MANIFEST-013.json"
        try:
            clean = source_problems()
            (DEFAULT_TASKS / SNAPSHOTS[0] / "app" / "registry.py").write_text(
                "# a run wrote into the frozen tree\n")
            dirty = source_problems()
        finally:
            DEFAULT_TASKS, MANIFEST = live_tasks, live_manifest
        fired = [p for p in dirty if "bytes differ" in p and "registry.py" in p]
        ok = (not clean) and bool(fired)
        print(f"copy guard test: clean scratch copy problems={len(clean)} (want 0); "
              f"one perturbed file -> {len(dirty)} problems, comparison fired={bool(fired)}"
              f" (want True)")
        if not ok:
            for p in clean + dirty:
                print(f"  ! {p}")
        return 0 if ok else 1


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        # Asking this instrument a question must never seal a tree (2026-09-12).
        print(__doc__)
        return 0
    if "--tamper-test" in args:
        return tamper_test()
    if "--copy-guard-test" in args:
        return copy_guard_test()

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
            print(f"source check: EXP-011 seal INTACT + EXP-012 seal INTACT; copy "
                  f"byte-identical to BOTH ({SRC_SNAPSHOT}); manifest matches")
        return verify(tasks_root)

    problems = source_problems()
    if problems:
        print("REFUSING TO FREEZE — the copy is not a byte copy of a sealed source:")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print(f"source check: EXP-011 seal INTACT + EXP-012 seal INTACT; copy byte-identical "
          f"to BOTH ({SRC_SNAPSHOT}); manifest matches")
    freeze = compute_freeze(tasks_root)
    (tasks_root / "FREEZE.json").write_text(json.dumps(freeze, indent=2) + "\n")
    n = sum(len(v["files"]) for v in freeze["snapshots"].values())
    print(f"froze {n} files across {len(freeze['snapshots'])} snapshots -> tasks/FREEZE.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
