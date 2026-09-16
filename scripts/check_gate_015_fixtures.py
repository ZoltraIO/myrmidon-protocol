"""EXP-015 gate fixture verifier — pins every verdict branch BEFORE any live run.

Zero live calls, no lane key, no network. Imports the pre-registered gate, evaluates each fixture
with the gate's own `evaluate()`, and runs the same fixture through `main()` so the exit code (the
thing the lab reads) is pinned too — `main()` also verifies the seal, which exists from the freeze
tick onward.

Beyond the verdict/exit pins this suite enforces four structural properties the registration makes
load-bearing:

  * **a PASSING fixture for every blocking clause.** Every GRADUATE fixture must fail NO blocking
    H-4 clause AND fail no gate line at all — that is the satisfiability proof HYP-020 section 4
    Law 1 demands, and it is asserted here rather than asserted in prose;
  * **the three gating stages are really ordered, and E1 is really per cell.** The three INSTRUMENT
    fixtures (X at 11/15, Y at 11/15, and the compound X clears 12/15 + Y misses 11/15) must carry
    NO colony read at all — the record has no `hot` block — and their printed gate list must be
    EXACTLY the two A-0 lines and the two E1 lines. The E1-CLEARS-COLONY-UNRUN fixture must refuse
    a verdict rather than judge a record whose colony phase has not run;
  * **C-1 and C-2 can still FIRE, in both directions.** `clean_conversion` must equal
    `target_conversion` where nothing regressed and must be 0 where the mirror was spent (EXP-014's
    vacuous clause, results.md section 5 Finding 1); and the recorder naming the VIOLATED property
    must be a legitimate `uncoupled` dose that PASSES H-4h (EXP-014's H-4h got this wrong,
    results.md section 5 Finding 2), while a `dose` field contradicting section 3.2's text must
    fail H-4h alone;
  * **the seal, the template and the two live refusals are exercised on the real artifacts**, with
    the tamper test run against a /tmp copy so nothing on disk in the lab is touched.

Three gate defects this suite FOUND, and one contract it enforces on their repair: the first run of
this battery reported (D-1) `_require_draws` unwrapping the instance object one level short, so every
conforming record died with "draws keys must be draw numbers"; (D-2) the A-0 probe-vs-cold mismatch
path indexing `pr['logical']`, a probe field no probe record carries, so it raised KeyError instead
of a schema ValueError; and (D-3) `_check_draw` never running `_check_record` on the C1_field arm's
own record — the very arm the cell question gates on. The gate owner repaired all three, and each is
now an ASSERTION under "GATE REPAIRS": if a repair stops holding, `bad` increments and this suite
exits non-zero rather than narrating it.

COST: main() re-verifies the family's seal on every call (it re-hashes all 270 sealed files), and
this battery calls it once per fixture — 69 times. The first call is cold; expect a few minutes for
a full run. Every fixture's `_expected` block must also agree with this file's own map, so a
fixture cannot declare an expectation the verifier does not hold.

Usage: python3 scripts/check_gate_015_fixtures.py
Exit 0 = all fixtures match, 1 = a mismatch.
"""

import contextlib
import difflib
import hashlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-015"
FIXTURES = EXP / "fixtures"
TASKS = EXP / "tasks"
GENERATION_RECEIPT = EXP / "probes" / "family_generation_015.json"
NECESSITY_RECEIPT = EXP / "probes" / "family_necessity_015_2026-09-16.json"
IDEAL = "results_fixture_graduate_e3_2_x15_y15_ideal_corpus.json"

