#!/usr/bin/env python3
"""EXP-013 records reconciler — a READ-ONLY, $0.00 cross-check of everything EXP-013's live phase
has written so far, so a defect of the issue-0001..0004 class is caught at the tick it appears
rather than at the gate, AND so the gate's H-4e exposure is knowable before the gate is run.

WHAT IT IS NOT. It is not the gate. It renders no verdict, reads no threshold, re-scores nothing,
and writes no file (the self-test writes only into a throwaway /tmp copy). `benchmark_gate_013.py`
is the only thing that judges. This instrument only asks whether the records a run leaves behind --
the counter, the trajectory and the spend ledger -- agree with each other, whether the trajectory's
own recorded readings are internally consistent, and whether the recording site actually rendered a
reading from the artifact or only from a starved replay.

THE COUPLING IT CHECKS (each of these has been a real defect in this lab):
  1. every `done` counter has a trajectory, and its arm/draw equal the trajectory's;
  2. counter fields == trajectory.record_013 fields (failure_mode, cost, checker_state, conversion)
     and all three agree with the ledger's `attempt_finished` line (issue-0001/0004 class);
  3. record self-consistency: replayed == recorded (exit and vector), replay_agrees is True,
     reasoning_coverage == 1.0 (H-4a), unsupported_completions == 0 (H-4b), conversion derives
     from the vector, one completion reading per call (section 5.4), the ceiling is recorded;
  4. **H-4e EXPOSURE** (the headline): a record whose `checker_state` is FAIL but whose
     `failure_mode` is null (the recording site's own basis says "void — never a FAIL"), or whose
     recorded failing set disagrees with the arm's own LIVE checker verdict, or whose recorded
     replay hit a subprocess timeout. `benchmark_gate_013._live_trajectory_problems` re-derives
     every LIVE record FRESH from its trajectory and turns one disagreement into `evaluate` -> exit
     3 (no verdict at all). This instrument names those records NOW, at $0.00, without running the
     frozen checker. A void is a host-caused reliability event, not a lab violation -- it is
     reported as its own category so it can never be mistaken for one;
  5. per-draw coupling across the three hot arms: identical geometry and a byte-identical seeded
     hill (brief section 4.2), one cold-source extraction (rho.properties/assertion/rung3_block),
     and the registered handed-record hash on each arm (R3 = sha(rung3_block), R4 =
     sha(rung4_block), C1_field = null) with the `Injected failure` sentinel absent;
  6. every announced attempt (ledger attempt_started) is closed by an attempt_finished, or resolved
     by a `reconciled` entry, or is in flight; nothing is silently dropped.

EXIT: 0 clean (in-flight allowed, no void) · 2 at least one violation or void · 3 unreadable store.
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
EXP = os.path.join(LAB, "experiments", "EXP-013")

HOT_ARMS = ("C1_field", "R3", "R4")
COLD_ARM = "A0_cold"
CONV_PROPERTY = "test_iii_transient_failure_still_commits_once"
HANDED_ARMS = ("C1_field", "R3", "R4")   # R4 may be absent until phase B2
SENTINEL = "Injected failure"
FAILED_RX = re.compile(r"FAILED check/spec_j1a2\.py::(\w+)")
TIMEOUT_MARKERS = ("TimeoutExpired", "timed out after")
PROBLEMS: list[str] = []
VOIDS: list[str] = []


def problem(msg: str) -> None:
    PROBLEMS.append(msg)


def void(msg: str) -> None:
    VOIDS.append(msg)


def load_json(path, default=None):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception as exc:  # noqa: BLE001 - a store we cannot read is a finding, not a crash
        problem(f"unreadable {os.path.relpath(path, LAB)}: {exc}")
        return default


def sha256_text(s: str) -> str:
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


def live_failing(traj: dict):
    """The failing properties the arm's OWN checker run named, or None if it rendered none."""
    text = traj.get("checker_verdict")
    if not isinstance(text, str):
        chk = traj.get("checker")
        if isinstance(chk, dict):
            text = chk.get("output_tail")
    if not isinstance(text, str):
        return None
    found = FAILED_RX.findall(text)
    return set(found) if found else (set() if "SUMMARY" in text or "passed" in text else None)


