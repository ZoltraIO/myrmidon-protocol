#!/usr/bin/env python3
"""EXP-014 — the PROVIDER-ERROR-ENVELOPE **landing rehearsal**. STAGED, $0.00, read-only on live files.

WHY THIS EXISTS

`scripts/provider_envelope_014.py` (2026-09-15 09:35 EDT) proved the *classifier*: an exception raised
inside the frozen `run_exp008.call_model` on a body-read line, with the key that line actually reads, is
the provider's own error envelope and NOT a local defect. What it deliberately did NOT do — because
`B1` was live and `LAB_RULES` §9 forbids editing an instrument under a live phase — is land it. The four
mechanical steps were written into that module's docstring and left unwired.

A docstring is not an instrument. This file rehearses the landing **before** it touches the live runner:

  * the two crash sites are **FOUND in the source**, per-indent, and counted — never remembered
    (this lab has twice paid for a pin typed from memory);
  * the patched text is applied to a **throwaway copy**, the edit is shown to change **exactly three
    lines**, and the resulting text is shown to **compile**;
  * the **patched condition text itself** — extracted from the copy, not retyped — is driven in both
    directions: it FIRES on the real envelope exception and does NOT fire on a local defect, an
    unlisted key, an unraised exception, or the runner's own `SystemExit` refusal;
  * the **live** condition text is driven the same way, so the rehearsal proves the repair is **not a
    no-op** (today the envelope leaves the pair OPEN; after the landing it settles it);
  * the **settlement path** (`close_transport_casualty`), which `provider_envelope_014.py` named as the
    one part it could not exercise, is driven end to end against a **throwaway ledger** — the arm pole
    and the recorder re-announcement pole — with the negative direction proven: a LOCAL defect still
    leaves its pair OPEN and `unreconciled_block()` still refuses the next live run.

THE FINDING THIS REHEARSAL PRODUCED (not a formality — it changes the landing from 2 steps to 3)

`run_exp014.py` line 1668: `DRY_INSTRUMENTS = ("run_exp014.py", "diag_exp014.py")`. That tuple is the
pin `require_dry_ok()` reads: a dry receipt older than ANY of those files is refused
("a receipt older than an edit certifies a path that would not run"). After the landing, the code that
decides whether a paid attempt's pair is settled no longer lives in either pinned file — it lives in
`provider_envelope_014.py`. Edited there, the classifier would change and the receipt would still read
OK. That is the closed-list defect this lab keeps meeting, in a third coat: **a pin that does not cover
a file in the paid path**. So the clean-window landing is a THREE-file event:

  1. `run_exp014.py`: `import provider_envelope_014 as PE` beside the other imports;
  2. `run_exp014.py`: `or PE.provider_casualty(exc)` at BOTH crash sites (recorder loop, arm loop);
  3. `run_exp014.py`: `DRY_INSTRUMENTS` gains `"provider_envelope_014.py"` — otherwise the pin that
     exists to catch exactly this class of edit cannot see the edit.

WHAT THIS FILE IS NOT

No live call, no network, no key read, no ledger line, no trajectory, no recorder-store write, no edit
to any live file, no bar/threshold/endpoint/arm/N/geometry/model/timeout/budget/seal change. It writes
two receipts of its own (`probes/envelope_landing_014_2026-09-15.{json,log}`) and nothing else, and it
proves that by watching every `Path.write_text` in this process while the worlds run.

Usage:  python3 scripts/envelope_landing_014.py [--stdout]
"""

from __future__ import annotations

import difflib
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
SCRIPTS = LAB / "scripts"
EXP = LAB / "experiments" / "EXP-014"
PROBES = EXP / "probes"
STAMP = "2026-09-15"
RUNNER = SCRIPTS / "run_exp014.py"
CLASSIFIER = "provider_envelope_014.py"

RECEIPT_JSON = PROBES / f"envelope_landing_014_{STAMP}.json"
RECEIPT_LOG = PROBES / f"envelope_landing_014_{STAMP}.log"

PREDICATE = "if transport_casualty(exc):"
PREDICATE_WIRED = "if transport_casualty(exc) or PE.provider_casualty(exc):"
IMPORT_LINE = "import provider_envelope_014 as PE  # noqa: E402  the provider-error-envelope casualty class"
ANCHOR = "import diag_exp014 as D"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _pairs(lines):
    """`{indent: count}` for the exact predicate line, so a wrong indentation cannot hide."""
    out: dict[int, int] = {}
    for ln in lines:
        if ln.strip() == PREDICATE:
            out[len(ln) - len(ln.lstrip())] = out.get(len(ln) - len(ln.lstrip()), 0) + 1
    return out


