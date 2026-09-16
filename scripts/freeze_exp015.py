#!/usr/bin/env python3
"""Seal the EXP-015 family (F-01, 30 instances) under its own FREEZE.json. ZERO live calls.

Registered by `experiments/EXP-015/brief.md` section 10 step 2:

    then `scripts/freeze_exp015.py` (own seal + copy manifest + tamper test + copy-guard test)
    with the EXP-011, EXP-012, EXP-013 and EXP-014 seals re-verified INTACT before and after.

WHAT IT PROTECTS

    experiments/EXP-015/tasks/F-01/x-01 .. x-15   the COUPLED cell
    experiments/EXP-015/tasks/F-01/y-01 .. y-15   the DECOUPLED cell      (30 snapshots, 9 files each)
    experiments/EXP-015/tasks/FREEZE.json         this family's own seal (hashes, file for file)
    experiments/EXP-015/tasks/F-01/COPY-MANIFEST-015.json   the authoring record (provenance)

Seal path decision (the brief's own sketch in section 2 draws FREEZE.json inside the F-01 tree and
its section 10 names `tasks/FREEZE.json`; the sequencing section is the more specific, and it is
the convention EXP-011..014 all used).  This instrument follows section 10: the seal lives at
`tasks/FREEZE.json`, the authoring manifest at `tasks/F-01/COPY-MANIFEST-015.json`.

THE PRECONDITION THAT IS NOT A FORMALITY

A family is not sealable because it was generated; it is sealable because it was PROVEN.  Both the
write path and `--verify` refuse unless:

  1. `experiments/EXP-015/probes/family_generation_015.json` matches the bytes on disk, file for
     file (a generated family that has been edited since is a family with no provenance);
  2. `experiments/EXP-015/probes/family_necessity_015_<date>.json` exists and reads
     "ALL INSTANCES MATCH" -- i.e. `scripts/verify_exp015_family.py` proved, on every instance,
     frozen FAIL / correct PASS / the registered distinguishing state FAILing the MIRROR while
     passing the CORE (brief sections 2 and 4.4);
  3. the EXP-011, EXP-012, EXP-013 and EXP-014 seals are INTACT.

USAGE

  python3 scripts/freeze_exp015.py                      # verify the priors + WRITE the manifest, then seal
  python3 scripts/freeze_exp015.py --write-manifest     # manifest only (one-time authoring step)
  python3 scripts/freeze_exp015.py --verify             # read-only: recompute vs FREEZE.json (0 INTACT, 1 TAMPERED)
  python3 scripts/freeze_exp015.py --tamper-test        # /tmp only: a one-bit flip is caught
  python3 scripts/freeze_exp015.py --copy-guard-test    # /tmp only: every comparison is shown to FIRE
  python3 scripts/freeze_exp015.py --help               # usage only; writes NOTHING

A BARE invocation is the WRITE path (a fresh substrate must be sealed before it can be used), so
asking this instrument `--help` prints this docstring and exits 0 without touching disk (the
2026-09-12 footgun, not repeated).  --tamper-test and --copy-guard-test need a scratch dir only;
they never touch experiments/EXP-011..EXP-015 on disk.
"""

import datetime as _dt
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent

DEFAULT_TASKS = LAB / "experiments" / "EXP-015" / "tasks"
MANIFEST = DEFAULT_TASKS / "F-01" / "COPY-MANIFEST-015.json"
PROBES = LAB / "experiments" / "EXP-015" / "probes"
GENERATOR = LAB / "experiments" / "EXP-015" / "design" / "make_family_015.py"

CELLS = ("x", "y")
SNAPSHOTS = tuple(f"F-01/{c}-{n:02d}" for n in range(1, 16) for c in CELLS)