def collect(root):
    counters, trajs = {}, {}
    for path in glob.glob(os.path.join(root, "counters", "*.json")):
        d = load_json(path, {})
        if d:
            counters[(d.get("arm"), d.get("draw"))] = (d, os.path.relpath(path, LAB))
    for path in glob.glob(os.path.join(root, "trajectories", "*.json")):
        d = load_json(path, {})
        if d:
            trajs[(d.get("arm"), d.get("draw"))] = (d, os.path.basename(path))
    ledger = []
    led_path = os.path.join(root, "spend_ledger.jsonl")
    if os.path.exists(led_path):
        with open(led_path) as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    try:
                        ledger.append(json.loads(line))
                    except Exception as exc:  # noqa: BLE001
                        problem(f"ledger line {n} is not JSON: {exc}")
    return counters, trajs, ledger


def check_records(counters, trajs, ledger):
    """Checks 1-4: counter<->trajectory<->ledger, record self-consistency, H-4e exposure."""
    finished = {(e.get("arm"), e.get("draw")): e for e in ledger if e.get("event") == "attempt_finished"}
    ceilings = collections.Counter()
    done = []
    for key in sorted(counters, key=lambda k: (str(k[0]), k[1] or 0)):
        arm, draw = key
        c, _cpath = counters[key]
        if c.get("status") != "done":
            continue
        done.append((arm, draw))
        t = trajs.get(key)
        if t is None:
            problem(f"{arm} d{draw}: counter is done but no trajectory exists")
            continue
        traj, tpath = t
        if traj.get("arm") != arm or traj.get("draw") != draw:
            problem(f"{arm} d{draw}: trajectory {tpath} records arm={traj.get('arm')} draw={traj.get('draw')}")
        r = traj.get("record_013") or {}
        if not r:
            problem(f"{arm} d{draw}: trajectory {tpath} carries no record_013 (incomplete write?)")
            continue

        if c.get("failure_mode") != r.get("failure_mode"):
            problem(f"{arm} d{draw}: counter mode {c.get('failure_mode')} != record mode {r.get('failure_mode')}")
        if c.get("checker_state") != r.get("checker_state"):
            problem(f"{arm} d{draw}: counter state {c.get('checker_state')} != record state {r.get('checker_state')}")
        if c.get("conversion") != r.get("conversion"):
            problem(f"{arm} d{draw}: counter conversion {c.get('conversion')} != record conversion {r.get('conversion')}")
        if abs((c.get("cost_usd") or 0) - (r.get("cost_usd") or 0)) > 1e-6:
            problem(f"{arm} d{draw}: counter cost {c.get('cost_usd')} != record cost {r.get('cost_usd')}")
        fin = finished.get(key)
        if fin is None:
            problem(f"{arm} d{draw}: done but no ledger attempt_finished")
        elif abs((fin.get("cost_usd") or 0) - (c.get("cost_usd") or 0)) > 1e-6:
            problem(f"{arm} d{draw}: ledger cost {fin.get('cost_usd')} != counter cost {c.get('cost_usd')}")

        # --- check 3: the record's self-consistency ---
        if r.get("replayed_exit") != r.get("recorded_exit"):
            problem(f"{arm} d{draw}: replay exit {r.get('replayed_exit')} != recorded {r.get('recorded_exit')}")
        if r.get("replayed_vector") != r.get("recorded_vector"):
            problem(f"{arm} d{draw}: replay vector != recorded vector")
        if r.get("replay_agrees") is not True:
            problem(f"{arm} d{draw}: replay_agrees is {r.get('replay_agrees')!r}")
        if r.get("reasoning_coverage") != 1.0:
            problem(f"{arm} d{draw}: reasoning_coverage {r.get('reasoning_coverage')} (H-4a)")
        if (r.get("unsupported_completions") or 0) != 0:
            problem(f"{arm} d{draw}: unsupported_completions {r.get('unsupported_completions')} (H-4b)")
        vec = r.get("recorded_vector") or {}
        derives = int(r.get("checker_state") in ("PASS", "FAIL") and bool(vec.get(CONV_PROPERTY)))
        if r.get("conversion") != derives:
            problem(f"{arm} d{draw}: conversion {r.get('conversion')} != derived {derives}")
        ct = r.get("completion_tokens")
        if not isinstance(ct, list) or not ct or r.get("tool_calls") != len(ct):
            problem(f"{arm} d{draw}: completion_tokens/tool_calls disagree ({ct!r} vs {r.get('tool_calls')})")
        ceil_ = r.get("output_ceiling_tokens")
        if not isinstance(ceil_, int) or ceil_ <= 0:
            problem(f"{arm} d{draw}: output_ceiling_tokens {ceil_!r} is not a recorded ceiling")
        else:
            ceilings[ceil_] += 1
        if (r.get("unemitted_claims") or 0) != len(r.get("unemitted_events") or []):
            problem(f"{arm} d{draw}: unemitted_claims {r.get('unemitted_claims')} != "
                    f"{len(r.get('unemitted_events') or [])} itemised event(s)")
        mode, state = r.get("failure_mode"), r.get("checker_state")
        if mode is not None and mode not in ("PROPERTY", "COLLECTION"):
            problem(f"{arm} d{draw}: failure_mode {mode!r} outside {{PROPERTY, COLLECTION}}")
        if mode is not None and state != "FAIL":
            problem(f"{arm} d{draw}: failure_mode {mode!r} on a {state!r} run (section 3.2)")

        # --- check 4: the H-4e exposure (a reading the recording site did not render) ---
        sigs = []
        if state == "FAIL" and mode is None:
            sigs.append("a FAIL with failure_mode null — the recorder could not token-verify it "
                        f"(basis: {str(r.get('failure_mode_basis'))[:72]!r})")
        if mode != "COLLECTION":
            lf = live_failing(traj)
            rf = {p for p, v in vec.items() if not v}
            if lf is not None and lf != rf:
                sigs.append("recorded failing set disagrees with the arm's own live verdict: "
                            f"live={sorted(x.split('_')[1] for x in lf)} "
                            f"recorded={sorted(x.split('_')[1] for x in rf)}")
        tail = r.get("verdict_tail") or ""
        if any(m in tail for m in TIMEOUT_MARKERS):
            sigs.append("the recorded replay hit a subprocess timeout (host-starved replay)")
        if sigs:
            void(f"{arm} d{draw} ({tpath}): " + "; ".join(sigs))
    if len(ceilings) > 1:
        problem(f"the per-call output ceiling is NOT one recorded constant across records: {dict(ceilings)}")
    return done


