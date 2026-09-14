"""EXP-014 freeze hasher. Keeper (no task answers inside).

Walks `tasks/J-01/attempt-3`, hashes every frozen file, writes `tasks/FREEZE.json`.

EXP-014 runs ONE snapshot family: `J-01/attempt-3` — a FRESH, LAB-AUTHORED attempt on the
same service family (brief.md section 2, option (i)), not a copy of a prior snapshot. That
makes this hasher's provenance chain different in kind from EXP-011/012/013's, and it says so
rather than pretending otherwise:

  1. EXP-011's own seal is INTACT   -> the first link of the old chain is still frozen
     (re-verified with `freeze_exp011.py`'s own exclusion rules + `digest_dir`, over both of
     its snapshots). EXP-014 does not read it as a substrate; it only proves it did not touch it.
  2. EXP-012's own seal is INTACT   -> the second link is untouched (its own `digest_dir`).
  3. EXP-013's own seal is INTACT   -> the third link is untouched (its own `digest_dir`).
     Statements 1-3 exist because the brief's `H-4c`/`H-4e` sign-off items and EXP-013's
     published readings live in those trees: an experiment that authors a fresh substrate must
     still prove it left the three frozen ones alone.
  4. the AUTHORING MANIFEST matches the snapshot's bytes, file for file and byte for byte
     (`tasks/J-01/COPY-MANIFEST-014.json`). This is a CONSISTENCY check, not a provenance
     claim — unlike EXP-013's copy comparisons, there is no independent frozen source to compare
     against, because the lab wrote this snapshot. What it catches is exactly what matters: a
     file edited, added or removed after the manifest was recorded.
  5. EXP-014's own seal covers the snapshot -> the gate can refuse a verdict if the substrate is
     edited after freeze (`--verify`).

Worker-output paths (VERDICT.md, repro/, artifacts/, memory/) and bytecode/caches are EXCLUDED so
live runs do not invalidate the freeze (same rules as freeze_exp011.py, imported rather than
re-typed).

Usage:
  python3 scripts/freeze_exp014.py                      # write tasks/FREEZE.json
  python3 scripts/freeze_exp014.py --write-manifest     # author COPY-MANIFEST-014.json from the
                                                        # current bytes (ONE-TIME authoring step,
                                                        # refuses to overwrite an existing one)
  python3 scripts/freeze_exp014.py --verify             # read-only: INTACT/TAMPERED
  python3 scripts/freeze_exp014.py --verify --tasks-root /tmp/x/tasks
  python3 scripts/freeze_exp014.py --tamper-test        # self-contained proof the hasher detects
                                                        # one flipped byte (on /tmp)
  python3 scripts/freeze_exp014.py --copy-guard-test    # self-contained proof the new comparisons
                                                        # FIRE (manifest mismatch, unrecorded extra
                                                        # file, and a perturbed prior-seal tree)
  python3 scripts/freeze_exp014.py --help               # usage only; writes NOTHING

Like its three predecessors, a BARE invocation is the WRITE path (a fresh substrate must be
sealed before it can be used), so asking this instrument `--help` prints this docstring and exits
0 without touching disk (the 2026-09-12 footgun, not repeated).

--verify is read-only: recompute every digest and compare against tasks/FREEZE.json without
writing. Exit 0 = INTACT, 1 = TAMPERED. --tamper-test and --copy-guard-test need a scratch dir
only; they never touch experiments/EXP-011, EXP-012, EXP-013 or EXP-014 on disk.
"""

import datetime as _dt
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent

DEFAULT_TASKS = LAB / "experiments" / "EXP-014" / "tasks"
MANIFEST = DEFAULT_TASKS / "J-01" / "COPY-MANIFEST-014.json"
SNAPSHOTS = ("J-01/attempt-3",)

PRIOR = (
    ("EXP-011", LAB / "experiments" / "EXP-011", "freeze_exp011"),
    ("EXP-012", LAB / "experiments" / "EXP-012", "freeze_exp012"),
    ("EXP-013", LAB / "experiments" / "EXP-013", "freeze_exp013"),
)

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


def _import_module(name):
    return __import__(name)