# --------------------------------------------------------------------------------------------
# EXPECTED: filename -> the verdict the registration requires (brief sections 5, 6.8).
# --------------------------------------------------------------------------------------------
EXPECTED = {
    # section 5.4 — the E3-2 cell-question boundary row of design/power_bars_015.txt, all of it
    "results_fixture_graduate_e3_2_x11_y8_adopt.json": "GRADUATE",
    "results_fixture_park_e3_2_x11_y7_inside_margin.json": "PARK",
    "results_fixture_park_e3_2_x11_y3_above_floor_below_margin.json": "PARK",
    "results_fixture_close_e3_2_x11_y2_refute.json": "CLOSE",
    "results_fixture_close_e3_2_x11_y0_refute_strongest.json": "CLOSE",
    "results_fixture_park_e3_2_x3_y0_not_separable.json": "PARK",
    "results_fixture_close_e3_2_x4_y0_refute_p0498.json": "CLOSE",
    "results_fixture_graduate_e3_2_x15_y15_ideal_corpus.json": "GRADUATE",
    "results_fixture_graduate_e3_2_x3_y15_adopt_not_onesided.json": "GRADUATE",
    # section 5.3 — E3-1 non-replication, which takes precedence over the contrast
    "results_fixture_close_e3_1_x0_y0_non_replication.json": "CLOSE",
    "results_fixture_close_e3_1_x0_y15_precedence.json": "CLOSE",
    "results_fixture_close_e3_1_x2_y0_non_replication.json": "CLOSE",
    # section 5.1 — E1 INSTRUMENT, per cell (the colony arms are never read)
    "results_fixture_graduate_e1_x12_of_15_at_bar.json": "GRADUATE",
    "results_fixture_graduate_e1_y12_of_15_at_bar.json": "GRADUATE",
    "results_fixture_instrument_e1_x11_of_15.json": "INSTRUMENT",
    "results_fixture_instrument_e1_y11_of_15.json": "INSTRUMENT",
    "results_fixture_instrument_e1_x12_y11_compound.json": "INSTRUMENT",
    # section 5.2 — E2 DELIVERY, the power floor and the delivered share
    "results_fixture_inconclusive_e2_denominator_4.json": "INCONCLUSIVE",
    "results_fixture_graduate_e2_denominator_exactly_5.json": "GRADUATE",
    "results_fixture_inconclusive_e2_below_bar.json": "INCONCLUSIVE",
    # section 6.1 — A-0 dual admission, once per cell
    "results_fixture_inconclusive_a0_shape_unmet_x.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_shape_unmet_y.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_collection_heavy_x.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_collection_heavy_y.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_all_pass_x.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_all_pass_y.json": "INCONCLUSIVE",
    # section 6.6 — H-4 is BLOCKING: the content bars hold, the discipline clause does not -> PARK
    "results_fixture_park_h4a_traces.json": "PARK",
    "results_fixture_park_h4b_unsupported.json": "PARK",
    "results_fixture_park_h4c_dup_round_out_of_geometry.json": "PARK",
    "results_fixture_park_h4d_recording_site.json": "PARK",
    "results_fixture_park_h4e_reading_outside_set.json": "PARK",
    "results_fixture_park_h4e_replay_exit_drift.json": "PARK",
    "results_fixture_park_h4f_worker_ceiling_drift.json": "PARK",
    "results_fixture_park_h4f_recorder_ceiling_drift.json": "PARK",
    "results_fixture_park_h4g_r4_extra_line.json": "PARK",
    "results_fixture_park_h4g_coupling_content_drift.json": "PARK",
    "results_fixture_park_h4h_recorder_not_invoked.json": "PARK",
    "results_fixture_park_h4h_visibility_wide.json": "PARK",
    "results_fixture_park_h4h_retry_after_parse.json": "PARK",
    "results_fixture_park_h4j_direction_inverted.json": "PARK",
    # section 6.4 — H-4u: the registered decoupled corpus must show one non-singleton union
    "results_fixture_inconclusive_h4u_singleton_unions.json": "INCONCLUSIVE",
    # section 3 C-1 — the clean-conversion clause, both directions
    "results_fixture_close_c1_clean_conversion_no_regression.json": "CLOSE",
    "results_fixture_graduate_c1_whack_a_mole_every_draw.json": "GRADUATE",
    # section 3.2 C-2 — one dose text, both directions
    "results_fixture_graduate_c2_dose_names_violated_property.json": "GRADUATE",
    "results_fixture_park_h4h_dose_contradicts_text.json": "PARK",
    # METHOD-004 section 2 — the two POSITIVE directions the kernel's catalogue requires
    "results_fixture_graduate_unemitted_itemised_claim.json": "GRADUATE",
    "results_fixture_graduate_h4e_readingset_member.json": "GRADUATE",
}

# --------------------------------------------------------------------------------------------
# CLAUSES: filename -> the EXACT tuple of gate lines that must fail (a 1-tuple means the fixture
# fails exactly the clause it is named for; () is required of every GRADUATE fixture).
# --------------------------------------------------------------------------------------------
CLAUSES = {
    "results_fixture_graduate_e3_2_x11_y8_adopt.json": (),
    "results_fixture_park_e3_2_x11_y7_inside_margin.json": ("E3-2",),
    "results_fixture_park_e3_2_x11_y3_above_floor_below_margin.json": ("E3-2",),
    "results_fixture_close_e3_2_x11_y2_refute.json": ("E3-2",),
    "results_fixture_close_e3_2_x11_y0_refute_strongest.json": ("E3-2",),
    "results_fixture_park_e3_2_x3_y0_not_separable.json": ("E3-2",),
    "results_fixture_close_e3_2_x4_y0_refute_p0498.json": ("E3-2",),
    "results_fixture_graduate_e3_2_x15_y15_ideal_corpus.json": (),
    "results_fixture_graduate_e3_2_x3_y15_adopt_not_onesided.json": (),
    "results_fixture_close_e3_1_x0_y0_non_replication.json": ("E3-1", "E3-2"),
    "results_fixture_close_e3_1_x0_y15_precedence.json": ("E3-1",),
    "results_fixture_close_e3_1_x2_y0_non_replication.json": ("E3-1", "E3-2"),
    "results_fixture_graduate_e1_x12_of_15_at_bar.json": (),
    "results_fixture_graduate_e1_y12_of_15_at_bar.json": (),
    "results_fixture_instrument_e1_x11_of_15.json": ("E1",),
    "results_fixture_instrument_e1_y11_of_15.json": ("E1",),
    "results_fixture_instrument_e1_x12_y11_compound.json": ("E1",),
    "results_fixture_inconclusive_e2_denominator_4.json": ("E2",),
    "results_fixture_graduate_e2_denominator_exactly_5.json": (),
    "results_fixture_inconclusive_e2_below_bar.json": ("E2",),
    "results_fixture_inconclusive_a0_shape_unmet_x.json": ("A-0",),
    "results_fixture_inconclusive_a0_shape_unmet_y.json": ("A-0",),
    "results_fixture_inconclusive_a0_collection_heavy_x.json": ("A-0",),
    "results_fixture_inconclusive_a0_collection_heavy_y.json": ("A-0",),
    "results_fixture_inconclusive_a0_all_pass_x.json": ("A-0",),
    "results_fixture_inconclusive_a0_all_pass_y.json": ("A-0",),
    "results_fixture_park_h4a_traces.json": ("H-4a",),
    "results_fixture_park_h4b_unsupported.json": ("H-4b",),
    "results_fixture_park_h4c_dup_round_out_of_geometry.json": ("H-4c'",),
    "results_fixture_park_h4d_recording_site.json": ("H-4d",),
    "results_fixture_park_h4e_reading_outside_set.json": ("H-4e'",),
    "results_fixture_park_h4e_replay_exit_drift.json": ("H-4e'",),
    "results_fixture_park_h4f_worker_ceiling_drift.json": ("H-4f",),
    "results_fixture_park_h4f_recorder_ceiling_drift.json": ("H-4f",),
    "results_fixture_park_h4g_r4_extra_line.json": ("H-4g",),
    "results_fixture_park_h4g_coupling_content_drift.json": ("H-4g",),
    "results_fixture_park_h4h_recorder_not_invoked.json": ("H-4h",),
    "results_fixture_park_h4h_visibility_wide.json": ("H-4h",),
    "results_fixture_park_h4h_retry_after_parse.json": ("H-4h",),
    "results_fixture_park_h4j_direction_inverted.json": ("H-4j",),
    "results_fixture_inconclusive_h4u_singleton_unions.json": ("H-4u",),
    "results_fixture_close_c1_clean_conversion_no_regression.json": ("E3-1", "E3-2"),
    "results_fixture_graduate_c1_whack_a_mole_every_draw.json": (),
    "results_fixture_graduate_c2_dose_names_violated_property.json": (),
    "results_fixture_park_h4h_dose_contradicts_text.json": ("H-4h",),
    "results_fixture_graduate_unemitted_itemised_claim.json": (),
    "results_fixture_graduate_h4e_readingset_member.json": (),
}