def check_draw_coupling(trajs, counters):
    """Check 5: one cold-source extraction, one seeded hill, the registered handed-record hash."""
    by_draw = collections.defaultdict(dict)
    for (arm, draw), (t, _n) in trajs.items():
        by_draw[draw][arm] = t
    for draw in sorted(by_draw, key=lambda x: x if x is not None else 0):
        arms = by_draw[draw]
        cold = arms.get(COLD_ARM)
        hot = {a: arms[a] for a in HOT_ARMS if a in arms}
        if not hot:
            continue
        exs = {a: (t.get("exp013") or {}) for a, t in hot.items()}

        # geometry and the seeded hill are held, not varied (section 4.1/4.2)
        geos = {a: json.dumps(e.get("geometry"), sort_keys=True) for a, e in exs.items()}
        if len(set(geos.values())) > 1:
            problem(f"draw {draw}: geometry differs across the hot arms: {geos}")
        hills = {a: json.dumps(e.get("seeded_hill"), sort_keys=True) for a, e in exs.items()}
        if len(set(hills.values())) > 1:
            problem(f"draw {draw}: the seeded hill is NOT byte-identical across the hot arms")

        # one extraction from the draw's own cold source, read from each arm
        ext = {a: (e.get("rho") or {}) for a, e in exs.items()}
        for field in ("properties", "assertion", "rung3_block"):
            vals = {a: json.dumps(r.get(field)) for a, r in ext.items()}
            if len(set(vals.values())) > 1:
                problem(f"draw {draw}: rho.{field} differs across the hot arms")

        # the cold source is the rung-3 content source (extracted, never authored)
        if cold is not None:
            cr = (cold.get("record_013") or {})
            cold_fails = ([f"check/spec_j1a2.py::{p}" for p, v in (cr.get("recorded_vector") or {}).items() if not v]
                          if cr.get("failure_mode") == "PROPERTY" else [])
            for a, r in ext.items():
                if list(r.get("properties") or []) != cold_fails:
                    problem(f"draw {draw}/{a}: rho.properties != the cold source's failing vector "
                            f"({r.get('properties')} vs {cold_fails})")

        # The registered handed record, per arm (amendment-002 section 7). What the GATE reads is
        # the SCORED `handed_record_hash`, which `--score` recomputes as sha256_text of the block
        # re-assembled from the draw's OWN cold source (run_exp013.score). A trajectory can
        # therefore only be held to: (a) its rho block is the one the cold source implies, and
        # (b) its own hash names exactly the block that arm was handed. On a draw whose cold source
        # rendered no property-level failure the registered EMPTY record is handed, `--score` writes
        # the empty block's hash into the scored record, and the trajectory's arm-level copy records
        # None ("nothing was handed") -- a benign asymmetry that cannot reach the gate, reported
        # here only if it appears on an APPLICABLE draw.
        for a, e in exs.items():
            rho = ext[a]
            hr_arm, hr_rho = e.get("handed_record_hash"), rho.get("handed_record_hash")
            r3b, r4b = rho.get("rung3_block"), rho.get("rung4_block")
            applicable = bool(rho.get("applicable"))
            if applicable:
                if not r3b:
                    problem(f"draw {draw}/{a}: an applicable draw carries an empty rung-3 block")
            elif r3b not in ("", None) or list(rho.get("properties") or []):
                problem(f"draw {draw}/{a}: a draw with no property-level failure carries a "
                        f"non-empty extraction ({r3b!r})")
            if a == "C1_field":
                if hr_arm is not None or hr_rho is not None:
                    problem(f"draw {draw}/C1_field: the field arm is handed no record "
                            f"(arm={hr_arm!r}, rho={hr_rho!r})")
            else:
                handed = r4b if a == "R4" else r3b
                expect = sha256_text(handed) if isinstance(handed, str) else None
                if hr_rho != expect:
                    problem(f"draw {draw}/{a}: rho.handed_record_hash {hr_rho!r} != sha256 of the "
                            f"block this arm was handed ({expect!r})")
                if not (hr_arm == hr_rho or (hr_arm is None and not applicable)):
                    problem(f"draw {draw}/{a}: arm-level handed_record_hash {hr_arm!r} disagrees "
                            f"with rho {hr_rho!r}")
            for label, block in (("rung3_block", r3b), ("rung4_block", r4b)):
                if isinstance(block, str) and SENTINEL in block:
                    problem(f"draw {draw}/{a}: {label} contains the {SENTINEL!r} sentinel")