def _seal_intact(exp_dir, module, label, problems):
    """Recompute a prior experiment's own seal with its own hasher. Read-only."""
    try:
        seal = json.loads((exp_dir / "tasks" / "FREEZE.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        problems.append(f"cannot read {label} FREEZE.json: {e}")
        return 0
    checked = 0
    for snap in module.SNAPSHOTS:
        try:
            files, dh = module.digest_dir(exp_dir / "tasks" / snap)
        except FileNotFoundError:
            problems.append(f"{label} {snap}: directory missing")
            continue
        checked += len(files)
        rec = seal["snapshots"].get(snap)
        if rec is None:
            problems.append(f"{label} {snap}: not in its FREEZE.json")
        elif dh != rec["hash"] or files != rec["files"]:
            problems.append(f"{label} {snap}: seal TAMPERED — the prior frozen tree moved")
    return checked


def _manifest_matches(problems, tasks_root=None, manifest_path=None):
    """The authoring document must describe the bytes it claims to describe."""
    tasks_root = tasks_root or DEFAULT_TASKS
    manifest_path = manifest_path or MANIFEST
    try:
        man = json.loads(manifest_path.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        problems.append(f"cannot read {manifest_path.name}: {e}")
        return
    for snap in SNAPSHOTS:
        files, _ = digest_dir(tasks_root / snap)
        recorded = man.get("files", {})
        for rel, rec in recorded.items():
            if rel not in files:
                problems.append(f"manifest {rel}: recorded but absent from the snapshot")
            elif files[rel] != rec.get("sha256"):
                problems.append(f"manifest {rel}: recorded digest != the snapshot's bytes")
        for rel in sorted(set(files) - set(recorded)):
            problems.append(f"manifest {rel}: in the snapshot but not recorded")


def prior_seal_problems():
    """Statements 1-3, alone. [] == nothing frozen moved. Read-only."""
    problems = []
    for label, exp_dir, mod_name in PRIOR:
        _seal_intact(exp_dir, _import_module(mod_name), label, problems)
    return problems


def source_problems(tasks_root=None, manifest_path=None):
    """Statements 1-4. [] == the substrate is provable against its own record."""
    problems = prior_seal_problems()
    _manifest_matches(problems, tasks_root, manifest_path)
    return problems


def verify(tasks_root=None, seal_path=None):
    tasks_root = tasks_root or DEFAULT_TASKS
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


def write_manifest():
    """ONE-TIME authoring step: record what the lab wrote, before anything may seal it.

    Refuses to overwrite an existing manifest: a provenance document that can be silently
    regenerated after a substrate edit is a document that says nothing.
    """
    if MANIFEST.exists():
        print(f"REFUSING: {MANIFEST.name} already exists — it is an authoring record, not a "
              "scratch file. Edit it by hand (and say why) or delete it deliberately.")
        return 1
    problems = prior_seal_problems()
    if problems:
        print("REFUSING TO WRITE A MANIFEST — a prior frozen tree has moved:")
        for p in problems:
            print(f"  ! {p}")
        return 1
    files = {}
    for snap in SNAPSHOTS:
        digests, _ = digest_dir(DEFAULT_TASKS / snap)
        for rel, sha in digests.items():
            files[rel] = {"sha256": sha, "bytes": (DEFAULT_TASKS / snap / rel).stat().st_size}
    man = {
        "source": "lab-authored (NOT a copy of any prior snapshot)",
        "snapshot": SNAPSHOTS[0],
        "dest": "experiments/EXP-014/tasks/J-01/attempt-3",
        "date": _dt.datetime.now().strftime("%Y-%m-%d"),
        "rule": ("authored from experiments/EXP-014/brief.md section 2 (option (i), a fresh "
                 "attempt): same service family and the same three bug shapes, new surface "
                 "(renamed objects, new trigger payload, new witness codes) and a mirrored "
                 "property pair"),
        "mirror_pair": {
            "core": "test_iii_transient_refusal_still_spools_once",
            "mirror": "test_iv_persistent_refusal_surfaced_and_bounded",
            "why": "the rung-4 question is about a mirror; an attempt-3 without a mirrored pair "
                   "makes it unaskable (brief.md section 2)",
        },
        "checker_verification": ("scripts/verify_exp014_checker.py — frozen FAIL 5/5, correct "
                                "PASS 5/5, four tempting partial fixes FAIL, receipt in "
                                "experiments/EXP-014/probes/"),
        "prior_seals_reverified_intact": [label for label, _, _ in PRIOR],
        "files": files,
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(man, indent=2) + "\n")
    print(f"wrote {MANIFEST.relative_to(LAB)} ({len(files)} files recorded)")
    return 0


def tamper_test():
    """Prove the hasher detects a single flipped byte, on a /tmp copy."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "tasks"
        shutil.copytree(DEFAULT_TASKS, root)
        # self-contained: seal the scratch copy first, so this test does not depend on
        # whether the live tree has been sealed yet
        (root / "FREEZE.json").write_text(json.dumps(compute_freeze(root), indent=2) + "\n")
        rc_clean = verify(root)
        victim = root / SNAPSHOTS[0] / "app" / "spool.py"
        blob = bytearray(victim.read_bytes())
        blob[0] = blob[0] ^ 0x01          # one flipped bit
        victim.write_bytes(bytes(blob))
        rc_flip = verify(root)
        print(f"tamper test: unflipped exit={rc_clean} (want 0), "
              f"one-bit-flip exit={rc_flip} (want 1)")
        return 0 if (rc_clean == 0 and rc_flip == 1) else 1


def copy_guard_test():
    """Prove every comparison this hasher adds actually FIRES — on /tmp only.

    A comparison that never fires is the `all([])` defect wearing a different coat, so each one
    is driven to a positive result here:
      (a) a perturbed snapshot file  -> the manifest digest comparison fires
      (b) an unrecorded extra file   -> the manifest coverage comparison fires
      (c) a perturbed prior-seal tree -> the EXP-013 seal comparison fires
    """
    ok = True
    with tempfile.TemporaryDirectory() as td:
        scratch = Path(td) / "EXP-014" / "tasks"
        shutil.copytree(DEFAULT_TASKS, scratch)
        scratch_manifest = scratch / "J-01" / MANIFEST.name

        clean = source_problems(scratch, scratch_manifest)
        (scratch / SNAPSHOTS[0] / "app" / "spool.py").write_text(
            "# a run wrote into the sealed tree\n")
        dirty = source_problems(scratch, scratch_manifest)
        fired_digest = [p for p in dirty if "recorded digest != the snapshot's bytes" in p]

        clean2 = source_problems(DEFAULT_TASKS, MANIFEST)
        td2 = Path(tempfile.mkdtemp(prefix="exp014-guard-"))
        extra_tasks = td2 / "tasks"
        shutil.copytree(DEFAULT_TASKS, extra_tasks)
        # NOT under an excluded dir (`repro/` would be filtered out by the exclusion rules):
        # an unrecorded file inside the graded surface is what the coverage check must catch
        (extra_tasks / SNAPSHOTS[0] / "app" / "leftover.py").write_text("x = 1\n")
        dirty2 = source_problems(extra_tasks, extra_tasks / "J-01" / MANIFEST.name)

        shutil.rmtree(td2, ignore_errors=True)

        def _report(label, first, second, marker):
            fired = [p for p in second if marker in p]
            good = (not first) and bool(fired)
            print(f"  {label}: clean problems={len(first)} (want 0); perturbed problems="
                  f"{len(second)} -> fired={bool(fired)} (want True)")
            if not good:
                for p in first + second:
                    print(f"    ! {p}")
            return good

        ok &= _report("manifest digest", clean, dirty, "recorded digest != the snapshot's bytes")
        ok &= _report("manifest coverage", clean2, dirty2, "in the snapshot but not recorded")

        # (c) the prior-seal comparison, driven against a scratch copy of EXP-013's frozen tree
        td3 = Path(tempfile.mkdtemp(prefix="exp014-guard-prior-"))
        fz13 = _import_module("freeze_exp013")
        prior_copy = td3 / "EXP-013"
        shutil.copytree(LAB / "experiments" / "EXP-013", prior_copy)
        clean3, problems3 = [], []
        _seal_intact(prior_copy, fz13, "EXP-013 (scratch)", clean3)
        (prior_copy / "tasks" / fz13.SNAPSHOTS[0] / "check" / "spec_j1a2.py").write_text(
            "# perturbed in scratch\n")
        _seal_intact(prior_copy, fz13, "EXP-013 (scratch)", problems3)
        shutil.rmtree(td3, ignore_errors=True)
        fired3 = [p for p in problems3 if "TAMPERED" in p]
        print(f"  prior-seal EXP-013: clean problems={len(clean3)} (want 0); perturbed problems="
              f"{len(problems3)} -> fired={bool(fired3)} (want True)")
        if not ((not clean3) and fired3):
            for p in clean3 + problems3:
                print(f"    ! {p}")
            ok = False

    print(f"copy guard test: {'ALL COMPARISONS FIRE' if ok else 'A COMPARISON NEVER FIRED'}")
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
    if "--write-manifest" in args:
        return write_manifest()

    tasks_root = DEFAULT_TASKS
    manifest_path = MANIFEST
    if "--tasks-root" in args:
        tasks_root = Path(args[args.index("--tasks-root") + 1]).resolve()
        manifest_path = tasks_root / "J-01" / MANIFEST.name

    if "--verify" in args:
        problems = source_problems(tasks_root, manifest_path)
        if problems:
            print("SOURCE CHECK: FAILED")
            for p in problems:
                print(f"  ! {p}")
            return 1
        if tasks_root == DEFAULT_TASKS:
            print("source check: EXP-011 seal INTACT + EXP-012 seal INTACT + EXP-013 seal "
                  "INTACT; authoring manifest matches the snapshot file for file")
        return verify(tasks_root)

    problems = source_problems(tasks_root, manifest_path)
    if problems:
        print("REFUSING TO FREEZE — the substrate does not match its own record:")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("source check: EXP-011 seal INTACT + EXP-012 seal INTACT + EXP-013 seal INTACT; "
          "authoring manifest matches the snapshot file for file")
    freeze = compute_freeze(tasks_root)
    (tasks_root / "FREEZE.json").write_text(json.dumps(freeze, indent=2) + "\n")
    n = sum(len(v["files"]) for v in freeze["snapshots"].values())
    print(f"froze {n} files across {len(freeze['snapshots'])} snapshots -> tasks/FREEZE.json")

    # "before and after": the prior frozen trees must be untouched by this write too.
    after = prior_seal_problems()
    if after:
        print("POST-WRITE CHECK FAILED — a prior frozen tree moved during this freeze:")
        for p in after:
            print(f"  ! {p}")
        return 1
    print("post-write check: EXP-011 / EXP-012 / EXP-013 seals still INTACT")
    return verify(tasks_root)


if __name__ == "__main__":
    raise SystemExit(main())