# Each of these must raise ValueError from evaluate() (schema error) and exit 3 from main().
ERRORS = {
    "results_fixture_error_declared_admitted_disagrees.json":
        "the declared admitted set disagrees with the probes",
    "results_fixture_error_mode_on_pass.json": "a failure_mode on a PASS run",
    "results_fixture_error_conversion_disagrees.json": "conversion disagrees with the vector",
    "results_fixture_error_missing_instance.json":
        "a sealed instance is missing from a cell's draw block",
    "results_fixture_error_r4_handed_hash_drift.json":
        "the R4 handed hash does not match the rung-4 block",
    "results_fixture_error_geometry_drift.json": "the harness geometry drifted (5 workers)",
    "results_fixture_error_worker_ceiling_drift.json":
        "the WORKERS' ceiling drifted in the harness block (HELD at 4000 by I-1)",
    "results_fixture_error_recorder_ceiling_drift.json":
        "the RECORDER's own ceiling drifted in the harness block",
    "results_fixture_error_sentinel_leak.json": "the 'Injected failure' sentinel leaked",
    "results_fixture_error_completion_tokens_null.json": "no per-call completion tokens",
    "results_fixture_error_unemitted_count_mismatch.json": "an UNEMITTED count with no evidence",
    "results_fixture_error_dup_round_length.json":
        "duplication_per_round does not match the round count",
    "results_fixture_error_dup_scalar_not_mean.json":
        "duplication is not the mean of its own per-round readings",
    "results_fixture_error_modal_not_in_reading_set.json":
        "the modal reading is not in its own recorded reading set",
    "results_fixture_error_reading_set_samples.json": "the offline sampling k drifted from 3",
    "results_fixture_error_null_dose_blocks_differ.json":
        "a null_dose draw was handed a block other than the rung-3 block (the ITT fallback)",
    "results_fixture_error_recorder_attempts_over_retry.json":
        "more recorder attempts than the declared one retry",
    "results_fixture_error_probe_disagrees.json":
        "the A-0 probe block disagrees with the draw's own cold record",
    "results_fixture_error_meta_cells_extra_instance.json":
        "meta.cells declares an instance the cells block does not carry",
    "results_fixture_error_rho_names_property_cold_passed.json":
        "the rho block names a property its cold source PASSED",
    "results_fixture_admission_e1_clears_colony_unrun.json":
        "E1 CLEARS but the colony read has not run — an admission check, not a verdict",
}

# The schema-error paths on which the gate once raised the WRONG exception class, or none at all.
# Both were repaired by the gate owner after this battery found them (see GATE REPAIRS below), so
# the map is now EMPTY on purpose: every error fixture must raise ValueError and exit 3, strictly.
# It is kept as a named place so a future deviation has to be declared here rather than tolerated.
DEFECT_DEVIATIONS = {}

# The fixtures whose verdict must be INSTRUMENT, and the exact gate lines they may print: the two
# A-0 lines and the two E1 lines, nothing else — the colony arms were never run and are not read.
INSTRUMENT_ONLY = {
    "results_fixture_instrument_e1_x11_of_15.json": ("A-0", "A-0", "E1", "E1"),
    "results_fixture_instrument_e1_y11_of_15.json": ("A-0", "A-0", "E1", "E1"),
    "results_fixture_instrument_e1_x12_y11_compound.json": ("A-0", "A-0", "E1", "E1"),
}


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_015",
                                                 EXP / "benchmark_gate_015.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_main(gate, path):
    """main() with the fixture path, stdout captured. Returns (exit_code, output)."""
    buf = io.StringIO()
    old = sys.argv
    sys.argv = ["benchmark_gate_015.py", str(path)]
    try:
        with contextlib.redirect_stdout(buf):
            rc = gate.main()
    finally:
        sys.argv = old
    return rc, buf.getvalue()


def clause_ids(gates):
    return tuple(gid.split()[0] for gid, _passed, _ in gates)


def failing_ids(gates):
    return tuple(gid.split()[0] for gid, passed, _ in gates if not passed)


def h4_failing(gates):
    return tuple(gid.split()[0] for gid, passed, _ in gates
                 if not passed and gid.startswith("H-4") and "(reported)" not in gid)


