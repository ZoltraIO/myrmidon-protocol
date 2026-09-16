#!/usr/bin/env python3
"""EXP-014 records reconciler — a READ-ONLY, $0.00 cross-check of everything EXP-014's live phases
have written so far (Phase A's cold solo draws, Phase R's recorder store, Phase B1/B2's colony arms),
so a defect of the issue-0001..0004 class is caught at the tick it appears rather than at the gate.

WHAT IT IS NOT. It is not the gate. It renders no verdict, reads no threshold of the verdict math,
re-scores nothing, and writes no file (the self-test writes only into a throwaway /tmp copy).
`benchmark_gate_014.py` is the only thing that judges; `--instrument` is the only thing that reads
E1. This instrument asks whether the records a run leaves behind — the counter, the trajectory, the
recorder block and the spend ledger — agree with each other, whether the recording site's own
readings are internally consistent, and whether the instrument protocol the brief registered was
actually followed.

WHY IT EXISTS (the tick that found it missing, 2026-09-15 05:5x EDT). The 09:00Z entry recorded three
legibility gaps in the B1 store, one of them live: `R3` draw 4 died inside the provider call, the
driver aborted rather than spend against an unpriced book, and Hermes Echo settled the announced pair
with a `reconciled` ledger line at the runner's own casualty bound ($0.032480). Every OTHER reader of
this store must honour that line: `run_exp014.ledger_totals` does (it counts `reconciled` into
`recorded`), so a reconciler that sums only `attempt_finished` would report the $0.032480 as
unexplained spend and invite a second reconcile that double-counts it. That is a check, not a note.

THE COUPLING IT CHECKS (each of these has been a real defect in this lab):
  1. every `done` counter has a trajectory whose arm/draw match, and counter == record_014 == the
     ledger's `attempt_finished` line (checker_exit, checker_state, failure_mode, conversion,
     tool_calls, cost) — the issue-0001/0004 class, a schema-valid record whose copies disagree;
  2. record self-consistency: replayed_exit == recorded_exit, reasoning_coverage == 1.0 (H-4a),
     unsupported_completions == 0 (H-4b), one completion reading per recorded call and the WORKERS'
     4000 ceiling recorded on every arm (H-4f), the registered colony geometry, and `conversion`
     pinned to the runner's own definition (`state in (PASS, FAIL) and vec[CORE_PROPERTY]`);
  3. **H-4e-prime (Law 2, reading-SET consistency)**: every property's fresh replay reading must be a
     MEMBER of that property's recorded reading set; the record's `recorded_vector` must be a member
     of its own set; the modal-majority rule bounds the disagreement rate to [0, 0.5]; and a
     singleton set with a non-zero rate (or a non-singleton set with a zero rate) is a contradiction.
     This is the clause that replaces EXP-013's exact-match replay demand, which one coin-flip
     property took a whole verdict with (SYN-013 section 2). It can still FIRE, and the self-test
     proves it does;
  4. **H-4c-prime (Law 1, the per-round duplication geometry bound)**: `duplication_per_round` is
     present, one reading per recorded round, and each reading is an int <= 2. The cross-arm
     comparison is REPORTED here and never gated (a comparison against a constant is a veto — the
     defect that made EXP-013's GRADUATE branch unreachable);
  5. **UNEMITTED is never a count without its evidence** (brief section 5.7): every claim carries its
     own itemised event with tokens, latency and cost;
  6. **the recorder store (I-1/I-2/I-3 protocol)**: every draw's output ceiling is the recorder's own
     6000 (asserted constant) and the worker ceiling is never substituted; at most ONE declared retry
     was spent, and a retry IS spent when the first call fails to parse; every unparsed call carries a
     failure class from the registered tuple; the visibility window matches the registered
     seen/withheld lists; and the dose label follows brief section 3.3 from the record's OWN
     `violated_properties` and `coupled_property`, not from a flag;
  7. the recorder store and the ledger price the same money: the sum of the recorder blocks' costs
     must equal the sum of the ledger's `recorder_finished` lines (a recorder call that emitted
     nothing still bills, still counts, and must still be visible);
  8. nothing announced is silently dropped: every `attempt_started`/`recorder_started` is closed by
     its `attempt_finished`/`recorder_finished`, or by a `reconciled` entry that resolves it, or its
     counter is in flight — and the spend basis counts BOTH arm closures and recorder closures,
     because that is the number the runner's stop-line reads (the EXP-013 lesson: an audit that
     omitted recorder closures under-reported the stop-line by $0.0139 and drifted);
  9. the draw's seeded hill is byte-identical across the three colony arms of that draw and the
     cold-source extraction (`rho`) is identical across them — so the only difference between the
     arms can be the handed record block (brief section 4.2);
 10. a PIN against the runner's own module: the registered constants (ceiling, recorder ceiling,
     retry count, reading-set k, stop-line, arms, draws) are read back from `run_exp014` and the
     audit's spend basis is asserted EQUAL to `run_exp014.ledger_totals()`. Either side drifting
     alone fails here.

WHAT IT REPORTS BUT DOES NOT JUDGE. The union-input census (each draw's cold-failing set, the
candidate union as a SET with its cardinality distribution, the singleton disclosure, and the
per-arm p_union over the currently-evaluable draws). It is labelled NON-AUTHORITATIVE in the output:
the gate's own union endpoint, computed with its own replay instrument, is the endpoint of record. A
disagreement here is a finding for the operator, never a verdict change.

EXIT: 0 clean (in-flight allowed, no void) · 2 at least one coupling violation or void · 3 unreadable
store.
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
EXP = os.path.join(LAB, "experiments", "EXP-014")

COLD_ARM = "A0_cold"
HOT_ARMS = ("C1_field", "R3", "R4")
CORE_PROPERTY = "test_iii_transient_refusal_still_spools_once"       # spec index 2
MIRROR_PROPERTY = "test_iv_persistent_refusal_surfaced_and_bounded"  # spec index 3
PROPERTIES = ("test_i_concurrent_callers_spool_once",
              "test_ii_refused_delivery_leaves_no_spool_row",
              CORE_PROPERTY, MIRROR_PROPERTY,
              "test_v_no_stale_mark_after_spool")
WORKER_CEILING = 4000
RECORDER_CEILING = 6000
MAX_RECORDER_ATTEMPTS = 2          # I-2: ONE declared retry, never more
READING_SET_K = 3                  # H-4e-prime
FAILURE_CLASSES = ("ceiling_bound", "no_json", "bad_json", "missing_field", "transport")
RECORDER_SEES = ("TASK.md", "REGIONS.json", "cold_emitted_artifact", "failing_property_ids",
                 "property_ids_names")
RECORDER_WITHHELD = ("check/", "FAILURE.md", "assertion_line", "cold_checker_output_tail")
GEOMETRY = {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True, "repair_budget": 1,
            "max_calls_per_attempt": 40, "max_cost_per_attempt_usd": 8.0,
            "per_call_output_ceiling_tokens": 4000}
STOP_LINE_USD = 1.40
E1_BAR_NUM, E1_BAR_DEN = 12, 15
DRAWS_PRIMARY = 15
SENTINEL = "Injected failure"
SOLO_ARMS = (COLD_ARM,)

PROBLEMS: list[str] = []
VOIDS: list[str] = []


def problem(msg: str) -> None:
    PROBLEMS.append(msg)


def void(msg: str) -> None:
    VOIDS.append(msg)


def norm(prop):
    """A property id reduced to its name, so `check/spec_j1a3.py::test_x` and `test_x` compare."""
    if not isinstance(prop, str):
        return prop
    return prop.rsplit("::", 1)[-1]


def load_json(path, default=None):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception as exc:  # noqa: BLE001 - a store we cannot read is a finding, not a crash
        problem(f"unreadable {os.path.relpath(path, LAB)}: {exc}")
        return default


def sha256_bytes(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def collect(root):
    """The four records a run leaves behind, read-only."""
    counters, trajs, recorder = {}, {}, {}
    for path in glob.glob(os.path.join(root, "counters", "*.json")):
        d = load_json(path, {})
        if d:
            counters[(d.get("arm"), d.get("draw"))] = (d, os.path.relpath(path, LAB))
    for path in glob.glob(os.path.join(root, "trajectories", "*.json")):
        d = load_json(path, {})
        if d:
            trajs[(d.get("arm"), d.get("draw"))] = (d, os.path.basename(path))
    for path in glob.glob(os.path.join(root, "recorder", "*.json")):
        d = load_json(path, {})
        if d:
            recorder[d.get("draw")] = (d, os.path.basename(path))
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
    return counters, trajs, recorder, ledger


# ------------------------------------------------------------------ 1-5: the arm records ---

def check_records(counters, trajs, ledger):
    finished = {(e.get("arm"), e.get("draw")): e for e in ledger if e.get("event") == "attempt_finished"}
    done, inflight, rec_ctrs = [], [], {}
    for key in sorted(counters, key=lambda k: (str(k[0]), k[1] or 0)):
        arm, draw = key
        c, cpath = counters[key]
        if arm == "recorder":
            # The recorder ROLE keeps its own store, not a trajectory: `counters/recorder-drawNN.json`
            # is closed by `<EXP>/recorder/drawNN.json` and by the ledger's `recorder_finished` line.
            # Judging it as an arm record was this instrument's first live defect — 15 false "counter
            # is done but no trajectory exists" violations at 06:1x EDT on 2026-09-15.
            rec_ctrs[draw] = (c, cpath)
            continue
        if c.get("status") != "done":
            inflight.append((arm, draw, c.get("status"), key in trajs))
            continue
        t = trajs.get(key)
        if t is None:
            problem(f"{arm} d{draw}: counter is done but no trajectory exists")
            continue
        done.append((arm, draw))
        traj, tname = t
        if traj.get("arm") != arm or traj.get("draw") != draw:
            problem(f"{arm} d{draw}: trajectory {tname} records arm={traj.get('arm')} "
                    f"draw={traj.get('draw')}")
        rec = traj.get("record_014") or {}
        if not rec:
            problem(f"{arm} d{draw}: trajectory {tname} carries no record_014 (incomplete write?)")
            continue
        ex = traj.get("exp014") or {}

        # --- counter == record == ledger ---------------------------------------------------
        for field in ("checker_exit", "checker_state", "failure_mode", "conversion", "tool_calls"):
            if c.get(field) != rec.get(field):
                problem(f"{arm} d{draw}: counter {field}={c.get(field)!r} != record {field}="
                        f"{rec.get(field)!r}")
        if abs((c.get("cost_usd") or 0) - (rec.get("cost_usd") or 0)) > 1e-6:
            problem(f"{arm} d{draw}: counter cost {c.get('cost_usd')} != record cost "
                    f"{rec.get('cost_usd')}")
        fin = finished.get(key)
        if fin is None:
            problem(f"{arm} d{draw}: done but no ledger attempt_finished")
        else:
            if abs((fin.get("cost_usd") or 0) - (c.get("cost_usd") or 0)) > 1e-6:
                problem(f"{arm} d{draw}: ledger cost {fin.get('cost_usd')} != counter cost "
                        f"{c.get('cost_usd')}")
            if fin.get("checker_exit") != c.get("checker_exit"):
                problem(f"{arm} d{draw}: ledger checker_exit {fin.get('checker_exit')!r} != counter "
                        f"{c.get('checker_exit')!r}")
            if fin.get("trajectory") != tname:
                problem(f"{arm} d{draw}: ledger trajectory {fin.get('trajectory')!r} != the file on "
                        f"disk {tname!r}")

        # --- record self-consistency -------------------------------------------------------
        state = rec.get("checker_state")
        if rec.get("replayed_exit") != rec.get("recorded_exit"):
            problem(f"{arm} d{draw}: replay exit {rec.get('replayed_exit')} != recorded "
                    f"{rec.get('recorded_exit')} (H-4e-prime)")
        if rec.get("success") != int(state == "PASS"):
            problem(f"{arm} d{draw}: success={rec.get('success')} on a {state!r} run")
        vec = rec.get("recorded_vector") or {}
        rvec = rec.get("replayed_vector") or {}
        sets = rec.get("recorded_reading_sets") or {}
        rates = rec.get("reading_disagreement_rate") or {}
        if sorted(vec) != sorted(PROPERTIES):
            problem(f"{arm} d{draw}: recorded_vector keys drift from the frozen spec: {sorted(vec)}")
        if sorted(rvec) != sorted(PROPERTIES):
            problem(f"{arm} d{draw}: replayed_vector keys drift from the frozen spec: {sorted(rvec)}")
        if rec.get("reading_set_samples") != READING_SET_K:
            problem(f"{arm} d{draw}: reading_set_samples={rec.get('reading_set_samples')!r} != the "
                    f"registered k={READING_SET_K} (H-4e-prime)")
        for p in sorted(set(vec) | set(sets)):
            rs = sets.get(p)
            if not isinstance(rs, list) or not rs:
                problem(f"{arm} d{draw}: H-4e-prime: no recorded reading set for {norm(p)}")
            else:
                members = set(rs)
                if len(members) != len(rs):
                    problem(f"{arm} d{draw}: {norm(p)}: the reading set carries a duplicate "
                            f"reading {rs} — a set was registered, not a sample list")
                if vec.get(p) not in members:
                    problem(f"{arm} d{draw}: {norm(p)}: the recorded (modal) reading {vec.get(p)!r} "
                            f"is not a member of its own reading set {rs} (H-4e-prime)")
                if rvec.get(p) not in members:
                    problem(f"{arm} d{draw}: {norm(p)}: H-4e-prime FIRES — the fresh replay reads "
                            f"{rvec.get(p)!r}, outside the recorded reading set {rs}")
            rate = rates.get(p)
            if not isinstance(rate, (int, float)):
                problem(f"{arm} d{draw}: {norm(p)}: disagreement rate {rate!r} is not a number "
                        f"(H-4e-prime records it at the recording site)")
                continue
            if not (0.0 - 1e-9 <= rate <= 0.5 + 1e-9):
                problem(f"{arm} d{draw}: {norm(p)}: disagreement rate {rate} outside [0, 0.5] — the "
                        f"modal-majority rule holds at least half the samples")
            if isinstance(rs, list) and rs:
                non_singleton = len(set(rs)) > 1
                if non_singleton and rate <= 0:
                    problem(f"{arm} d{draw}: {norm(p)}: a non-singleton reading set {rs} with a zero "
                            f"disagreement rate")
                if (not non_singleton) and rate > 0:
                    problem(f"{arm} d{draw}: {norm(p)}: a singleton reading set {rs} with a non-zero "
                            f"disagreement rate {rate}")
        if rec.get("reasoning_coverage") != 1.0:
            problem(f"{arm} d{draw}: reasoning_coverage {rec.get('reasoning_coverage')} (H-4a)")
        if (rec.get("unsupported_completions") or 0) != 0:
            problem(f"{arm} d{draw}: unsupported_completions {rec.get('unsupported_completions')} "
                    f"(H-4b)")
        expect_conv = int(state in ("PASS", "FAIL") and bool(vec.get(CORE_PROPERTY)))
        if rec.get("conversion") != expect_conv:
            problem(f"{arm} d{draw}: conversion {rec.get('conversion')} != the runner's own "
                    f"definition on this vector ({expect_conv})")
        ct = rec.get("completion_tokens")
        if not isinstance(ct, list):
            problem(f"{arm} d{draw}: completion_tokens is {type(ct).__name__}, not a list (H-4f)")
        elif len(ct) != rec.get("tool_calls"):
            problem(f"{arm} d{draw}: {len(ct)} completion reading(s) for "
                    f"{rec.get('tool_calls')} recorded call(s) (H-4f)")
        if rec.get("output_ceiling_tokens") != WORKER_CEILING:
            problem(f"{arm} d{draw}: output_ceiling_tokens={rec.get('output_ceiling_tokens')!r} != "
                    f"the workers' registered {WORKER_CEILING} (brief 3.1 I-1: the worker ceiling is "
                    f"HELD, only the recorder role's is raised)")

        # H-4c-prime (Law 1): the per-round geometry bound, one definition on every arm
        dpr = rec.get("duplication_per_round")
        if not isinstance(dpr, list) or not dpr:
            problem(f"{arm} d{draw}: no per-round duplication reading (H-4c-prime)")
        else:
            if len(dpr) != (rec.get("rounds") or 0):
                problem(f"{arm} d{draw}: {len(dpr)} duplication reading(s) for {rec.get('rounds')} "
                        f"recorded round(s) — one reading per round (H-4c-prime)")
            for i, d in enumerate(dpr):
                if not isinstance(d, int) or isinstance(d, bool) or d > 2:
                    problem(f"{arm} d{draw}: H-4c-prime FIRES — round {i + 1} duplication {d!r} "
                            f"exceeds the geometry bound 2")
        if rec.get("duplication") is not None and dpr:
            if abs(float(rec.get("duplication") or 0) - sum(dpr) / len(dpr)) > 1e-6:
                problem(f"{arm} d{draw}: duplication {rec.get('duplication')} is not the mean of its "
                        f"own per-round readings {dpr}")

        # UNEMITTED is never a count without its evidence (brief 5.7)
        claims = rec.get("unemitted_claims") or 0
        events = rec.get("unemitted_events")
        reclaims = rec.get("unemitted_reclaims")
        if not isinstance(events, list):
            problem(f"{arm} d{draw}: unemitted_events is {type(events).__name__}, not a list")
        elif len(events) != claims:
            problem(f"{arm} d{draw}: {claims} UNEMITTED claim(s) but {len(events)} itemised "
                    f"event(s)")
        else:
            for e in events:
                if not isinstance(e, dict):
                    problem(f"{arm} d{draw}: an UNEMITTED event is not an object: {e!r}")
                    continue
                for f in ("tokens", "latency_s", "cost_usd"):
                    if e.get(f) is None:
                        problem(f"{arm} d{draw}: an UNEMITTED event carries no {f} (brief 5.7)")
        if isinstance(reclaims, int) and reclaims > claims:
            problem(f"{arm} d{draw}: {reclaims} reclaim(s) exceed {claims} claim(s)")

        # failure_mode rules (brief 6.5d, EXP-012 audit check 6)
        mode = rec.get("failure_mode")
        if state == "FAIL":
            if mode not in ("PROPERTY", "COLLECTION"):
                problem(f"{arm} d{draw}: a FAIL carries failure_mode {mode!r} outside "
                        f"{{PROPERTY, COLLECTION}}")
            if mode == "PROPERTY" and not (rec.get("failing_properties") or []):
                problem(f"{arm} d{draw}: PROPERTY-level failure with an empty failing-property set")
        elif mode is not None:
            problem(f"{arm} d{draw}: failure_mode {mode!r} on a {state!r} run — only a "
                    f"token-verified FAIL may carry a mode")
        if state == "CRASHED":
            void(f"{arm} d{draw}: CRASHED (no verdict token) — void evidence, never a FAIL; and the "
                 f"gate's own REC_FIELDS demand a non-null checker_token while its CRASHED clause "
                 f"demands the opposite, so a scored corpus containing this record exits 3 with NO "
                 f"verdict (the EXP-013 amendment-004 arithmetic, carried forward)")

        # geometry held, not varied (brief 4.1)
        g = ex.get("geometry") or {}
        for k, v in GEOMETRY.items():
            if g.get(k) != v:
                problem(f"{arm} d{draw}: geometry {k}={g.get(k)!r} != the registered {v!r}")

        # the handed-record form per arm, and the sentinel
        hr = ex.get("handed_record")
        expect = {"R3": "R3", "R4": "R4"}.get(arm)
        r_dose = (ex.get("recorder") or {}).get("dose") \
            if isinstance(ex.get("recorder"), dict) else None
        if arm == "R4" and r_dose == "null_dose":
            # brief section 3.3: when the recorder emitted nothing on either attempt, the
            # INTENTION-TO-TREAT fallback hands the RUNG-3 BLOCK ITSELF to the treatment arm, so
            # 'R3' is the correct form on that draw. The gate already makes this case a schema
            # check (rung4_block == rung3_block); this expectation was hard-coded and called the
            # registered fallback a coupling violation the first time a null_dose draw existed in
            # the store (draw 14, 2026-09-15 23:13 EDT; first audit after it, 2026-09-15 21:36
            # EDT-equivalent tick). Dose-aware, never relaxed on a parsed dose.
            expect = "R3"
        if arm == COLD_ARM:
            if hr is not None:
                problem(f"{arm} d{draw}: the cold source carries a handed_record")
            if ex.get("handed_record_hash") is not None:
                problem(f"{arm} d{draw}: the cold source carries a handed_record_hash")
        else:
            if expect is None:
                if hr is not None:
                    problem(f"{arm} d{draw}: the field arm carries a handed record")
            else:
                if (hr or {}).get("form") != expect:
                    problem(f"{arm} d{draw}: handed form {(hr or {}).get('form')!r} != {expect!r}")
                if ex.get("handed_record_hash") != (hr or {}).get("hash"):
                    problem(f"{arm} d{draw}: exp014.handed_record_hash != handed_record.hash")
        rho = ex.get("rho") or {}
        if arm in ("R3", "R4"):
            if bool(rho.get("applicable")) != (hr is not None):
                problem(f"{arm} d{draw}: rho.applicable={rho.get('applicable')} but "
                        f"handed_record {'present' if hr else 'absent'}")
        assertion = rho.get("assertion")
        if isinstance(assertion, str) and SENTINEL in assertion:
            problem(f"{arm} d{draw}: the cold-source assertion carries the {SENTINEL!r} sentinel")
    return done, inflight, rec_ctrs


# ------------------------------------------------- 9: the draw's seeded hill / rho coupling ---

def check_draw_coupling(trajs):
    by_draw = collections.defaultdict(dict)
    for (arm, draw), (t, _n) in trajs.items():
        by_draw[draw][arm] = (t.get("exp014") or {})
    for draw in sorted(by_draw, key=lambda x: x or 0):
        arms = by_draw[draw]
        seeds, rhos = {}, {}
        for arm in HOT_ARMS:
            ex = arms.get(arm)
            if ex is None:
                continue
            seed = ex.get("seeded_hill")
            if seed is not None:
                seeds[arm] = sha256_bytes(json.dumps(seed, sort_keys=True).encode())
            rho = ex.get("rho")
            if rho is not None:
                rhos[arm] = sha256_bytes(json.dumps(
                    {"applicable": rho.get("applicable"),
                     "properties": sorted(norm(p) for p in (rho.get("properties") or [])),
                     "assertion": rho.get("assertion")}, sort_keys=True).encode())
        if len(set(seeds.values())) > 1:
            problem(f"draw {draw}: the seeded hill is NOT byte-identical across the colony arms "
                    f"(brief 4.2): " + ", ".join(f"{k}={v[:16]}" for k, v in seeds.items()))
        if len(set(rhos.values())) > 1:
            problem(f"draw {draw}: the cold-source extraction (rho) differs across the colony arms "
                    f"— the record is not the only difference between them: "
                    + ", ".join(f"{k}={v[:16]}" for k, v in rhos.items()))
        # the handed BLOCK across the two record arms (brief 3.3 + 3.1 I-3): the ITT fallback is
        # load-bearing, so on a null_dose draw the treatment must be handed the control's OWN block,
        # and on a parsed dose the two blocks CANNOT be identical because rung 4 is the rung-3 block
        # plus exactly the two coupling lines. This is the gate's own clause (rho's null_dose check
        # and H-4g), mirrored here so the companion instrument can see a mislabelled hand-over.
        hand, doses = {}, {}
        for arm in ("R3", "R4"):
            ex = arms.get(arm)
            if ex is None:
                continue
            hr = ex.get("handed_record")
            if isinstance(hr, dict):
                hand[arm] = hr.get("hash")
            doses[arm] = (ex.get("recorder") or {}).get("dose") \
                if isinstance(ex.get("recorder"), dict) else None
        if hand.get("R3") and hand.get("R4"):
            if doses.get("R4") == "null_dose":
                if hand["R4"] != hand["R3"]:
                    problem(f"draw {draw}: dose is null_dose but the treatment's handed block "
                            f"{hand['R4']} is not the control's own block {hand['R3']} — the "
                            f"registered ITT fallback hands the rung-3 block itself (brief 3.3)")
            elif hand["R4"] == hand["R3"]:
                problem(f"draw {draw}: the treatment's handed block equals the control's although "
                        f"the dose is {doses.get('R4')!r} — a parsed dose adds the two coupling "
                        f"lines, so the two blocks cannot be identical (brief 3.1 I-3)")


# ------------------------------------------------------ 6-8: the recorder store + closure ---

def check_recorder(recorder, counters, ledger, rec_ctrs):
    """The instrument protocol (I-1/I-2/I-3) and the E1 arithmetic, reported read-only."""
    out = {"missing": [], "delivered": 0, "delivered_draws": [], "first": 0, "classes": {},
           "uncoupled": 0, "coupled": 0, "null_dose": 0, "cost": 0.0, "all_calls": 0,
           "n_calls": 0, "latencies": [], "no_counter": [], "counter_costs": []}
    for draw in range(1, DRAWS_PRIMARY + 1):
        if draw not in recorder:
            out["missing"].append(draw)
            continue
        d, name = recorder[draw]
        r = d.get("recorder") or {}
        if d.get("output_ceiling_tokens") != RECORDER_CEILING:
            problem(f"recorder d{draw}: block ceiling {d.get('output_ceiling_tokens')!r} != the "
                    f"recorder's registered {RECORDER_CEILING} (I-1)")
        if r.get("output_ceiling_tokens") != RECORDER_CEILING or r.get("max_tokens") != RECORDER_CEILING:
            problem(f"recorder d{draw}: the call's own ceiling {r.get('output_ceiling_tokens')!r}/"
                    f"{r.get('max_tokens')!r} != {RECORDER_CEILING} (I-1)")
        if r.get("retry_declared") != MAX_RECORDER_ATTEMPTS - 1:
            problem(f"recorder d{draw}: retry_declared={r.get('retry_declared')!r} != the registered "
                    f"{MAX_RECORDER_ATTEMPTS - 1} (I-2)")
        attempts = r.get("attempts")
        if not isinstance(attempts, list) or not attempts:
            problem(f"recorder d{draw}: no call is itemised")
            continue
        if len(attempts) > MAX_RECORDER_ATTEMPTS:
            problem(f"recorder d{draw}: {len(attempts)} calls for ONE draw — the registered retry "
                    f"is one ({MAX_RECORDER_ATTEMPTS} calls maximum)")
        if len(r.get("completion_tokens") or []) != len(attempts):
            problem(f"recorder d{draw}: {len(r.get('completion_tokens') or [])} completion reading(s) "
                    f"for {len(attempts)} call(s) — one reading per call")
        for i, a in enumerate(attempts, 1):
            parsed = bool(a.get("parsed"))
            cls = a.get("failure_class")
            if parsed:
                if cls is not None:
                    problem(f"recorder d{draw} call {i}: a parsed call carries failure_class {cls!r}")
            else:
                if cls not in FAILURE_CLASSES:
                    problem(f"recorder d{draw} call {i}: an unparsed call carries failure_class "
                            f"{cls!r}, outside the registered classes {FAILURE_CLASSES}")
                out["classes"][cls] = out["classes"].get(cls, 0) + 1
            out["n_calls"] += 1
            out["latencies"].append(float(a.get("latency_s") or 0.0))
        if not bool(attempts[-1].get("parsed")) and len(attempts) == 1:
            problem(f"recorder d{draw}: the only call failed to parse and the declared retry was "
                    f"never spent (I-2)")
        parsed = bool(r.get("parsed"))
        if parsed != bool(attempts[-1].get("parsed")):
            problem(f"recorder d{draw}: block parsed={parsed} != its own last call's parse state")
        first_parsed = bool(attempts[0].get("parsed"))
        if r.get("first_attempt_parsed") != first_parsed:
            problem(f"recorder d{draw}: first_attempt_parsed={r.get('first_attempt_parsed')!r} != "
                    f"the first call's own {first_parsed!r}")
        delivered_by = r.get("delivered_by")
        if parsed and delivered_by not in ("first", "retry"):
            problem(f"recorder d{draw}: delivered_by={delivered_by!r} on a parsed block")
        if not parsed and delivered_by is not None:
            problem(f"recorder d{draw}: delivered_by={delivered_by!r} on an unparsed block")
        if delivered_by == "first" and not first_parsed:
            problem(f"recorder d{draw}: delivered_by='first' but the first call did not parse")
        if delivered_by == "retry" and (first_parsed or not parsed):
            problem(f"recorder d{draw}: delivered_by='retry' but first_parsed={first_parsed!r} / "
                    f"parsed={parsed!r}")

        # the dose label follows brief 3.3 from the record's OWN fields, never from a flag
        violated = {norm(p) for p in (r.get("violated_properties") or [])}
        cp = r.get("coupled_property")
        if not parsed:
            expect_dose = "null_dose"
        elif cp is None or norm(cp) in violated:
            expect_dose = "uncoupled"
        else:
            expect_dose = "coupled"
        if r.get("dose") != expect_dose:
            problem(f"recorder d{draw}: dose {r.get('dose')!r} != {expect_dose!r} under brief 3.3 "
                    f"(coupled_property={cp!r}, violated={sorted(violated)})")
        out[r.get("dose") if r.get("dose") in ("coupled", "uncoupled", "null_dose")
            else "null_dose"] += 1

        # the visibility window is the registered one (brief 3.2), on both sides
        vis = r.get("source_visibility") or {}
        if tuple(vis.get("seen") or ()) != RECORDER_SEES:
            problem(f"recorder d{draw}: the seen window {vis.get('seen')!r} != the registered "
                    f"{list(RECORDER_SEES)!r}")
        if tuple(vis.get("withheld") or ()) != RECORDER_WITHHELD:
            problem(f"recorder d{draw}: the withheld window {vis.get('withheld')!r} != the "
                    f"registered {list(RECORDER_WITHHELD)!r}")
        if r.get("task_md_redacted") is not True:
            problem(f"recorder d{draw}: task_md_redacted={r.get('task_md_redacted')!r} — the trap "
                    f"bullet must be redacted as every runner sees it")

        # applicable tracks the draw's own cold source (a recorder on a passing source is void)
        cold = (counters.get((COLD_ARM, draw)) or ({}, ""))[0]
        cold_mode = cold.get("failure_mode")
        if cold_mode is not None and bool(r.get("applicable")) != (cold_mode == "PROPERTY"):
            problem(f"recorder d{draw}: applicable={r.get('applicable')!r} but the cold source's "
                    f"failure_mode is {cold_mode!r}")

        if r.get("cost_usd") is None:
            problem(f"recorder d{draw}: the block carries no cost — a call that emitted nothing "
                    f"still bills")
        out["cost"] += float(r.get("cost_usd") or 0.0)
        if parsed:
            out["delivered"] += 1
            out["delivered_draws"].append(draw)
        if first_parsed:
            out["first"] += 1
        out["all_calls"] += len(attempts)

    # the recorder role's own COUNTER closes against its own store (never against a trajectory)
    for draw, (c, cpath) in sorted(rec_ctrs.items()):
        if c.get("status") != "done":
            continue
        blk = recorder.get(draw)
        if blk is None:
            problem(f"recorder counter d{draw}: marked done but no block in the recorder store")
            continue
        br = blk[0].get("recorder") or {}
        for field in ("parsed", "delivered_by", "dose", "tool_calls", "completion_tokens",
                      "failure_classes"):
            if c.get(field) != br.get(field):
                problem(f"recorder counter d{draw}: {field}={c.get(field)!r} != the block's "
                        f"{br.get(field)!r}")
        if c.get("recorder_ceiling_tokens") != RECORDER_CEILING:
            problem(f"recorder counter d{draw}: recorder_ceiling_tokens="
                    f"{c.get('recorder_ceiling_tokens')!r} != {RECORDER_CEILING} (I-1)")
        if abs((c.get("cost_usd") or 0) - (br.get("cost_usd") or 0)) > 1e-6:
            problem(f"recorder counter d{draw}: cost {c.get('cost_usd')} != the block's "
                    f"{br.get('cost_usd')}")
        out["counter_costs"].append(float(c.get("cost_usd") or 0.0))
    out["no_counter"] = sorted(set(recorder) - set(rec_ctrs))
    if out["no_counter"]:
        problem(f"recorder block(s) in the store with no counter of their own: {out['no_counter']}")

    # the store and the ledger price the same money
    led_cost = sum(float(e.get("cost_usd") or 0) for e in ledger
                   if e.get("event") == "recorder_finished")
    if abs(out["cost"] - led_cost) > 1e-6:
        problem(f"the recorder store prices ${out['cost']:.6f} while the ledger's recorder_finished "
                f"lines total ${led_cost:.6f}")
    listed = {e.get("draw") for e in ledger if e.get("event") == "recorder_finished"}
    if set(recorder) - listed:
        problem(f"recorder block(s) in the store with no recorder_finished ledger line: "
                f"{sorted(set(recorder) - listed)}")
    out["ledger_cost"] = led_cost
    return out


def check_closure(ledger, counters):
    """Nothing announced is silently dropped; the spend basis is the runner's own."""
    def role(e):
        return "recorder" if str(e.get("event") or "").startswith("recorder") else "arm"

    def key(e):
        return (e.get("arm"), e.get("draw"), int(e.get("attempt") or 1), role(e))

    started = {key(e) for e in ledger
               if e.get("event") in ("attempt_started", "recorder_started")}
    closed = {key(e) for e in ledger
              if e.get("event") in ("attempt_finished", "recorder_finished")}
    resolved = set()
    for e in ledger:
        if e.get("event") == "reconciled":
            for k in (e.get("resolves") or []):
                k = tuple(k)
                # a legacy reconciliation names an (arm, draw, attempt) triple and closes the arm role
                resolved.add(k[:4] if len(k) >= 4 else (k[0], k[1], k[2], "arm"))
    inflight = {(a, d) for (a, d), (c, _p) in counters.items() if c.get("status") != "done"}
    unclosed = sorted(k for k in started
                      if k not in closed and k not in resolved and (k[0], k[1]) not in inflight)
    for arm, draw, attempt, rl in unclosed:
        problem(f"{arm} d{draw} attempt {attempt} ({rl}): announced but neither finished nor "
                f"reconciled, and no counter of that pair is in flight — dropped without booking "
                f"its cost")
    # `recorded` counts BOTH arm closures and recorder closures (run_exp014.ledger_totals): a
    # recorder call is announced and closed like an arm attempt, and its cost is part of what the
    # stop-line reads. An audit that summed only `attempt_finished` under-reported EXP-013's
    # effective spend by $0.0139 and drifted further with every treatment draw (audit_exp013 doc).
    fsum = sum(e.get("cost_usd") or 0 for e in ledger
               if e.get("event") in ("attempt_finished", "recorder_finished"))
    rsum = sum(e.get("cost_usd") or 0 for e in ledger if e.get("event") == "reconciled")
    return unclosed, fsum, rsum