def _conditions(text: str, want: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.strip() == want]


def _fires(cond_line: str, exc, X, PE) -> bool:
    """Drive the EXACT condition text (from a file) with `exc` bound. No rewrite, no retyping."""
    ns = {"transport_casualty": X.transport_casualty, "PE": PE, "exc": exc, "FIRED": []}
    body = cond_line.strip() + "\n    FIRED.append(True)\n"
    exec(compile(body, "<condition-under-test>", "exec"), ns)      # noqa: S102
    return bool(ns["FIRED"])


def _raises(fn) -> str | None:
    try:
        fn()
    except BaseException as exc:            # noqa: BLE001 — we are classifying the refusal
        return f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}"
    return None


def main() -> int:
    problems: list[str] = []
    worlds: list[dict] = []

    def world(name: str, ok: bool, detail: str) -> bool:
        worlds.append({"world": name, "ok": bool(ok), "detail": detail})
        if not ok:
            problems.append(f"{name}: {detail}")
        return ok

    # ---- the write-watch goes on FIRST, so the imports are inside the watched window too --------
    writes_during_worlds: list[str] = []
    _real_write_text = Path.write_text

    def _watched_write_text(self, *a, **kw):
        writes_during_worlds.append(str(self))
        return _real_write_text(self, *a, **kw)

    Path.write_text = _watched_write_text

    # ---- pre-hashes: what must be byte-identical when this process exits -----------------------
    live_ledger = EXP / "spend_ledger.jsonl"
    rec_dir = EXP / "recorder"
    ctr_dir = EXP / "counters"
    pre = {
        "runner": sha256_file(RUNNER),
        "ledger": sha256_file(live_ledger) if live_ledger.exists() else None,
        "recorder_store": sorted((p.name, sha256_file(p)) for p in rec_dir.glob("*.json")),
        "counters": len(list(ctr_dir.glob("*.json"))),
    }

    try:
        import run_exp014 as X                                # read-only: the live runner
        import provider_envelope_014 as PE                    # read-only: the staged classifier

        live_src = RUNNER.read_text()
        live_bound_arm = X.casualty_bound("arm")              # pure read of the LIVE ledger

        # ------------------------------------------------------------------ 1. the crash sites
        live_lines = live_src.splitlines()
        census = _pairs(live_lines)
        world("derivation: the two crash sites are FOUND in the live source, per-indent, and counted",
              len(_conditions(live_src, PREDICATE)) == 2 and census == {12: 1, 8: 1},
              f"{len(_conditions(live_src, PREDICATE))} site(s), indent census {census} "
              "(12 = the recorder loop, 8 = the arm loop) — not a 1-indent assumption, which would "
              "have found 1 site and silently left the other crash site uncovered")

        # ------------------------------------------------------------------ 2. unwired, and the pin
        world("the live runner is UNWIRED: the classifier is not imported and never called",
              "provider_envelope_014" not in live_src and "PE.provider_casualty" not in live_src,
              "no `provider_envelope_014` import and no `PE.` call anywhere in run_exp014.py")
        pin = tuple(X.DRY_INSTRUMENTS)
        world("PIN GAP (found here, not at the boundary): the dry receipt's pin does not cover the "
              "classifier the landing puts in the paid path",
              pin == ("run_exp014.py", "diag_exp014.py") and CLASSIFIER not in pin,
              f"DRY_INSTRUMENTS = {pin} (line 1668) — after the landing the settle decision lives in "
              f"{CLASSIFIER}, which no pin watches, so an edit there would leave the receipt reading "
              "OK while certifying a path that would not run. The landing is a THREE-file event.")
        world("the import the patch inserts will RESOLVE (the classifier exists in scripts/)",
              (SCRIPTS / CLASSIFIER).exists() and ANCHOR in live_src,
              f"scripts/{CLASSIFIER} exists and the anchor line `{ANCHOR}` is present")

        # ------------------------------------------------------------------ 3. the patch, applied to a copy
        anchor_idx = next(i for i, ln in enumerate(live_lines) if ln.startswith(ANCHOR))
        patched_lines: list[str] = []
        edits: list[dict] = []
        for i, ln in enumerate(live_lines):
            if ln.strip() == PREDICATE:
                new = ln.replace(PREDICATE, PREDICATE_WIRED)
                edits.append({"file": RUNNER.name, "line": i + 1, "kind": "crash-site predicate",
                              "old": ln, "new": new})
                patched_lines.append(new)
            else:
                patched_lines.append(ln)
        patched_lines.insert(anchor_idx + 1, IMPORT_LINE)
        edits.append({"file": RUNNER.name, "line": anchor_idx + 2, "kind": "import",
                      "old": None, "new": IMPORT_LINE})
        patched_src = "\n".join(patched_lines) + ("\n" if live_src.endswith("\n") else "")

        sm = difflib.SequenceMatcher(None, live_lines, patched_lines, autojunk=False)
        ops = [op for op in sm.get_opcodes() if op[0] != "equal"]
        removed = sum(op[2] - op[1] for op in ops)
        inserted = sum(op[4] - op[3] for op in ops)
        touched = [op for op in ops if op[0] in ("replace", "insert")]
        world("patch: the landing touches EXACTLY three lines — two replaced, one added",
              removed == 2 and inserted == 3 and len(touched) == 3 and len(edits) == 3,
              f"opcodes (non-equal) {ops}: {removed} line(s) removed, {inserted} added — the two "
              f"predicates are REPLACED and the import is ADDED, and nothing else in a 5,300-line "
              "runner moves")
        world("patch: the wired predicate appears exactly TWICE and the import exactly ONCE",
              patched_src.count(PREDICATE_WIRED) == 2 and patched_src.count(IMPORT_LINE) == 1
              and PREDICATE not in patched_src,
              f"{patched_src.count(PREDICATE_WIRED)} wired predicate(s), "
              f"{patched_src.count(IMPORT_LINE)} import(s), no un-wired predicate left")

        tmp = Path(tempfile.mkdtemp(prefix="exp014_envelope_landing_"))
        copy = tmp / "run_exp014.py"
        _real_write_text(copy, patched_src)      # the throwaway copy is NOT a watched write
        world("patch: the patched copy is byte-different from the live file and COMPILES",
              copy.read_bytes() != RUNNER.read_bytes()
              and sha256_text(patched_src) != sha256_text(live_src)
              and _compiles(patched_src, copy),
              f"copy {copy} differs from the live runner; `compile()` accepted the patched source "
              f"(syntax only — the copy is NOT imported, so no path or seal resolution is claimed)")

        # ------------------------------------------------------------------ 4. the live event, twice over
        envelope = json.dumps({"error": {"message": "rate limited", "code": 429}}).encode()
        _res, env_kexc, seen = PE._call_with_body(envelope, max_tokens=4000)
        world("the live event reproduced: a body with no `choices` raises KeyError inside the frozen "
              "call site, and it is the request the runner really sends",
              isinstance(env_kexc, KeyError) and env_kexc.args == ("choices",) and bool(seen)
              and seen[0]["url"] == X.R.OPENROUTER_URL and seen[0]["timeout"] == 300,
              f"{type(env_kexc).__name__}{env_kexc.args} from a canned body on the frozen URL, no "
              "socket opened and no key read")

        _res2, env_texc, _seen2 = PE._call_with_body(b"[{\"error\": \"not an object\"}]", max_tokens=6000)
        live_conds = _conditions(live_src, PREDICATE)
        wired_conds = _conditions(patched_src, PREDICATE_WIRED)
        world("patched text, FIRING direction: both crash sites FIRE on the KeyError envelope and on "
              "the TypeError envelope",
              len(wired_conds) == 2 and all(_fires(c, env_kexc, X, PE) for c in wired_conds)
              and _fires(wired_conds[0], env_texc, X, PE),
              f"{len(wired_conds)} extracted patched condition(s), each driven with the real "
              f"exception object: KeyError('choices') fires, TypeError({env_texc}) fires")

        # ------------------------------------------------------------------ 5. the poles that must not fire
        try:
            {"a": 1}["choices"]                       # same class, same key, raised in THIS frame
        except KeyError as _e1:
            local_choices = _e1                       # `as` is unbound after the block; keep it
        try:
            raise KeyError("payload_text")
        except KeyError as _e2:
            local_other = _e2
        never_raised = KeyError("choices")
        refusal = _make_systemexit()
        poles = [
            ("a LOCAL KeyError('choices') raised outside the frozen call site", local_choices, False),
            ("an unlisted key raised locally (KeyError('payload_text'))", local_other, False),
            ("an UNRAISED KeyError('choices') — no traceback can open a pair", never_raised, False),
            ("the runner's OWN SystemExit refusal", refusal, False),
        ]
        world("patched text, QUIET direction: no pole fires — a local defect can never settle a pair",
              all(_fires(wired_conds[0], exc, X, PE) is want for _n, exc, want in poles)
              and all(PE.provider_casualty(exc) is want for _n, exc, want in poles),
              "; ".join(f"{n} -> {_fires(wired_conds[0], exc, X, PE)}" for n, exc, _w in poles))

        world("the LIVE text does NOT cover the envelope — the repair is not a no-op",
              all(_fires(c, env_kexc, X, PE) is False for c in live_conds)
              and X.transport_casualty(env_kexc) is False,
              "today both crash sites read False for the real envelope exception, which is the live "
              "defect R3 draw 4 and R3 draw 13 each paid a hand-priced settlement for")

        # ------------------------------------------------------------------ 6. the settlement, end to end
        throwaway = tmp / "throwaway_ledger.jsonl"
        with X.offline_ledger(throwaway):
            # a synthetic book with one closed unit per role, so both derived bounds are non-trivial
            X._ledger_append({"event": "attempt_finished", "arm": "C1_field", "draw": 3,
                              "attempt": 1, "cost_usd": 0.016240})
            X._ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": 3,
                              "attempt": 1, "cost_usd": 0.001570})

            # (a) the arm pole — the shape of R3 draw 4 / draw 13
            X._ledger_append({"event": "attempt_started", "arm": "R3", "draw": 13, "attempt": 1})
            refused_before = _raises(X.unreconciled_block)
            fired = _fires(wired_conds[-1], env_kexc, X, PE)
            if fired:
                X.close_transport_casualty("attempt_finished", "R3", 13, 1, 0.0, env_kexc)
            after = _raises(X.unreconciled_block)
            _rec, _recn, open_after, _d = X.ledger_totals()
            closed = X.spend_ledger()[-1]
            world("settlement (arm pole): the envelope CLOSES its own announced pair at the derived "
                  "bound, and the guard stops refusing",
                  bool(refused_before) and fired and after is None and not open_after
                  and closed.get("casualty") is True
                  and closed.get("cost_usd") == round(0.0 + 2.0 * 0.016240, 6)
                  and closed.get("arm") == "R3" and closed.get("draw") == 13,
                  f"before: {refused_before}; settle fired={fired}; after: {after}; the pair closed at "
                  f"${closed.get('cost_usd')} = partial ${closed.get('partial_usd')} + bound "
                  f"${closed.get('bound_usd')} ({closed.get('bound_basis')}) — the identical rule and "
                  f"the identical number the operator applied by hand twice (live bound ${live_bound_arm[0]})")

            # (b) the recorder re-announcement pole — attempt 2 is its OWN pair (the 07:47Z hole)
            X._ledger_append({"event": "recorder_started", "arm": "recorder", "draw": 14, "attempt": 2})
            fired_r = _fires(wired_conds[0], env_kexc, X, PE)
            if fired_r:
                X.close_transport_casualty("recorder_finished", "recorder", 14, 2, 0.0005, env_kexc)
            _rec, _recn, open_r, _d = X.ledger_totals()
            world("settlement (recorder re-announcement pole): attempt 2 settles as its OWN pair at "
                  "the recorder's own derived bound",
                  fired_r and not open_r and X.spend_ledger()[-1].get("bound_usd") == round(2.0 * 0.001570, 6),
                  f"bound ${X.spend_ledger()[-1].get('bound_usd')} = 2x the largest closed recorder "
                  "unit in this book — the ordinal is carried, so the second call cannot hide inside "
                  "the first one's already-closed key")

            # (c) the negative direction: a LOCAL defect leaves the pair OPEN and the guard refuses
            X._ledger_append({"event": "attempt_started", "arm": "R3", "draw": 14, "attempt": 1})
            world("negative direction: a LOCAL defect is NOT settled and the guard STILL refuses the "
                  "next live run — the discipline is untouched",
                  _fires(wired_conds[-1], local_choices, X, PE) is False
                  and bool(_raises(X.unreconciled_block)),
                  f"a local KeyError('choices') reads "
                  f"{_fires(wired_conds[-1], local_choices, X, PE)} through the wired predicate, no "
                  "settlement ran, and unreconciled_block() still raises REFUSING a live run")

        world("the ledger redirection did not leak (the live book was never the write target)",
              X.SPEND_LEDGER == live_ledger,
              f"SPEND_LEDGER restored to {X.SPEND_LEDGER}")

        # ------------------------------------------------------------------ 7. the live store is untouched
        post = {
            "runner": sha256_file(RUNNER),
            "ledger": sha256_file(live_ledger) if live_ledger.exists() else None,
            "recorder_store": sorted((p.name, sha256_file(p)) for p in rec_dir.glob("*.json")),
            "counters": len(list(ctr_dir.glob("*.json"))),
        }
        world("discipline: this rehearsal wrote NOTHING to the live tree (hashes before == after)",
              pre == post,
              f"run_exp014.py, spend_ledger.jsonl, {len(pre['recorder_store'])} recorder blocks and "
              f"{pre['counters']} counters all byte-identical; the live dry-receipt pin is unchanged, "
              "so B1's next paid run is not disturbed")

    finally:
        Path.write_text = _real_write_text

    world("discipline: no file was written by this process while the worlds ran",
          writes_during_worlds == [],
          f"Path.write_text calls during the worlds: {writes_during_worlds} (the receipts are the "
          "only writes this script makes, and they happen after this check)")

    payload = {
        "experiment": "EXP-014", "at": STAMP, "instrument": "scripts/envelope_landing_014.py",
        "kind": "landing rehearsal + settlement world (NOT a landing; the live runner is untouched)",
        "staged_for": "the B1 boundary (LAB_RULES 9: no instrument edit under a live phase)",
        "cost_usd": 0.0, "network": False, "key_read": False, "live_calls": 0,
        "finding": {
            "what": "the dry-receipt pin (DRY_INSTRUMENTS) does not cover the file the landing puts "
                    "in the paid path",
            "evidence": f"run_exp014.py:1668 DRY_INSTRUMENTS = {list(pin)}; the settle decision moves "
                        f"to {CLASSIFIER}",
            "consequence": "an edit to the classifier would change paid-run behaviour while the "
                           "receipt still reads OK — the guard's own stated defect",
            "landing_steps": 3,
        },
        "landing_patch": {
            "file": f"scripts/{RUNNER.name}",
            "edits": edits,
            "pin_edit": {"file": f"scripts/{RUNNER.name}", "line": 1668,
                         "kind": "dry-instrument pin",
                         "old": 'DRY_INSTRUMENTS = ("run_exp014.py", "diag_exp014.py")',
                         "new": 'DRY_INSTRUMENTS = ("run_exp014.py", "diag_exp014.py", '
                                '"provider_envelope_014.py")'},
        },
        "live_bound_arm_usd": live_bound_arm[0],
        "not_exercised_here": (
            "the --dry step-7 rows (they are edits to the live runner, and the two directions they "
            "assert are exactly the two directions driven above); the Scientific Kernel re-run and the "
            "conformance.json extension for the widened TRANSPORT_OR_TIMEOUT_CASUALTY instance (a "
            "manifest edit, deferred with its written reason to the clean window so a mid-phase receipt "
            "change cannot turn a PROVEN certificate into a MISMATCH under B1); and the live crash path "
            "itself, which cannot be exercised without a paid call."),
        "worlds": worlds, "problems": problems,
        "worlds_total": len(worlds), "worlds_passed": sum(1 for w in worlds if w["ok"]),
        "writes_during_worlds": writes_during_worlds,
    }
    RECEIPT_JSON.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    lines = [f"envelope-landing rehearsal ({len(worlds)} worlds) — ${0.0:.2f}, no network, no key",
             f"cost ${payload['cost_usd']:.2f}   live calls {payload['live_calls']}   "
             f"worlds passed {payload['worlds_passed']}/{payload['worlds_total']}",
             f"FINDING: {payload['finding']['what']} — {payload['finding']['consequence']}"]
    for w in worlds:
        lines.append(f"  {'PASS' if w['ok'] else 'FAIL'}  {w['world']}\n         |  {w['detail']}")
    lines.append(f"problems: {problems if problems else 'none'}")
    RECEIPT_LOG.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if problems else 0


def _compiles(src: str, path: Path) -> bool:
    try:
        compile(src, str(path), "exec")
        return True
    except SyntaxError:
        return False


def _make_systemexit() -> BaseException:
    try:
        raise SystemExit("REFUSING to record: no completion tokens")
    except SystemExit as exc:
        return exc


if __name__ == "__main__":
    sys.exit(main())