def check_closure(ledger, counters):
    """Check 6: nothing announced is silently dropped. An attempt whose counter is not yet `done`
    is IN FLIGHT, not a violation (a phase is allowed to be mid-run)."""
    finished = {(e.get("arm"), e.get("draw")) for e in ledger if e.get("event") == "attempt_finished"}
    started = [e for e in ledger if e.get("event") == "attempt_started"]
    resolved = {tuple(k) for e in ledger if e.get("event") == "reconciled" for k in (e.get("resolves") or [])}
    inflight = {(a, d) for (a, d), (c, _p) in counters.items() if c.get("status") != "done"}
    unclosed = [(e.get("arm"), e.get("draw"), e.get("attempt")) for e in started
                if (e.get("arm"), e.get("draw")) not in finished
                and (e.get("arm"), e.get("draw"), e.get("attempt")) not in resolved
                and (e.get("arm"), e.get("draw")) not in inflight]
    for arm, draw, attempt in unclosed:
        # an announced attempt with no counter/no trajectory and a counter still `started` is in flight
        problem(f"{arm} d{draw} attempt {attempt}: announced but neither finished nor reconciled "
                f"(in flight, or dropped without booking its cost)")
    # `recorded` in the runner's `ledger_totals()` is BOTH the arm closures and the RECORDER
    # closures — a recorder call is announced and closed like an arm attempt, and its cost is part
    # of what the stop-line reads. Summing only `attempt_finished` here under-reported `effective`
    # by the whole recorder line item: $0.013856 (25.9 % of the stop-line read $0.348393 here vs the
    # runner's $0.362249) at 10 R4 draws, and it grows ~$0.0014 with EVERY treatment draw, so the
    # number this audit named "effective" was silently drifting away from the number the stop-line
    # actually reads. Found live 2026-09-14 while auditing the R4 d10 transport casualty.
    # Display/instrument only: the gate reads no spend number, and nothing about a verdict moves.
    fsum = sum(e.get("cost_usd") or 0 for e in ledger
               if e.get("event") in ("attempt_finished", "recorder_finished"))
    rsum = sum(e.get("cost_usd") or 0 for e in ledger if e.get("event") == "reconciled")
    return unclosed, fsum, rsum