# --------------------------------------------------------------- the union-input census ---

def union_census(trajs, counters, done):
    """REPORTED ONLY, non-authoritative: the gate's own union endpoint is the endpoint of record.
    A draw with NO colony arm yet is PENDING, never an empty union — treating absence as evidence
    was this census's own second live defect (13 draws read as "union EMPTY" at 06:1x EDT 2026-09-15
    when 10 of them had no `C1_field`/`R3` record at all)."""
    vec = {}
    for (arm, draw) in done:
        vec[(arm, draw)] = (trajs.get((arm, draw), ({}, ""))[0].get("record_014") or {})
    rows, card = [], collections.Counter()
    sat = collections.Counter()
    evaluable = pending = empty = 0
    for draw in sorted({d for (_a, d) in vec}, key=lambda x: x or 0):
        cold = vec.get((COLD_ARM, draw)) or {}
        cold_vec = cold.get("recorded_vector") or {}
        cold_failing = {p for p in PROPERTIES if cold_vec.get(p) is False}
        if not cold_failing or cold.get("checker_state") != "FAIL" \
                or cold.get("failure_mode") != "PROPERTY":
            rows.append((draw, "N/A (no comparable PROPERTY-level cold baseline)", None, None))
            continue
        arms = {a: (vec.get((a, draw)) or {}).get("recorded_vector") or {}
                for a in HOT_ARMS if (a, draw) in vec}
        if not arms:
            pending += 1
            rows.append((draw, "PENDING (no colony arm has run on this draw yet)", None, None))
            continue
        union = {p for p in cold_failing if any(av.get(p) is True for av in arms.values())}
        evaluable += 1
        card[len(union)] += 1
        if not union:
            empty += 1
        for a, av in arms.items():
            if union_satisfied(av, union, cold_vec):
                sat[a] += 1
        rows.append((draw, sorted(norm(p) for p in union), arms, cold_vec))
    return rows, card, sat, evaluable, pending, empty