PRIOR = (
    ("EXP-011", LAB / "experiments" / "EXP-011", "freeze_exp011"),
    ("EXP-012", LAB / "experiments" / "EXP-012", "freeze_exp012"),
    ("EXP-013", LAB / "experiments" / "EXP-013", "freeze_exp013"),
    ("EXP-014", LAB / "experiments" / "EXP-014", "freeze_exp014"),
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
        if len(files) != 9:
            raise SystemExit(f"REFUSING TO FREEZE: tasks/{snap} has {len(files)} files, expected 9")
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


def prior_seal_problems():
    """Nothing frozen in EXP-011..EXP-014 may have moved. Read-only."""
    problems = []
    for label, exp_dir, mod_name in PRIOR:
        _seal_intact(exp_dir, _import_module(mod_name), label, problems)
    return problems


def generation_receipt_problems(problems, tasks_root=None):
    """The family on disk must be exactly what its generator wrote."""
    tasks_root = tasks_root or DEFAULT_TASKS
    rec_path = PROBES / "family_generation_015.json"
    try:
        rec = json.loads(rec_path.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        problems.append(f"cannot read {rec_path.name}: {e}")
        return
    if rec.get("generator_sha256") != digest_file(GENERATOR):
        problems.append("the generator changed after it wrote the family (provenance broken)")
    recorded = rec.get("file_digests", {})
    on_disk = {}
    for snap in SNAPSHOTS:
        for rel, sha in digest_dir(tasks_root / snap)[0].items():
            on_disk[f"{snap.split('/', 1)[1]}/{rel}"] = sha
    for rel, sha in recorded.items():
        if rel not in on_disk:
            problems.append(f"generation receipt records {rel}, absent from the family")
        elif on_disk[rel] != sha:
            problems.append(f"generation receipt {rel}: recorded digest != the family's bytes")
    for rel in sorted(set(on_disk) - set(recorded)):
        problems.append(f"generation receipt does not record {rel}")
    if len(recorded) != 270:
        problems.append(f"generation receipt records {len(recorded)} files, expected 270")


def necessity_problems(problems):
    """Sealing is only legal on a PROVEN family (brief sections 2 and 4.4)."""
    found = sorted(PROBES.glob("family_necessity_015_*.json"))
    if not found:
        problems.append("no family_necessity_015_*.json receipt: the family has not been proven "
                        "(run scripts/verify_exp015_family.py first)")
        return
    rec = json.loads(found[-1].read_text())
    if not str(rec.get("verdict", "")).startswith("ALL INSTANCES MATCH"):
        problems.append(f"{found[-1].name}: verdict is {rec.get('verdict')!r}, expected it to "
                        f"start with 'ALL INSTANCES MATCH'")
    if rec.get("instances") != len(SNAPSHOTS):
        problems.append(f"{found[-1].name}: covers {rec.get('instances')} instances, expected "
                        f"{len(SNAPSHOTS)}")
    if rec.get("cost_usd") != 0.0 or rec.get("live_calls") != 0:
        problems.append(f"{found[-1].name}: the necessity proof must be $0.00 / 0 live calls")


def _manifest_matches(problems, tasks_root=None, manifest_path=None):
    tasks_root = tasks_root or DEFAULT_TASKS
    manifest_path = manifest_path or MANIFEST
    try:
        man = json.loads(manifest_path.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        problems.append(f"cannot read {manifest_path.name}: {e}")
        return
    recorded = man.get("files", {})
    on_disk = {}
    for snap in SNAPSHOTS:
        for rel, sha in digest_dir(tasks_root / snap)[0].items():
            on_disk[f"{snap}/{rel}"] = sha
    for rel, rec in recorded.items():
        if rel not in on_disk:
            problems.append(f"manifest {rel}: recorded but absent from the family")
        elif on_disk[rel] != rec.get("sha256"):
            problems.append(f"manifest {rel}: recorded digest != the family's bytes")
    for rel in sorted(set(on_disk) - set(recorded)):
        problems.append(f"manifest {rel}: in the family but not recorded")


def source_problems(tasks_root=None, manifest_path=None):
    problems = prior_seal_problems()
    generation_receipt_problems(problems, tasks_root)
    necessity_problems(problems)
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
    extra = set(fresh["snapshots"]) - set(recorded["snapshots"])
    for snap in sorted(extra):
        mismatches += 1
        print(f"UNSEALED SNAPSHOT {snap}")
    print(f"seal check: {files} files, {mismatches} mismatches ->",
          "INTACT" if mismatches == 0 else "TAMPERED")
    return 0 if mismatches == 0 else 1


def write_manifest():
    """ONE-TIME authoring step: record what the lab generated, before anything may seal it."""
    if MANIFEST.exists():
        print(f"REFUSING: {MANIFEST.name} already exists — it is an authoring record, not a "
              f"scratch file. Edit it by hand (and say why) or delete it deliberately.")
        return 1
    problems = prior_seal_problems()
    if problems:
        print("REFUSING TO WRITE A MANIFEST — a prior frozen tree has moved:")
        for p in problems:
            print(f"  ! {p}")
        return 1
    gen_problems = []
    generation_receipt_problems(gen_problems)
    if gen_problems:
        print("REFUSING TO WRITE A MANIFEST — the family does not match its generation receipt:")
        for p in gen_problems:
            print(f"  ! {p}")
        return 1
    npr = []
    necessity_problems(npr)
    if npr:
        print("REFUSING TO WRITE A MANIFEST — the family is not proven:")
        for p in npr:
            print(f"  ! {p}")
        return 1
    gen = json.loads((PROBES / "family_generation_015.json").read_text())
    nec = sorted(PROBES.glob("family_necessity_015_*.json"))[-1]
    nec_verdict = json.loads(nec.read_text()).get("verdict", "")
    files = {}
    for snap in SNAPSHOTS:
        digests, _ = digest_dir(DEFAULT_TASKS / snap)
        for rel, sha in digests.items():
            files[f"{snap}/{rel}"] = {
                "sha256": sha, "bytes": (DEFAULT_TASKS / snap / rel).stat().st_size}
    man = {
        "source": "lab-generated (NOT a copy of any prior snapshot)",
        "family": "F-01",
        "dest": "experiments/EXP-015/tasks/F-01",
        "date": _dt.datetime.now().strftime("%Y-%m-%d"),
        "rule": ("generated by experiments/EXP-015/design/make_family_015.py from "
                 "experiments/EXP-015/brief.md section 2: 15 matched pairs on a third surface "
                 "(renamed objects, a new trigger payload, new receipt codes), each carrying the "
                 "five registered properties with the core `iii` at spec index 2 and its mirror "
                 "`iv` at index 3"),
        "cells": {
            "x": "coupled — the retry path and the surfacing path share one guard",
            "y": "decoupled — the surfacing guard is independent of the retry path",
        },
        "cell_diff_paths": gen.get("cell_diff_paths", {}),
        "generator": "experiments/EXP-015/design/make_family_015.py",
        "generator_sha256": gen.get("generator_sha256"),
        "necessity_verification": (f"scripts/verify_exp015_family.py — {nec.name}: "
                                   f"{nec_verdict}; frozen FAIL / "
                                   f"correct PASS / the registered distinguishing state FAILs the "
                                   f"mirror while passing the core, on all 30 instances"),
        "mirror_pair": {
            "core": "test_iii_transient_refusal_still_commits_once",
            "mirror": "test_iv_persistent_refusal_surfaced_and_bounded",
            "why": "the cell contrast IS the experiment: a mirror that cannot be broken would make "
                   "the refutation branch unreachable (HYP-020 section 4)",
        },
        "prior_seals_reverified_intact": [label for label, _, _ in PRIOR],
        "seal_note": ("the brief's own section 2 sketch draws FREEZE.json inside tasks/F-01; its "
                      "section 10 (sequencing) names tasks/FREEZE.json, matching EXP-011..014. "
                      "Section 10 is followed here."),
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
        (root / "FREEZE.json").write_text(json.dumps(compute_freeze(root), indent=2) + "\n")
        rc_clean = verify(root)
        victim = root / SNAPSHOTS[0] / "app" / "admit.py"
        blob = bytearray(victim.read_bytes())
        blob[0] = blob[0] ^ 0x01          # one flipped bit
        victim.write_bytes(bytes(blob))
        rc_flip = verify(root)
        print(f"tamper test: unflipped exit={rc_clean} (want 0), "
              f"one-bit-flip exit={rc_flip} (want 1)")
        return 0 if (rc_clean == 0 and rc_flip == 1) else 1


def copy_guard_test():
    """Prove every comparison this hasher adds actually FIRES — on /tmp only."""
    ok = True
    with tempfile.TemporaryDirectory() as td:
        scratch = Path(td) / "EXP-015" / "tasks"
        shutil.copytree(DEFAULT_TASKS, scratch)
        scratch_manifest = scratch / "F-01" / MANIFEST.name

        clean = _manifest_problems(scratch, scratch_manifest)
        (scratch / SNAPSHOTS[0] / "app" / "admit.py").write_text(
            "# a run wrote into the sealed tree\n")
        dirty = _manifest_problems(scratch, scratch_manifest)

        clean2 = _manifest_problems(DEFAULT_TASKS, MANIFEST)
        td2 = Path(tempfile.mkdtemp(prefix="exp015-guard-"))
        extra_tasks = td2 / "tasks"
        shutil.copytree(DEFAULT_TASKS, extra_tasks)
        # NOT under an excluded dir: an unrecorded file inside the graded surface is what the
        # coverage check must catch
        (extra_tasks / SNAPSHOTS[7] / "app" / "leftover.py").write_text("x = 1\n")
        dirty2 = _manifest_problems(extra_tasks, extra_tasks / "F-01" / MANIFEST.name)
        shutil.rmtree(td2, ignore_errors=True)

        def _report(label, first, second, marker):
            fired = [p for p in second if marker in p]
            good = (not first) and bool(fired)
            print(f"  {label}: clean problems={len(first)} (want 0); perturbed problems="
                  f"{len(second)} -> fired={bool(fired)} (want True)")
            if not good:
                for p in (first + second)[:6]:
                    print(f"    ! {p}")
            return good

        ok &= _report("manifest digest", clean, dirty, "recorded digest != the family's bytes")
        ok &= _report("manifest coverage", clean2, dirty2, "in the family but not recorded")

        # (c) the prior-seal comparison, driven against a scratch copy of EXP-014's frozen tree
        td3 = Path(tempfile.mkdtemp(prefix="exp015-guard-prior-"))
        fz14 = _import_module("freeze_exp014")
        prior_copy = td3 / "EXP-014"
        shutil.copytree(LAB / "experiments" / "EXP-014", prior_copy)
        clean3, problems3 = [], []
        _seal_intact(prior_copy, fz14, "EXP-014 (scratch)", clean3)
        (prior_copy / "tasks" / fz14.SNAPSHOTS[0] / "check" / "spec_j1a3.py").write_text(
            "# perturbed in scratch\n")
        _seal_intact(prior_copy, fz14, "EXP-014 (scratch)", problems3)
        shutil.rmtree(td3, ignore_errors=True)
        fired3 = [p for p in problems3 if "TAMPERED" in p]
        print(f"  prior-seal EXP-014: clean problems={len(clean3)} (want 0); perturbed "
              f"problems={len(problems3)} -> fired={bool(fired3)} (want True)")
        if not ((not clean3) and fired3):
            for p in clean3 + problems3:
                print(f"    ! {p}")
            ok = False

        # (d) the generation-receipt comparison
        td4 = Path(tempfile.mkdtemp(prefix="exp015-guard-gen-"))
        gen_copy = td4 / "tasks"
        shutil.copytree(DEFAULT_TASKS, gen_copy)
        (gen_copy / SNAPSHOTS[20] / "TASK.md").write_text("# edited after generation\n")
        gen_problems = []
        generation_receipt_problems(gen_problems, gen_copy)
        shutil.rmtree(td4, ignore_errors=True)
        fired4 = [p for p in gen_problems if "recorded digest != the family's bytes" in p]
        print(f"  generation receipt: perturbed problems={len(gen_problems)} "
              f"-> fired={bool(fired4)} (want True)")
        ok &= bool(fired4)

    print(f"copy guard test: {'ALL COMPARISONS FIRE' if ok else 'A COMPARISON NEVER FIRED'}")
    return 0 if ok else 1


def _manifest_problems(tasks_root, manifest_path):
    problems = []
    _manifest_matches(problems, tasks_root, manifest_path)
    return problems


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return 0
    if "--tamper-test" in args:
        return tamper_test()
    if "--copy-guard-test" in args:
        return copy_guard_test()
    if "--write-manifest" in args:
        return write_manifest()

    if "--verify" in args:
        problems = source_problems()
        if problems:
            print("SOURCE CHECK: FAILED")
            for p in problems:
                print(f"  ! {p}")
            return 1
        print("source check: EXP-011 seal INTACT + EXP-012 seal INTACT + EXP-013 seal INTACT + "
              "EXP-014 seal INTACT; generation receipt matches the family file for file; "
              "necessity proof ALL INSTANCES MATCH")
        return verify()

    problems = source_problems()
    if problems:
        print("REFUSING TO FREEZE — the family does not match its own record:")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("source check: EXP-011 seal INTACT + EXP-012 seal INTACT + EXP-013 seal INTACT + "
          "EXP-014 seal INTACT; generation receipt matches file for file; necessity proof "
          "ALL INSTANCES MATCH")
    freeze = compute_freeze(DEFAULT_TASKS)
    (DEFAULT_TASKS / "FREEZE.json").write_text(json.dumps(freeze, indent=2) + "\n")
    n = sum(len(v["files"]) for v in freeze["snapshots"].values())
    print(f"froze {n} files across {len(freeze['snapshots'])} snapshots -> tasks/FREEZE.json")

    after = prior_seal_problems()
    if after:
        print("POST-WRITE CHECK FAILED — a prior frozen tree moved during the seal:")
        for p in after:
            print(f"  ! {p}")
        return 1
    print("post-write check: EXP-011, EXP-012, EXP-013, EXP-014 seals still INTACT")
    return verify()


if __name__ == "__main__":
    raise SystemExit(main())