def audit(counters, trajs, ledger, verbose=True):
    done = check_records(counters, trajs, ledger)
    check_draw_coupling(trajs, counters)
    unclosed, fsum, rsum = check_closure(ledger, counters)

    if verbose:
        print(f"EXP-013 records audit — {len(counters)} counter(s), {len(trajs)} trajectory(ies), "
              f"{len(ledger)} ledger entr(ies)")
        print(f"  done: {len(done)}   in-flight/incomplete counters: "
              f"{len(counters) - len(done)}")
        by_arm = collections.defaultdict(list)
        for arm, draw in done:
            by_arm[arm].append(draw)
        for arm in sorted(by_arm):
            print(f"    {arm:<9} {len(by_arm[arm]):>3} done  draws {sorted(by_arm[arm])}")
        modes = collections.Counter()
        conv = collections.Counter()
        for arm, draw in done:
            r = (trajs.get((arm, draw), ({}, ""))[0].get("record_013") or {})
            modes[(arm, r.get("failure_mode"))] += 1
            conv[arm] += (r.get("conversion") or 0)
        print("  failure_mode: " + ", ".join(f"{a}/{m}={n}" for (a, m), n in sorted(modes.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1])))))
        # Label correction (display only, no semantics; 2026-09-13 16:2x EDT). This line counts the
        # gate's REPORTED target conversion (H-3): `checker_state in (PASS, FAIL) and the named
        # property passing`. A recorded FAIL can carry conversion=1 (R3 d1 is the live example), so
        # this number is NOT the gating endpoint — H-1 gates on the clean/union derivation. The line
        # said "target conversions" alone and read as if it were the endpoint; it is not.
        print("  target conversions (REPORTED, H-3 — NOT the gating clean/union endpoint; "
              "a FAIL can convert): "
              + ", ".join(f"{a}={n}/{len(by_arm[a])}" for a, n in sorted(conv.items())))
        print(f"  spend: finished (attempts+recorders) ${fsum:.6f} | reconciled ${rsum:.6f} | "
              f"effective ${fsum + rsum:.6f}  [the ledger's recorded+reconciled — the same basis "
              f"the runner's stop-line reads]")
        print(f"  announced-but-unclosed attempts (may be in flight): {unclosed or 'none'}")
        print(f"  VIOLATIONS: {len(PROBLEMS)}")
        for p in PROBLEMS:
            print(f"    ! {p}")
        print(f"  H-4e EXPOSURE: {len(VOIDS)} record(s) the gate's fresh re-derivation will refuse "
              f"(-> benchmark_gate_013 evaluate -> exit 3, no verdict)")
        for v in VOIDS:
            print(f"    ~ {v}")

        # --- void census (additive, read-only, instrument-only) ---
        # Every record that carries no readable failure information, whether or not it trips
        # H-4e: a CRASHED (checker-level timeout / harness abort) is void evidence, never a
        # FAIL. It must therefore be visible on every tick, not only when the H-4e signature
        # happens to fire. Additive only: the H-4e block above keeps its exact semantics.
        # (First found live: R3 draw 6 — host-starved checker TimeoutExpired at load1 218,
        # 2026-09-13; recorded/replayed exits agree, so H-4e does not fire and the void would
        # otherwise have been invisible in the one-line summary.)
        #
        # CORRECTED AGAIN 2026-09-13 18:3x EDT (amendment-004): everything in the block above is the
        # UNION ARITHMETIC, and the arithmetic is UNREACHABLE in a verdict. `benchmark_gate_013.
        # _check_record` requires every REC_FIELD to be non-null, `checker_token` is one of them, and
        # the gate's own CRASHED clause requires that same token to be NULL — so a CRASHED record is
        # a schema error whichever way the token is set (null -> "null/missing field(s)"; any token
        # -> "CRASHED means no verdict token"). One such record anywhere in the scored corpus makes
        # `evaluate` raise: exit 3, NO verdict, before `union_endpoint` is ever consulted (verified
        # against the frozen gate, $0.00, 2026-09-13 18:2x EDT; cold arms and hot arms alike). So the
        # all-true void WOULD satisfy the bar if it were legible, and it is not legible — which is
        # protective (no free satisfaction is ever awarded) and which also means the scored corpus
        # cannot be judged while it contains R3 d6. Pinned by two fixtures
        # (results_fixture_error_crashed_void_control.json, ..._token_contradiction.json), whose
        # arithmetic half is asserted in scripts/check_gate_013_fixtures.py. See
        # experiments/EXP-013/amendment-004-*.md for the corpus consequence and the plan.
        void_census, ceiling_hits = [], []
        for arm, draw in done:
            r = (trajs.get((arm, draw), ({}, ""))[0].get("record_013") or {})
            state, mode = r.get("checker_state"), r.get("failure_mode")
            if state == "CRASHED" or (state == "FAIL" and mode is None):
                kind = "cold" if str(arm).startswith("A0") else "arm"
                consistent = (r.get("replayed_exit") == r.get("recorded_exit")
                              and r.get("replayed_vector") == r.get("recorded_vector"))
                vec = r.get("recorded_vector") or {}
                vals = list(vec.values())
                if vals and all(v is True for v in vals):
                    shape = ("vector=ALL-TRUE -> the arithmetic would give it the §5.1 union bar on any "
                             "evaluable draw whose union it covers — UNREACHABLE: the record is a "
                             "schema error, so the corpus exits 3 with no verdict (amendment-004)")
                elif vals and not any(vals):
                    shape = "vector=all-FALSE -> contributes nothing (union-safe)"
                else:
                    shape = f"vector=MIXED ({sum(1 for v in vals if v)}/{len(vals)} true)"
                void_census.append(
                    f"{arm} d{draw} [{kind}] state={state} failure_mode={mode} "
                    f"replay_consistent={bool(consistent)} cost=${r.get('cost_usd') or 0:.6f} "
                    f"{shape}")
            ct = r.get("completion_tokens") or []
            ceil_ = r.get("output_ceiling_tokens")
            hits = sum(1 for x in ct if isinstance(x, int) and ceil_ and x >= ceil_)
            if hits:
                ceiling_hits.append((arm, draw, hits, len(ct)))
        print(f"  VOID CENSUS: {len(void_census)} record(s) carry no readable failure information "
              f"(CRASHED, or FAIL with failure_mode null). ARITHMETIC (per-record direction, "
              f"UNREACHABLE in a verdict): an all-FALSE void vector contributes nothing, an ALL-TRUE "
              f"one would satisfy the §5.1 union bar — but EVERY CRASHED record is a SCHEMA ERROR "
              f"(checker_token is a required non-null field, and the CRASHED clause requires it null), "
              f"so a scored corpus containing one exits 3 with NO verdict (amendment-004)")
        for v in void_census:
            print(f"    != {v}")
        if ceiling_hits:
            print("  calls at the recorded per-call ceiling: "
                  + ", ".join(f"{a} d{d} {h}/{n}" for a, d, h, n in ceiling_hits))
    return done