# ------------------------------------------------------------------ 10: the runner pin ---

def check_pins(fsum, rsum):
    """Read the registered constants back from the runner and assert the spend basis EQUAL to its own
    reader. A pin that cannot run must say so, never pass silently."""
    try:
        sys.path.insert(0, HERE)
        import run_exp014 as X
    except Exception as exc:  # noqa: BLE001
        problem(f"could not import the runner to pin the constants/spend basis: {exc!r}")
        return None
    expect = {"CEILING": WORKER_CEILING, "RECORDER_CEILING": RECORDER_CEILING,
              "MAX_RECORDER_ATTEMPTS": MAX_RECORDER_ATTEMPTS, "READING_SET_K": READING_SET_K,
              "STOP_LINE_USD": STOP_LINE_USD, "CORE_PROPERTY": CORE_PROPERTY,
              "DRAWS_PRIMARY": DRAWS_PRIMARY, "COLD_ARM": COLD_ARM, "HOT_ARMS": HOT_ARMS,
              "FAILURE_CLASSES": FAILURE_CLASSES, "RECORDER_SEES": RECORDER_SEES,
              "RECORDER_WITHHELD": RECORDER_WITHHELD}
    for name, want in expect.items():
        got = getattr(X, name, "<missing>")
        if got != want:
            problem(f"the runner's {name}={got!r} != this instrument's {want!r} — one of the two "
                    f"has drifted from the registration")
    try:
        recorded, reconciled, open_, detail = X.ledger_totals()
    except Exception as exc:  # noqa: BLE001
        problem(f"could not read the runner's own ledger totals: {exc!r}")
        return None
    if abs((fsum + rsum) - (recorded + reconciled)) > 1e-9:
        problem(f"the audit's spend basis (${fsum + rsum:.6f}) disagrees with the runner's ledger "
                f"reading (${recorded + reconciled:.6f}) while both call the same quantity")
    return recorded, reconciled, open_, detail