def content_summary(gate, res, props, core, mirror):
    """The endpoint of record, recomputed with the gate's own arithmetic, for the printout.

    A fixture whose record carries no colony read at all (an instrument stop, or the E1 contract's
    admission check) has no r_reg and no union denominator — and that is the point of it.
    """
    out = {}
    for cell in gate.CELLS:
        eps, parsed, no_hot = [], 0, 0
        for iid, inst in sorted(res["cells"][cell].items()):
            draw = inst["draws"]["1"]
            parsed += int(draw["recorder"]["parsed"] is True)
            if "hot" not in draw:
                no_hot += 1
                continue
            ep = gate.union_endpoint(draw, props, core)
            ep["label"], ep["draw"] = iid, draw
            eps.append(ep)
        row = {"parsed": parsed, "no_hot": no_hot, "draws": len(res["cells"][cell])}
        if no_hot:
            out[cell] = row
            continue
        count, denom, _ = gate.r_reg(eps, gate.FIELD, mirror)
        evaluable = [e for e in eps if e["evaluable"]]
        row.update({
            "r_reg": count, "comparable": denom, "denom": len(evaluable),
            "delivered": sum(1 for e in evaluable
                             if e["draw"]["recorder"]["parsed"] is True),
            "multi": sum(1 for e in evaluable if len(e["union"]) >= 2),
        })
        out[cell] = row
    return out


def check_6_7(gate, bad):
    """Brief section 6.7 — the cell is the only new variable, asserted over the SEALED tree.

    Read-only. For every matched pair x-NN / y-NN the set of differing file paths must be EXACTLY
    the registered cell-diff set (the generation receipt's `cell_diff_paths`, cross-checked against
    the necessity receipt's own `cell_diff`), and the assembled TASK.md must differ in ONE small
    contiguous hunk no larger than the receipt's `task_md_hunk_lines`.
    """
    gen = json.loads(GENERATION_RECEIPT.read_text())
    nec = json.loads(NECESSITY_RECEIPT.read_text())
    receipt = gen["cell_diff_paths"]
    problems = []
    for n in range(1, len(gate.SEALED_INSTANCES[gate.CELLS[0]]) + 1):
        key = f"{n:02d}"
        xdir = TASKS / gate.FAMILY / f"x-{key}"
        ydir = TASKS / gate.FAMILY / f"y-{key}"
        xs = {str(p.relative_to(xdir)) for p in xdir.rglob("*") if p.is_file()}
        ys = {str(p.relative_to(ydir)) for p in ydir.rglob("*") if p.is_file()}
        if xs != ys:
            problems.append(f"pair {key}: the two cells do not carry the same file set "
                            f"({sorted(xs ^ ys)})")
            continue
        diff = sorted(f for f in xs if (xdir / f).read_bytes() != (ydir / f).read_bytes())
        registered = sorted(receipt.get(key) or [])
        if diff != registered:
            problems.append(f"pair {key}: differing paths {diff} != the registered cell-diff set "
                            f"{registered}")
        if sorted((nec.get("pairs", {}).get(key) or {}).get("cell_diff") or []) != registered:
            problems.append(f"pair {key}: the necessity receipt's cell_diff disagrees with the "
                            "generation receipt's")
        a = (xdir / "TASK.md").read_text().splitlines()
        b = (ydir / "TASK.md").read_text().splitlines()
        ops = [op for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
               if op[0] != "equal"]
        hunk_budget = (nec.get("pairs", {}).get(key) or {}).get("task_md_hunk_lines")
        if len(ops) != 1:
            problems.append(f"pair {key}: TASK.md differs in {len(ops)} hunks, expected exactly 1")
            continue
        tag, i1, i2, j1, j2 = ops[0]
        changed = (i2 - i1) + (j2 - j1)
        if hunk_budget is None or changed > hunk_budget:
            problems.append(f"pair {key}: TASK.md's single hunk changes {changed} line(s) "
                            f"(budget {hunk_budget})")
    ok = not problems
    bad += 0 if ok else 1
    print(f"[{'ok' if ok else 'FAIL'}] brief 6.7 cell-is-the-only-variable fixture, over the SEALED "
          f"tree (read-only): {len(receipt)} matched pairs, each differing on exactly its "
          f"registered cell-diff set, TASK.md in one contiguous hunk <= the receipt's budget "
          f"{'ok' if ok else 'MISMATCH'}")
    for p in problems[:6]:
        print(f"         ! {p}")
    return bad


def c1_probes(gate, props, core, bad):
    """C-1: the clean-conversion clause FIRES in both directions (EXP-014 results.md Finding 1)."""
    def rows_for(name):
        res = json.loads((FIXTURES / name).read_text())
        _g, verdict, _n = gate.evaluate(res)
        rows = []
        for cell in gate.CELLS:
            for _iid, inst in sorted(res["cells"][cell].items()):
                draw = inst["draws"]["1"]
                base = draw["cold"][gate.COLD_ARM]["recorded_vector"]
                for arm in gate.HOT_ARMS:
                    rec = draw["hot"][arm]
                    rows.append((gate._derived_conversion(rec, core),
                                 gate._derived_clean(rec, base, core),
                                 gate.ladder(rec, base, core,
                                             union_satisfied=False)))
        return verdict, rows

    verdict, rows = rows_for("results_fixture_close_c1_clean_conversion_no_regression.json")
    clean_ok = all(tgt == cln == 1 and lab == "clean_conversion" for tgt, cln, lab in rows)
    bad += 0 if clean_ok else 1
    print(f"[{'ok' if clean_ok else 'FAIL'}] C-1 direction 1 (clean_conversion == "
          f"target_conversion): {len(rows)} arm-draws, every one target=1 clean=1 "
          f"label=clean_conversion -> {'ok' if clean_ok else 'MISMATCH'} (verdict {verdict})")

    verdict2, rows2 = rows_for("results_fixture_graduate_c1_whack_a_mole_every_draw.json")
    whack_ok = all(tgt == 1 and cln == 0 and lab == "whack_a_mole" for tgt, cln, lab in rows2)
    bad += 0 if whack_ok else 1
    print(f"[{'ok' if whack_ok else 'FAIL'}] C-1 direction 2 (whack_a_mole): {len(rows2)} "
          f"arm-draws, every one target=1 clean=0 label=whack_a_mole (a conversion that spent the "
          f"mirror cannot be counted clean) -> {'ok' if whack_ok else 'MISMATCH'} "
          f"(verdict {verdict2})")
    return bad