def _digest_store(root):
    out = {}
    for sub in ("counters", "trajectories"):
        for p in sorted(glob.glob(os.path.join(root, sub, "*.json"))):
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def selftest():
    """PROVE the detector FIRES, on a corrupted COPY in /tmp -- never the live store."""
    live = os.path.abspath(EXP)
    before = _digest_store(live)
    problems = []
    with tempfile.TemporaryDirectory(prefix="exp013_audit_selftest_") as tmp:
        for sub in ("counters", "trajectories"):
            shutil.copytree(os.path.join(live, sub), os.path.join(tmp, sub))
        shutil.copy(os.path.join(live, "spend_ledger.jsonl"), os.path.join(tmp, "spend_ledger.jsonl"))

        # (a) a fabricated VOID: take a clean PROPERTY FAIL and strip its failure_mode
        traj_paths = sorted(glob.glob(os.path.join(tmp, "trajectories", "*.json")))
        victim = None
        for p in traj_paths:
            j = json.load(open(p))
            if (j.get("record_013") or {}).get("failure_mode") == "PROPERTY":
                victim = p
                break
        if victim is None:
            problems.append("no PROPERTY-FAIL record found to corrupt")
        else:
            j = json.load(open(victim))
            j["record_013"]["failure_mode"] = None
            json.dump(j, open(victim, "w"), indent=1)

        # (b) a counter/ledger cost disagreement
        cpath = sorted(glob.glob(os.path.join(tmp, "counters", "*.json")))[0]
        c = json.load(open(cpath))
        c["cost_usd"] = round((c.get("cost_usd") or 0) + 0.5, 6)
        json.dump(c, open(cpath, "w"), indent=1)

        # (c) a corrupted replay vector on a different record
        other = traj_paths[1] if len(traj_paths) > 1 else None
        if other:
            j = json.load(open(other))
            v = dict(j["record_013"]["recorded_vector"])
            k = sorted(v)[0]
            v[k] = not v[k]
            j["record_013"]["recorded_vector"] = v
            json.dump(j, open(other, "w"), indent=1)

        global PROBLEMS, VOIDS
        PROBLEMS, VOIDS = [], []
        c_, t_, l_ = collect(tmp)
        audit(c_, t_, l_, verbose=False)
        fired = {"void": len(VOIDS), "violations": len(PROBLEMS)}

    after = _digest_store(live)
    if before != after:
        problems.append("the LIVE store changed during the self-test — the instrument wrote where it must not")

    # (d) THE SPEND PIN: the audit's own arithmetic must equal the runner's ledger reading — the
    #     number the stop-line is checked against. Caught live 2026-09-14: this instrument's sum
    #     omitted every recorder closure, so the figure it printed as "effective" sat ~$0.0139 below
    #     the runner's (and drifted ~$0.0014 further below with every treatment draw). The pin is an
    #     EQUALITY against the runner's own function, not a restatement of the same expression, so
    #     either side drifting alone fails here.
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import run_exp013 as X
        _c, _t, _l = collect(live)
        _unclosed, fsum_live, rsum_live = check_closure(_l, _c)
        recorded, reconciled, _open, _detail = X.ledger_totals()
        if abs((fsum_live + rsum_live) - (recorded + reconciled)) > 1e-9:
            problems.append(
                f"the audit's spend basis (${fsum_live + rsum_live:.6f}) disagrees with the "
                f"runner's ledger reading (${recorded + reconciled:.6f}) while both call the same "
                f"quantity 'effective'")
        if not any(e.get("event") == "recorder_finished" for e in _l):
            problems.append("the live ledger carries no recorder closure, so this pin cannot "
                            "exercise the recorder half of the sum")
    except Exception as e:  # a pin that cannot run must say so, never pass silently
        problems.append(f"could not cross-check the spend basis against the runner: {e!r}")

    print(f"SELFTEST corruption: {fired['violations']} violation(s) and {fired['void']} void(s) detected")
    ok = fired["void"] >= 1 and fired["violations"] >= 1 and not problems
    if not ok:
        problems.append("the detector did not fire on the corrupted copy")
    print("SELFTEST: " + ("OK — the detector fires on a corrupted copy and the live store is byte-identical"
                          if ok else "PROBLEMS"))
    for p in problems:
        print(f"  ! {p}")
    return 0 if ok else 1


def main() -> int:
    global EXP
    ap = argparse.ArgumentParser(description="read-only cross-check of EXP-013's counters/trajectories/ledger")
    ap.add_argument("--quiet", action="store_true", help="print only violations, voids and the exit code")
    ap.add_argument("--selftest", action="store_true", help="prove the detector fires on a corrupted /tmp copy")
    ap.add_argument("--root", default=EXP, help="experiment directory to audit (default: this repo's EXP-013)")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    EXP = os.path.abspath(args.root)
    for required in (EXP, os.path.join(EXP, "counters"), os.path.join(EXP, "trajectories")):
        if not os.path.isdir(required):
            print(f"FATAL: {required} is missing", file=sys.stderr)
            return 3

    counters, trajs, ledger = collect(EXP)
    audit(counters, trajs, ledger, verbose=not args.quiet)
    if args.quiet:
        for p in PROBLEMS:
            print(f"! {p}")
        for v in VOIDS:
            print(f"~ {v}")
        print(f"violations={len(PROBLEMS)} h4e_exposure={len(VOIDS)}")
    return 0 if not (PROBLEMS or VOIDS) else 2


if __name__ == "__main__":
    raise SystemExit(main())