# ------------------------------------------------------------------------------- the audit ---

def audit(counters, trajs, recorder, ledger, verbose=True, pin_runner=True):
    done, inflight, rec_ctrs = check_records(counters, trajs, ledger)
    check_draw_coupling(trajs)
    rec = check_recorder(recorder, counters, ledger, rec_ctrs)
    unclosed, fsum, rsum = check_closure(ledger, counters)
    rows, card, sat, evaluable, pending, empty = union_census(trajs, counters, done)

    if not verbose:
        return done, fsum, rsum

    print(f"EXP-014 records audit — {len(counters)} counter(s), {len(trajs)} trajectory(ies), "
          f"{len(recorder)} recorder block(s), {len(ledger)} ledger entr(ies)")
    print(f"  done: {len(done)}   in-flight/incomplete counters: {len(counters) - len(done)}")
    by_arm = collections.defaultdict(list)
    for arm, draw in done:
        by_arm[arm].append(draw)
    for arm in sorted(by_arm):
        print(f"    {arm:<9} {len(by_arm[arm]):>3} done  draws {sorted(by_arm[arm])}")
    for arm, draw, status, has_traj in inflight:
        print(f"    IN-FLIGHT  {arm} d{draw}: counter status={status!r}, trajectory "
              f"{'written (post-run tail pending)' if has_traj else 'not yet written'}")
    modes, conv, dpr_max = collections.Counter(), collections.Counter(), collections.Counter()
    for arm, draw in done:
        r = (trajs.get((arm, draw), ({}, ""))[0].get("record_014") or {})
        modes[(arm, r.get("failure_mode"))] += 1
        conv[arm] += (r.get("conversion") or 0)
        for d in (r.get("duplication_per_round") or []):
            dpr_max[arm] = max(dpr_max[arm], d if isinstance(d, int) else 0)
    print("  failure_mode: " + ", ".join(f"{a}/{m}={n}" for (a, m), n
                                        in sorted(modes.items(), key=lambda kv: (str(kv[0][0]),
                                                                                str(kv[0][1])))))
    print("  target conversion (REPORTED, H-3 — NOT the gating union endpoint; a FAIL can convert): "
          + ", ".join(f"{a}={n}/{len(by_arm[a])}" for a, n in sorted(conv.items())))
    print("  H-4c-prime max per-round duplication by arm (bound 2; the cross-arm comparison is "
          "REPORTED, never gated): "
          + ", ".join(f"{a}={dpr_max[a]}" for a in sorted(dpr_max) or ["<none>"]))
    # reading-set disagreement, the live face of H-4e-prime
    dis = collections.Counter()
    for arm, draw in done:
        r = (trajs.get((arm, draw), ({}, ""))[0].get("record_014") or {})
        for p, v in (r.get("reading_disagreement_rate") or {}).items():
            if v:
                dis[(arm, norm(p))] += 1
    print(f"  H-4e-prime non-zero reading disagreement: "
          + (", ".join(f"{a}/{p}x{n}" for (a, p), n in sorted(dis.items())) or "none"))

    print(f"  RECORDER STORE (Phase R): {len(recorder)}/{DRAWS_PRIMARY} draws"
          + (f", missing {rec['missing']}" if rec["missing"] else "")
          + f" | delivered-by-draw {rec['delivered']}/{DRAWS_PRIMARY} "
            f"= {rec['delivered'] / DRAWS_PRIMARY:.4f} (E1 bar {E1_BAR_NUM}/{E1_BAR_DEN}; "
            f"--instrument is the reader of record)"
          + f" | first-attempt {rec['first']}/{DRAWS_PRIMARY} = {rec['first'] / DRAWS_PRIMARY:.4f}"
          + f" | calls {rec['n_calls']}, all-calls parsed {rec['delivered']}/{rec['n_calls']}")
    print(f"    dose census: coupled={rec['coupled']} uncoupled={rec['uncoupled']} "
          f"null_dose={rec['null_dose']}   failure classes: "
          + (", ".join(f"{k}={v}" for k, v in sorted(rec["classes"].items())) or "none"))
    print(f"    recorder cost ${rec['cost']:.6f} (store) vs ${rec['ledger_cost']:.6f} (ledger's own "
          f"recorder_finished lines)")
    gate_eval = evaluable - empty   # the gate's denominator: comparable AND NON-EMPTY union
    print("  UNION-INPUT CENSUS (NON-AUTHORITATIVE — read from the recorded vectors; the gate's own "
          "union endpoint, computed with its own replay instrument, is the endpoint of record):")
    print(f"    INPUT CLASS (comparable PROPERTY-level cold baseline + >=1 colony arm present; "
          f"EMPTY unions INCLUDED): {evaluable}   PENDING (cold baseline comparable, no colony arm "
          f"yet): {pending}   N/A (no comparable baseline): "
          f"{sum(1 for _d, u, a, _cv in rows if a is None and str(u).startswith('N/A'))}")
    print(f"    of those, EMPTY UNION (N/A, never a pass): {empty}  =>  the GATE's own denominator "
          f"(comparable AND NON-EMPTY union) is {gate_eval}. §5.2's power floor (`a denominator < 5 "
          f"is INCONCLUSIVE, never a verdict`) and this experiment's E2/E3 denominators read THAT "
          f"number, never the input class; `scripts/report_exp014_readout.py` renders it through "
          f"the gate's own code.")
    print(f"    union cardinality distribution: "
          + (", ".join(f"|U|={k}: {v}" for k, v in sorted(card.items())) or "none")
          + f"   (empty union — N/A, never a pass: {empty})"
          + ("   EVERY non-empty union is a SINGLETON — a single-property reading, not constraint "
             "integration (H-4u, Law 3)" if card and set(card) == {1} else ""))
    r4_done = len(set(by_arm.get("R4", [])))
    if r4_done >= DRAWS_PRIMARY:
        print(f"    NOTE: the corpus is COMPLETE — all {r4_done} draws carry the treatment arm (`R4`), "
              f"so this reading is final for the primary cohort rather than provisional. It is still "
              f"NON-AUTHORITATIVE: the gate's own union endpoint is the endpoint of record.")
    else:
        print(f"    NOTE: `R4` has run on {r4_done}/{DRAWS_PRIMARY} draws, so a union can only GROW "
              f"when the treatment's artifact joins it; this reading is provisional by construction.")
    for a in HOT_ARMS:
        if by_arm.get(a):
            print(f"    p_union[{a}] = {sat[a]}/{gate_eval}  (over the GATE's denominator)"
                  if gate_eval else f"    p_union[{a}] = N/A (no evaluable draw yet)")
    for draw, u, arms, cold_vec in rows:
        if arms is None:
            print(f"    draw {draw}: {u}")
            continue
        flags = []
        for a in HOT_ARMS:
            av = arms.get(a)
            if av is None:
                flags.append(f"{a}:--")
            elif not u:
                flags.append(f"{a}:N/A")
            else:
                flags.append(f"{a}:" + ("Y" if union_satisfied(av, u, cold_vec) else "n"))
        print(f"    draw {draw}: union={u if u else 'EMPTY (N/A, never a pass)'}  " + " ".join(flags))

    print(f"  announced-but-unclosed attempts (may be in flight): {unclosed or 'none'}")
    print(f"  spend: finished (attempts+recorders) ${fsum:.6f} | reconciled ${rsum:.6f} | "
          f"effective ${fsum + rsum:.6f} = {(fsum + rsum) / STOP_LINE_USD * 100:.2f} % of the "
          f"${STOP_LINE_USD:.2f} pre-registered stop-line  [the ledger's recorded+reconciled — the "
          f"same basis the runner's stop-line reads; VERDICT-NEUTRAL, the gate reads no spend number]")
    for e in ledger:
        if e.get("event") == "reconciled":
            note = (e.get("note") or "").strip().replace("\n", " ")
            print(f"  RECONCILED ${float(e.get('cost_usd') or 0):.6f} resolves {e.get('resolves')} "
                  f"conservative={e.get('conservative')!r} :: {note[:220]}"
                  + ("…" if len(note) > 220 else ""))
    if pin_runner:
        pins = check_pins(fsum, rsum)
        if pins is not None:
            recorded, reconciled, open_, _detail = pins
            print(f"  PIN vs the runner's own reader: recorded ${recorded:.6f} + reconciled "
                  f"${reconciled:.6f} = ${recorded + reconciled:.6f}; open pairs "
                  f"{open_ if open_ else 'none'}")
    print(f"  VIOLATIONS: {len(PROBLEMS)}")
    for p in PROBLEMS:
        print(f"    ! {p}")
    print(f"  VOIDS (no readable verdict — never a FAIL): {len(VOIDS)}")
    for v in VOIDS:
        print(f"    ~ {v}")
    return done, fsum, rsum