def c2_probes(gate, props, core, bad):
    """C-2: ONE dose text (section 3.2), and the violated property is `uncoupled`, not an error."""
    text_ok = (gate.dose_from_text(parsed=True, coupled_valid=True, coupled_is_violated=True,
                                   has_property_cold_failure=True) == "uncoupled"
               and gate.dose_from_text(parsed=True, coupled_valid=True, coupled_is_violated=False,
                                       has_property_cold_failure=True) == "coupled"
               and gate.dose_from_text(parsed=False, coupled_valid=True,
                                       coupled_is_violated=False,
                                       has_property_cold_failure=True) == "null_dose"
               and gate.dose_from_text(parsed=True, coupled_valid=False,
                                       coupled_is_violated=False,
                                       has_property_cold_failure=True) == "uncoupled")
    bad += 0 if text_ok else 1
    print(f"[{'ok' if text_ok else 'FAIL'}] C-2 dose_from_text is section 3.2's text: the violated "
          f"property -> uncoupled, another valid id -> coupled, no parse -> null_dose, no id -> "
          f"uncoupled {'ok' if text_ok else 'MISMATCH'}")

    res = json.loads((FIXTURES / "results_fixture_graduate_c2_dose_names_violated_property.json"
                      ).read_text())
    viol = []
    for cell in gate.CELLS:
        for iid, inst in sorted(res["cells"][cell].items()):
            draw = inst["draws"]["1"]
            viol.extend(gate.recorder_violations(draw, props, core))
            if (draw["recorder"]["dose"] != "uncoupled"
                    or draw["recorder"]["coupled_property"] != f"{gate.SPEC_REL}::{core}"):
                viol.append(f"{cell}.{iid}: not the registered record")
    ok = not viol
    bad += 0 if ok else 1
    print(f"[{'ok' if ok else 'FAIL'}] C-2 naming THE VIOLATED PROPERTY is a legitimate "
          f"`uncoupled` dose: recorder_violations() empty on all {2 * len(res['cells'][gate.CELLS[0]])}"
          f" draws {'ok' if ok else 'MISMATCH'}")

    res2 = json.loads((FIXTURES / "results_fixture_park_h4h_dose_contradicts_text.json").read_text())
    fired = [f"{cell}.{iid}" for cell in gate.CELLS
             for iid, inst in sorted(res2["cells"][cell].items())
             if any("section 3.2" in v
                    for v in gate.recorder_violations(inst["draws"]["1"], props, core))]
    ok2 = fired == [f"{gate.CELLS[0]}.{gate.SEALED_INSTANCES[gate.CELLS[0]][5]}"]
    bad += 0 if ok2 else 1
    print(f"[{'ok' if ok2 else 'FAIL'}] C-2 a `dose` field contradicting section 3.2's text fails "
          f"H-4h, and only there: {fired} {'ok' if ok2 else 'MISMATCH'}")
    return bad


def e1_flip_probe(gate, props, core, bad):
    """The E1 screen must FIRE: the fixture that clears at exactly 12/15 becomes INSTRUMENT when a
    single delivered draw is replaced by the ITT (null_dose) shape. In memory only; nothing on disk
    is touched."""
    res = json.loads((FIXTURES / "results_fixture_graduate_e1_x12_of_15_at_bar.json").read_text())
    donor = json.loads((FIXTURES / "results_fixture_instrument_e1_x11_of_15.json").read_text())
    null_rec = donor["cells"][gate.CELLS[0]][gate.SEALED_INSTANCES[gate.CELLS[0]][11]]["draws"]["1"]["recorder"]
    draw = res["cells"][gate.CELLS[0]][gate.SEALED_INSTANCES[gate.CELLS[0]][10]]["draws"]["1"]
    r3 = draw["rho"]["rung3_block"]
    draw["rho"]["rung4_block"] = r3
    draw["hot"][gate.TREATMENT]["handed_record_hash"] = "sha256:" + hashlib.sha256(
        r3.encode()).hexdigest()
    draw["recorder"] = json.loads(json.dumps(null_rec))
    try:
        gates, verdict, _n = gate.evaluate(res)
        ok = verdict == "INSTRUMENT" and failing_ids(gates) == ("E1",)
    except Exception as e:  # noqa: BLE001
        ok = False
        print(f"         (flip probe raised {type(e).__name__}: {e})")
    bad += 0 if ok else 1
    print(f"[{'ok' if ok else 'FAIL'}] E1 flip probe: the 12/15-clearing corpus driven to 11/15 "
          f"flips to INSTRUMENT with exactly the E1 line failing — the screen is not decorative "
          f"{'ok' if ok else 'MISMATCH'}")
    return bad


def observations(gate, props, core, bad):
    """Three gate defects this battery found on its first run, each REPAIRED by the gate owner and
    re-asserted LIVE here.

    They are the gate's own behaviour, not registration requirements — the gate belongs to the
    owner, not to this suite — but a repair that silently stops holding is worse than the defect,
    because it would be read as "it was never there". So each is an ASSERTION: if one regresses,
    `bad` increments and the battery exits non-zero.
    """
    print("\nGATE REPAIRS (found by this battery's first run, fixed by the gate owner after it, and "
          "re-asserted live — a regression FAILS this suite):")
    # D-1: _require_draws unwrapped the instance object one level short, so every conforming record
    # died with "draws keys must be draw numbers".
    res = json.loads((FIXTURES / IDEAL).read_text())
    problems = []
    gate._require_draws(res, res["cells"], gate.SEALED_INSTANCES, problems)
    d1_ok = not problems
    bad += 0 if d1_ok else 1
    print(f"  [{'ok' if d1_ok else 'FAIL'}] D-1 _require_draws unwraps the instance object "
          f"(`cells[cell][iid]['draws']`): "
          f"{'yes — 0 problems on a conforming record' if d1_ok else f'NO — {problems[:2]}'}")
    # D-2: the A-0 probe-vs-cold mismatch path indexed `pr['logical']`, a field no probe record
    # carries, so it raised KeyError instead of a schema ValueError.
    d2_cls = "a verdict"
    try:
        gate.evaluate(json.loads((FIXTURES / "results_fixture_error_probe_disagrees.json")
                                 .read_text()))
    except ValueError as e:
        d2_cls = f"ValueError ({str(e)[:70]}…)"
    except Exception as e:  # noqa: BLE001
        d2_cls = f"{type(e).__name__} — REGRESSED, wanted ValueError"
    d2_ok = d2_cls.startswith("ValueError")
    bad += 0 if d2_ok else 1
    print(f"  [{'ok' if d2_ok else 'FAIL'}] D-2 the A-0 probe-vs-cold mismatch path is a SCHEMA "
          f"error (exit 3) and names the cell/instance rather than an absent probe field: "
          f"{d2_cls}")
    # D-3: _check_draw ran _check_record for the cold arm, R3 and R4 but NOT for C1_field — the very
    # arm the cell question gates on. The same corruption must now be caught on BOTH arms.
    def _corrupt(arm):
        probe = json.loads((FIXTURES / IDEAL).read_text())
        rec = probe["cells"][gate.CELLS[0]][gate.SEALED_INSTANCES[gate.CELLS[0]][0]]["draws"]["1"]["hot"][arm]
        rec["conversion"] = 0            # a lie: the record's own vector passes the CORE
        rec["checker_state"] = "PASS"
        rec["checker_exit"] = 1          # a PASS with a non-zero exit
        try:
            gate.evaluate(probe)
            return "a verdict"
        except ValueError:
            return "ValueError"
        except Exception as e:  # noqa: BLE001
            return type(e).__name__

    field_reached, control_reached = _corrupt(gate.FIELD), _corrupt(gate.CONTROL)
    d3_ok = field_reached == "ValueError" and control_reached == "ValueError"
    bad += 0 if d3_ok else 1
    print(f"  [{'ok' if d3_ok else 'FAIL'}] D-3 the gating arm's own record is schema-checked like "
          f"any other (same one-line corruption, both arms): C1_field -> {field_reached}, "
          f"R3 -> {control_reached}")
    return bad