def union_satisfied(arm_vec, union, cold_vec):
    """The census's own reading of the §5.3 bar on the recorded vectors — reported, not judged:
    every union member passes, the core property is in the union, and no property the cold baseline
    was PASSING has regressed (a regression is against the baseline, never against the other arms)."""
    if not union:
        return False
    if CORE_PROPERTY not in union:
        return False
    if any(arm_vec.get(p) is not True for p in union):
        return False
    return all(arm_vec.get(p) is not False for p in PROPERTIES if cold_vec.get(p) is True)


# -------------------------------------------------------------------------- the self-test ---

def _digest_store(root):
    out = {}
    for sub in ("counters", "trajectories", "recorder"):
        for p in sorted(glob.glob(os.path.join(root, sub, "*.json"))):
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = sha256_bytes(fh.read())
    led = os.path.join(root, "spend_ledger.jsonl")
    if os.path.exists(led):
        with open(led, "rb") as fh:
            out["spend_ledger.jsonl"] = sha256_bytes(fh.read())
    return out


def selftest():
    """PROVE the detectors FIRE, on a corrupted COPY in /tmp — never the live store. Five
    corruptions, one per class the audit exists to catch, plus the runner pin on the LIVE store."""
    live = os.path.abspath(EXP)
    before = _digest_store(live)
    notes: list[str] = []
    with tempfile.TemporaryDirectory(prefix="exp014_audit_selftest_") as tmp:
        for sub in ("counters", "trajectories", "recorder"):
            src = os.path.join(live, sub)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(tmp, sub))
        shutil.copy(os.path.join(live, "spend_ledger.jsonl"),
                    os.path.join(tmp, "spend_ledger.jsonl"))

        # (a) a stripped failure_mode on a PROPERTY FAIL — the issue-0001 class
        traj_paths = sorted(glob.glob(os.path.join(tmp, "trajectories", "*.json")))
        victim = None
        for p in traj_paths:
            j = json.load(open(p))
            if (j.get("record_014") or {}).get("failure_mode") == "PROPERTY":
                victim = p
                break
        if victim is None:
            notes.append("no PROPERTY-FAIL record found to corrupt")
        else:
            j = json.load(open(victim))
            j["record_014"]["failure_mode"] = None
            json.dump(j, open(victim, "w"), indent=1)

        # (b) a counter/ledger cost disagreement — the issue-0004 class
        cpaths = sorted(glob.glob(os.path.join(tmp, "counters", "*.json")))
        if cpaths:
            c = json.load(open(cpaths[0]))
            c["cost_usd"] = round((c.get("cost_usd") or 0) + 0.5, 6)
            json.dump(c, open(cpaths[0], "w"), indent=1)
        else:
            notes.append("no counter found to corrupt")

        # (c) a fresh replay reading pushed OUTSIDE a singleton recorded reading set — H-4e-prime
        other = None
        for p in traj_paths[1:]:
            j = json.load(open(p))
            r = j.get("record_014") or {}
            sets_ = r.get("recorded_reading_sets") or {}
            rv = r.get("replayed_vector") or {}
            for prop in sorted(sets_):
                rs = sets_[prop]
                if isinstance(rs, list) and len(rs) == 1 and prop in rv:
                    rv[prop] = not rs[0]
                    r["replayed_vector"] = rv
                    j["record_014"] = r
                    json.dump(j, open(p, "w"), indent=1)
                    other = p
                    break
            if other:
                break
        if other is None:
            notes.append("no singleton reading set found to push a replay outside of")

        # (d) the recorder's I-1 ceiling substituted with the workers' on one draw
        blobs = sorted(glob.glob(os.path.join(tmp, "recorder", "*.json")))
        if blobs:
            b = json.load(open(blobs[0]))
            b["output_ceiling_tokens"] = 4000
            json.dump(b, open(blobs[0], "w"), indent=1)
        else:
            notes.append("no recorder block found to corrupt")

        # (e) an announced recorder call whose closure line is deleted — the dropped-money class
        led_path = os.path.join(tmp, "spend_ledger.jsonl")
        dropped = False
        keep = []
        for line in open(led_path):
            if line.strip() and not dropped and json.loads(line).get("event") == "recorder_finished":
                dropped = True
                continue
            keep.append(line)
        with open(led_path, "w") as fh:
            fh.writelines(keep)
        if not dropped:
            notes.append("no recorder_finished line found to drop")

        # (f) the ITT fallback mislabelled: a null_dose draw's treatment arm claiming form 'R4'
        fallback = None
        for p in traj_paths:
            j = json.load(open(p))
            if j.get("arm") != "R4":
                continue
            ex = j.get("exp014") or {}
            rec_ = ex.get("recorder") if isinstance(ex.get("recorder"), dict) else {}
            if (rec_ or {}).get("dose") == "null_dose" and isinstance(ex.get("handed_record"), dict):
                ex["handed_record"]["form"] = "R4"
                j["exp014"] = ex
                json.dump(j, open(p, "w"), indent=1)
                fallback = p
                break
        if fallback is None:
            notes.append("no null_dose treatment record found to relabel")
        else:
            # (g) the same draw's handed hash pushed off the control's own block — the cross-arm
            # clause that catches a hand-over mislabelled in the other direction
            j = json.load(open(fallback))
            bogus = "sha256:" + "0" * 64
            j["exp014"]["handed_record"]["hash"] = bogus
            j["exp014"]["handed_record_hash"] = bogus
            json.dump(j, open(fallback, "w"), indent=1)

        global PROBLEMS, VOIDS
        PROBLEMS, VOIDS = [], []
        c_, t_, r_, l_ = collect(tmp)
        audit(c_, t_, r_, l_, verbose=False, pin_runner=False)
        fired = {
            "violations": len(PROBLEMS),
            "void": len(VOIDS),
            "h4e": sum(1 for p in PROBLEMS if "H-4e-prime" in p),
            "recorder_policy": sum(1 for p in PROBLEMS if "(I-1)" in p),
            "closure": sum(1 for p in PROBLEMS if "neither finished nor reconciled" in p),
            "counter_ledger": sum(1 for p in PROBLEMS if "ledger cost" in p),
            "handed_form": sum(1 for p in PROBLEMS if "handed form" in p),
            "itt_fallback": sum(1 for p in PROBLEMS if "ITT fallback" in p),
        }
        sample = list(PROBLEMS)

    after = _digest_store(live)
    changed = sorted(k for k in before if k in after and before[k] != after[k])
    added = sorted(k for k in after if k not in before)
    if changed:
        notes.append("the LIVE store changed CONTENT during the self-test — the instrument wrote "
                     "where it must not: " + ", ".join(changed))

    # the runner pin, on the LIVE store (read-only), the same equality the audit prints
    PROBLEMS = []
    try:
        c_, t_, r_, l_ = collect(live)
        _done, fsum_live, rsum_live = check_closure(l_, c_)
        if check_pins(fsum_live, rsum_live) is None:
            notes.append("the runner pin could not run")
    except Exception as e:  # noqa: BLE001 - a pin that cannot run must say so
        notes.append(f"the runner pin raised {e!r}")

    print(f"SELFTEST corruption: {fired['violations']} violation(s), {fired['void']} void(s) — "
          + ", ".join(f"{k}={v}" for k, v in sorted(fired.items()) if k not in
                      ("violations", "void")))
    for s in sample[:5]:
        print(f"    caught: {s[:180]}")
    if added:
        print(f"    (the live store gained {len(added)} file(s) while the self-test ran — that is "
              f"the driver's own work, not this instrument's: {added[:3]})")
    ok = (fired["violations"] >= 4 and fired["h4e"] >= 1 and fired["recorder_policy"] >= 1
          and fired["closure"] >= 1 and fired["counter_ledger"] >= 1
          and fired["handed_form"] >= 1 and fired["itt_fallback"] >= 1 and not notes)
    if not ok:
        notes.append("the detector did not fire on every corrupted class")
    print("SELFTEST: " + ("OK — every corrupted class is caught on the copy, no pre-existing live "
                          "file changed content, and the runner pin holds on the live store"
                          if ok else "PROBLEMS"))
    for n in notes:
        print(f"  ! {n}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(
        description="read-only cross-check of EXP-014's counters, trajectories, recorder store "
                    "and spend ledger")
    ap.add_argument("--quiet", action="store_true",
                    help="print only violations, voids and the exit code")
    ap.add_argument("--selftest", action="store_true",
                    help="prove every detector fires, on a corrupted COPY in /tmp")
    ap.add_argument("--root", default=EXP,
                    help="experiment directory to audit (default: this repo's EXP-014)")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    root = os.path.abspath(args.root)
    for required in (root, os.path.join(root, "counters"), os.path.join(root, "trajectories")):
        if not os.path.isdir(required):
            print(f"FATAL: {required} is missing", file=sys.stderr)
            return 3

    counters, trajs, recorder, ledger = collect(root)
    audit(counters, trajs, recorder, ledger, verbose=not args.quiet)
    if args.quiet:
        for p in PROBLEMS:
            print(f"! {p}")
        for v in VOIDS:
            print(f"~ {v}")
        print(f"violations={len(PROBLEMS)} voids={len(VOIDS)}")
    if PROBLEMS or VOIDS:
        print(f"AUDIT FAILED — {len(PROBLEMS)} coupling violation(s), {len(VOIDS)} void(s)")
        return 2
    print("AUDIT CLEAN — counters, trajectories, recorder store and ledger agree")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())