def main():
    gate = load_gate()
    props = list(gate.properties())
    core, mirror = gate.core_property(), gate.mirror_property()
    bad = 0

    print(f"gate: {EXP / 'benchmark_gate_015.py'}")
    print(f"gate sha256: {sha256_file(EXP / 'benchmark_gate_015.py')} "
          f"({len((EXP / 'benchmark_gate_015.py').read_text().splitlines())} lines)")
    print(f"gate properties ({len(props)}): {props}")
    print(f"core={core}\nmirror={mirror}")
    print(f"bars: REG_FLOOR={gate.REG_FLOOR} MARGIN_CELL={gate.MARGIN_CELL} ALPHA={gate.ALPHA} "
          f"DELIVERED_FLOOR={gate.DELIVERED_FLOOR} MIN_DENOM={gate.MIN_DENOM} N_CELL={gate.N_CELL}")
    print(f"ceilings: workers={gate.WORKER_CEILING} recorder={gate.RECORDER_CEILING}; "
          f"reading-set k={gate.READING_SET_K}; H-4c' bound={gate.DUPLICATION_ROUND_MAX}; "
          f"H-4u min cardinality={gate.NON_SINGLETON_MIN_CARD}")
    print(f"probe -> {gate.PROBE_MIN_PROPERTY}/5 PROPERTY + core in {gate.PROBE_MIN_CORE}/5, "
          f"per cell; cells={gate.CELLS}; arms cold={gate.COLD_ARM} hot={gate.HOT_ARMS}")
    print(f"harness: {gate.GEOMETRY} + {gate.HARNESS_CONSTANTS}")
    print(f"exit map: {gate.VERDICT_EXIT}")
    print(f"replay instrument present: {gate.diag_exp015 is not None}\n")

    on_disk = sorted(p.name for p in FIXTURES.glob("*.json"))
    declared = sorted(list(EXPECTED) + list(ERRORS))
    inv_ok = on_disk == declared
    bad += 0 if inv_ok else 1
    print(f"[{'ok' if inv_ok else 'FAIL'}] fixture inventory: {len(on_disk)} files = "
          f"{len(EXPECTED)} verdict fixtures + {len(ERRORS)} schema errors, no orphans, none "
          f"missing {'ok' if inv_ok else 'MISMATCH'}")
    for name in sorted(set(on_disk) ^ set(declared)):
        print(f"         ! not in the other list: {name}")

    # ---------------------------------------------------------------- verdict fixtures
    for name, expected in EXPECTED.items():
        res = json.loads((FIXTURES / name).read_text())
        try:
            gates, verdict, _notes = gate.evaluate(res)
        except Exception as e:  # noqa: BLE001 - a fixture that crashes the gate is a failure
            print(f"\n[FAIL] {name}: the gate raised {type(e).__name__}: {e}")
            bad += 1
            continue
        rc, out = run_main(gate, FIXTURES / name)
        want_rc = gate.VERDICT_EXIT[expected]
        ok = verdict == expected and rc == want_rc
        bad += 0 if ok else 1
        declared = res.get("_expected") or {}
        self_ok = declared.get("verdict") == expected and declared.get("exit") == want_rc
        bad += 0 if self_ok else 1
        summary = content_summary(gate, res, props, core, mirror)
        print(f"\n[{'ok' if ok else 'FAIL'}] {name}")
        print(f"         purpose: {(res.get('_purpose') or '')[:150]}")
        print(f"         verdict={verdict} exit={rc} (expected {expected}/{want_rc}) "
              f"— asserts verdict AND exit code {'ok' if ok else 'MISMATCH'}")
        print(f"         the fixture's own top-level _expected block agrees: "
              f"{'yes' if self_ok else 'NO'} ({declared.get('verdict')}/{declared.get('exit')})")

        failing = failing_ids(gates)
        clauses_ok = failing == CLAUSES[name]
        bad += 0 if clauses_ok else 1
        shown = "none" if not failing else ", ".join(failing)
        print(f"         failing gate lines: {shown} (registered: "
              f"{'none' if not CLAUSES[name] else ', '.join(CLAUSES[name])}) "
              f"{'ok' if clauses_ok else 'MISMATCH'}")
        print(f"         all {len(gates)} gate lines: "
              + " · ".join(f"{gid.split()[0]}{'' if passed else '=FAIL'}"
                            for gid, passed, _ in gates))

        if expected == "GRADUATE":
            # HYP-020 section 4 Law 1: every blocking clause must have a PASSING fixture, and the
            # GRADUATE fixtures are it. A GRADUATE fixture failing any blocking H-4 clause would
            # mean a clause with no satisfiable case.
            h4bad = h4_failing(gates)
            clean_pass = not failing
            bad += 0 if (not h4bad and clean_pass) else 1
            if not h4bad and clean_pass:
                verdict_line = ("yes — NO blocking H-4 clause failed, and no gate line failed at "
                                "all (the satisfiability proof)")
            else:
                verdict_line = (f"NO — H-4 failures {h4bad}, other failures {failing}")
            print(f"         blocking H-4 clauses all PASS on this fixture: {verdict_line}")
        if name in INSTRUMENT_ONLY:
            seen = clause_ids(gates)
            ok2 = seen == INSTRUMENT_ONLY[name]
            no_hot = all("hot" not in inst["draws"]["1"]
                         for cell in gate.CELLS for inst in res["cells"][cell].values())
            bad += 0 if (ok2 and no_hot) else 1
            print(f"         gating stages read: {seen} (expected exactly {INSTRUMENT_ONLY[name]}; "
                  f"the colony arms are NOT read) {'ok' if ok2 else 'MISMATCH'}; the fixture itself "
                  f"carries NO 'hot' block: {'yes' if no_hot else 'NO'}")
        for cell in gate.CELLS:
            s = summary[cell]
            if s.get("no_hot"):
                print(f"         {cell}: the colony read is ABSENT on {s['no_hot']}/{s['draws']} "
                      f"draws (no `hot` block at all) — recorder parsed {s['parsed']}/"
                      f"{s['draws']}; no r_reg and no union denominator exist to read")
            else:
                print(f"         {cell}: r_reg(C1_field, mirror) {s['r_reg']}/{s['comparable']} · "
                      f"union denominator {s['denom']}/15 · delivered {s['delivered']}/"
                      f"{s['denom']} · recorder parsed {s['parsed']}/15 · p_union_multi "
                      f"{s['multi']}")

    # ---------------------------------------------------------------- schema errors
    print("\n--- schema errors: exit 3, never a verdict -------------------------------------")
    for name, why in ERRORS.items():
        res = json.loads((FIXTURES / name).read_text())
        raised = None
        wrong = None
        try:
            gate.evaluate(res)
        except ValueError as e:
            raised = e
        except Exception as e:  # noqa: BLE001 - the wrong exception is a failure
            wrong = e
        rc, out = run_main(gate, FIXTURES / name)
        no_verdict = "VERDICT:" not in out
        if wrong is None:
            ok = raised is not None and rc == 3 and no_verdict
        else:
            ok = (name in DEFECT_DEVIATIONS and rc == 3 and no_verdict)
        bad += 0 if ok else 1
        detail = (str(raised)[:120] if raised
                  else (f"{type(wrong).__name__}: {wrong}" if wrong
                        else "the gate returned a verdict on an invalid record"))
        print(f"[{'ok' if ok else 'FAIL'}] {name}: exit={rc} (expected 3; {why}) — {detail}")
        if wrong is not None and name in DEFECT_DEVIATIONS:
            print(f"         GATE DEVIATION (reported, not pinned): {DEFECT_DEVIATIONS[name]}")
        elif wrong is not None:
            print(f"         raised {type(wrong).__name__}, wanted ValueError")

    # ---------------------------------------------------------------- the null template
    print("\n--- the null template and the seal ----------------------------------------------")
    rc, out = run_main(gate, EXP / "results.template_015.json")
    tmpl_ok = rc == 3 and "VERDICT:" not in out
    bad += 0 if tmpl_ok else 1
    print(f"[{'ok' if tmpl_ok else 'FAIL'}] results.template_015.json (all nulls): exit={rc} "
          f"(expected 3 — a template must never yield a verdict), no VERDICT line: "
          f"{'yes' if 'VERDICT:' not in out else 'NO'}")
    seal_lines = [ln for ln in out.splitlines() if ln.startswith("SEAL CHECK")]
    if not seal_lines:
        seal_lines = ["(none — the template stops at its own A-0 record, whose a0_probes is empty, "
                      "before the seal is ever read)"]
    print(f"  seal line from that run: {seal_lines[0]}")

    # ---------------------------------------------------------------- the tampered seal
    with tempfile.TemporaryDirectory() as td:
        tmp_tasks = Path(td) / "tasks"
        shutil.copytree(gate.TASKS, tmp_tasks)
        victim = tmp_tasks / gate.freeze_exp015.SNAPSHOTS[0] / "app" / "admit.py"
        blob = bytearray(victim.read_bytes())
        blob[0] ^= 0x01
        victim.write_bytes(bytes(blob))
        real_tasks, gate.TASKS = gate.TASKS, tmp_tasks
        try:
            rc, out = run_main(gate, FIXTURES / IDEAL)
        finally:
            gate.TASKS = real_tasks
    tamper_ok = rc == 3 and "TAMPERED" in out and "VERDICT" not in out
    bad += 0 if tamper_ok else 1
    print(f"[{'ok' if tamper_ok else 'FAIL'}] tampered seal (one flipped bit, /tmp copy): exit={rc} "
          f"(expected 3, TAMPERED, no verdict) {'ok' if tamper_ok else 'MISMATCH'}")

    # ------------------------------------------------ a LIVE record without the replay instrument
    live = json.loads((FIXTURES / IDEAL).read_text())
    for k in ("_fixture", "_purpose", "_expected", "_generator"):
        live.pop(k, None)
    live["meta"]["verification_mode"] = "live"
    real_diag, gate.diag_exp015 = gate.diag_exp015, None
    try:
        raised = None
        try:
            gate.evaluate(live, source_path=EXP / "results.json")
        except gate.Refusal as e:
            raised = e
        except ValueError as e:
            raised = e
    finally:
        gate.diag_exp015 = real_diag
    missing_ok = raised is not None and "diag_exp015" in str(raised)
    bad += 0 if missing_ok else 1
    print(f"[{'ok' if missing_ok else 'FAIL'}] live record without the replay instrument: "
          f"{'refused' if missing_ok else 'NOT refused'} — "
          f"{str(raised)[:100] if raised else 'the gate judged it anyway'}")

    # -------------------------- a LIVE replay refusal must PRINT the H-4 block BEFORE refusing
    class _StubDiag:
        @staticmethod
        def replay(traj, task_src):
            return {"replayed_exit": 1, "vector": {p: False for p in props},
                    "replayed_token": "F01-FAIL", "failure_mode": "PROPERTY",
                    "recorded_exit": 1, "recorded_token": "F01-FAIL",
                    "replay_agrees": False, "token_agrees": False}

    with tempfile.TemporaryDirectory() as td2:
        root = Path(td2) / "trajectories"
        root.mkdir()
        trajfile = root / "stub.json"
        trajfile.write_text(json.dumps({"stub": True}))
        digest = sha256_file(trajfile)
        live2 = json.loads((FIXTURES / IDEAL).read_text())
        for k in ("_fixture", "_purpose", "_expected", "_generator"):
            live2.pop(k, None)
        live2["meta"]["verification_mode"] = "live"
        live2["meta"]["trajectory_root"] = str(root)
        for cell in gate.CELLS:
            for inst in live2["cells"][cell].values():
                draw = inst["draws"]["1"]
                for arm in [gate.COLD_ARM, *gate.HOT_ARMS]:
                    rec = draw["cold"][gate.COLD_ARM] if arm == gate.COLD_ARM \
                        else draw["hot"][arm]
                    rec["traj"] = {"file": "stub.json", "sha256": digest}
        probe_path = Path(td2) / "live_probe.json"
        probe_path.write_text(json.dumps(live2))
        real_exp, gate.EXP = gate.EXP, Path(td2)
        real_diag, gate.diag_exp015 = gate.diag_exp015, _StubDiag
        try:
            rc, out = run_main(gate, probe_path)
        finally:
            gate.EXP = real_exp
            gate.diag_exp015 = real_diag
    refusal_ok = (rc == 3 and "REPLAY REFUSAL" in out and "H-4" in out
                  and out.index("H-4") < out.index("REPLAY REFUSAL") and "VERDICT:" not in out)
    bad += 0 if refusal_ok else 1
    print(f"[{'ok' if refusal_ok else 'FAIL'}] a replay refusal PRINTS the H-4 block BEFORE the "
          f"refusal: exit={rc}, H-4-before-refusal="
          f"{'yes' if refusal_ok else 'NO'}, no verdict="
          f"{'yes' if 'VERDICT:' not in out else 'NO'}")

    # ---------------------------------------------------------------- the two direction proofs
    bad = check_6_7(gate, bad)
    bad = c1_probes(gate, props, core, bad)
    bad = c2_probes(gate, props, core, bad)
    bad = e1_flip_probe(gate, props, core, bad)
    bad = observations(gate, props, core, bad)

    print(f"\ngate sha256 (re-checked after the run): "
          f"{sha256_file(EXP / 'benchmark_gate_015.py')}")
    print(f"\n{'ALL FIXTURES MATCH' if bad == 0 else f'{bad} FIXTURE(S) MISMATCHED'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
