#!/usr/bin/env python3
"""EXP-014 — the DRIVER ABORT-POLICY rehearsal. STAGED, $0.00, read-only on live files.

WHY THIS EXISTS

The crash-site settlement is landed and a live provider transport death has already used it once
(`R4` draw 2, 19:07:51Z, closed at $0.041004 — see `probes/live_casualty_014.json`). What has never
been exercised is the other half of that story: the DRIVER's response to a no-record. Today
`drive_exp014.py` counts EVERY no-record as a failure, and a second consecutive one aborts the phase
(`fails >= 2` -> `return 3`). So a phase can be stopped by two PROVIDER deaths that were each priced
correctly at the crash site, which is exactly the event the landing exists to distinguish from a
broken lab. The tick that named this wrote it into the journal: *"the driver counts a SETTLED
CASUALTY as a failure ... the driver's abort policy currently has no fixture or receipt at all, so
such a change should arrive with one."*

This file is that receipt. It rehearses the change **before** it touches the live driver, which
`LAB_RULES` §9 forbids under a live phase (`b2`, driver pid 86932, is running right now):

  * the no-record branch is **FOUND in the live source**, per-indent, and counted — never remembered
    (this lab has paid twice for a pin typed from memory);
  * the guard is applied to a **throwaway copy**, the edit is shown to be a pure INSERTION, shown to
    sit IMMEDIATELY before the counting line, and shown to **compile**;
  * the **live branch text** and the **patched branch text** — both extracted from files, never
    retyped — are driven through the SAME tiny harness, wrapped so the real `continue` / `return 3`
    statements behave as they do inside `drive()`;
  * the classifier the guard reads is driven against a **world book written by the runner's OWN
    settlement path** (`X.close_transport_casualty`, `X._ledger_append`, `X.reconcile_spend`, inside
    `X.offline_ledger`) — the predicate is exercised on the runner's own bytes, not hand-typed JSON;
  * the negative poles are named and driven: an OPEN pair, a non-casualty closure, a hand
    `reconciled` closure, a casualty on ANOTHER draw, a recorder-role death on the same draw, and a
    casualty belonging to a SUPERSEDED attempt ordinal.

THE DEFECT, MEASURED. With the live branch, one settled casualty pushes `fails` to 1 and a second
settled casualty aborts the phase — two priced provider deaths stop a phase that was never broken.
With the patched branch the same two events leave `fails` at 0 and the phase keeps going, while a
no-record that left its pair OPEN still aborts at 2 and every `HARD_STOP` marker still aborts
immediately. A repair that widened the net instead would show up here as an aborted phase reading 0.

THE ONE DESIGN DECISION THIS FILE IS BUYING, STATED SO A READER CAN DISAGREE. A pair closed by a
hand `reconciled` line is **NOT** counted as a settled casualty, even though the money was priced.
Reason: reconciliation happens BETWEEN drives by an operator; meeting one mid-drive means the book
moved underneath the phase, which is a reason to look, not to keep walking. The conservative
direction here is to keep counting it as a failure — the same direction the runner's own classifier
takes for a local defect (W8 in `scripts/casualty_fixture_014.py`).

MONKEYPATCH NOTE (the W7 lesson, applied on purpose). The write-watch installs a wrapper on the
MODULE ATTRIBUTE `run_exp014._ledger_append` and then calls a pristine reference captured at import
time (`_FROZEN_APPEND`). A helper that re-resolved the module attribute would re-enter the wrapper
and recurse — the exact trap the W7 fixture fell into when it patched `run_exp008.call_model`.

WHAT THIS FILE IS NOT

No live call, no network, no key read, no live ledger line, no trajectory, no recorder-store write,
no edit to any live file, no bar/threshold/endpoint/arm/N/geometry/model/timeout/budget/seal change.
It writes two receipts of its own (`probes/driver_abort_policy_014_2026-09-15.{json,log}`) and
nothing else, and it proves that four ways: a watch on every `Path.write_text` while the worlds run;
a watch on every ledger append's TARGET PATH; hashes of the live driver, runner, ledger, recorder
store and counter count, before and after; and the runner's own stdout, captured so a reader can see
which settlement path actually wrote each line.

Exit 0 = every world passed; 1 = a world failed (a finding — read the receipt).

Usage:  python3 scripts/rehearse_driver_abort_014.py
"""

from __future__ import annotations

import contextlib
import difflib
import hashlib
import io
import json
import sys
import tempfile
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
SCRIPTS = LAB / "scripts"
EXP = LAB / "experiments" / "EXP-014"
PROBES = EXP / "probes"
STAMP = "2026-09-15"
DRIVER = SCRIPTS / "drive_exp014.py"
RUNNER = SCRIPTS / "run_exp014.py"

RECEIPT_JSON = PROBES / f"driver_abort_policy_014_{STAMP}.json"
RECEIPT_LOG = PROBES / f"driver_abort_policy_014_{STAMP}.log"

sys.path.insert(0, str(SCRIPTS))

# The three source anchors, as they are written in `drive_exp014.py`. The rehearsal ASSERTS each is
# found exactly once at the expected indent before it uses any of them.
FAILS_LINE = "fails += 1"
ABORT_COND = "if any(s in err for s in HARD_STOP) or fails >= 2:"
BRANCH_END = "i += 1"
INDENT = 8

# The proposed module-level helper. Identical in kind to the runner's own readers: it takes the
# ledger's own bytes through the runner's own `ledger_key`, so a match cannot drift onto another
# draw, another attempt ordinal or another role.
GUARD_HELPER_SRC = '''def settled_casualty_state(arm, draw, ledger=None):
    """Did this no-record draw's announced pair close with `casualty: True`? Read-only, $0.00.

    The runner settles a provider transport death AT THE CRASH SITE and stamps `casualty: True` on
    the closure. When that closure belongs to THIS draw's LAST announced pair, the draw produced no
    record because the provider's transport died and the loss was already priced -- not because the
    lab is broken. The identity is the runner's own `ledger_key` (arm, draw, attempt, role), so a
    recorder death cannot settle an arm draw and a casualty on a superseded attempt ordinal cannot
    hide the attempt that is actually unaccounted for.
    """
    lines = X.spend_ledger() if ledger is None else ledger
    ann = None
    for e in lines:
        if (e.get("arm") == arm and int(e.get("draw") or 0) == int(draw)
                and e.get("event") in ("attempt_started", "recorder_started")):
            ann = e
    if ann is None:
        return False, "no announcement in the ledger for this draw"
    key = X.ledger_key(ann)
    for e in lines:
        if e.get("event") in ("attempt_finished", "recorder_finished") and X.ledger_key(e) == key:
            if e.get("casualty") is True:
                return True, (f"{e.get('exception')} already settled at the crash site for "
                              f"${float(e.get('cost_usd') or 0.0):.6f}")
            return False, "the pair closed WITHOUT the casualty flag (a record or a refusal)"
    for e in lines:
        if e.get("event") == "reconciled":
            for r in (e.get("resolves") or []):
                if len(r) >= 3 and tuple(r[:3]) == key[:3]:
                    return False, ("the pair was closed BY HAND (a `reconciled` line) -- a "
                                   "reconciliation happens between drives, not at a crash site, so "
                                   "it is NOT an automatic settlement")
    return False, "the announced pair is still OPEN -- the guard must refuse, not resume"
'''

# The proposed insertion, at the loop's own indent, immediately before `fails += 1`.
GUARD_INSERT_SRC = '''\
        settled, why = settled_casualty_state(arm, d)
        if settled and not any(s in err for s in HARD_STOP):
            log(f"  NO RECORD for {arm} draw {d} (counter {c.get('status')!r}) — the ledger line "
                f"landed as a CLOSED casualty ({why}): the provider's transport died and the loss "
                f"is already priced, so this is NOT a driver failure. Consecutive failures stay "
                f"{fails}; the next draw runs.")
            i += 1
            continue
'''

GUARD_INSERT = GUARD_INSERT_SRC.splitlines()
GUARD_LINE = GUARD_INSERT[0].strip()      # the anchor for extracting the PATCHED branch

# Bound in `main()` once the read-only imports land. The branch harness and the guard driver are
# module-level functions, so the extracted source text resolves `X` and `HARD_STOP` from here exactly
# as `drive()` resolves them from its own module globals -- no retyping of the tuple.
X = None
HARD_STOP: tuple = ()


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def shape(lines: list[str], needle: str) -> dict[int, int]:
    """`{indent: count}` for one exact stripped line, so a wrong indentation cannot hide."""
    out: dict[int, int] = {}
    for ln in lines:
        if ln.strip() == needle:
            ind = len(ln) - len(ln.lstrip())
            out[ind] = out.get(ind, 0) + 1
    return out


def branch_of(lines: list[str], start_needle: str, end_needle: str) -> list[str]:
    """The contiguous loop-body branch: `start_needle` .. the first later `end_needle` at the same
    indent. Returns [] when the anchors do not describe exactly one region."""
    starts = [i for i, ln in enumerate(lines)
              if ln.strip() == start_needle and len(ln) - len(ln.lstrip()) == INDENT]
    if len(starts) != 1:
        return []
    s = starts[0]
    for j in range(s + 1, len(lines)):
        if lines[j].strip() == end_needle and len(lines[j]) - len(lines[j].lstrip()) == INDENT:
            return lines[s:j + 1]
    return []


def make_guard(book: list):
    """The PROPOSED helper, exec'd from its own source text and bound to one book. Never retyped."""
    ns: dict = {"X": X}
    exec(compile(GUARD_HELPER_SRC, "<guard-under-test>", "exec"), ns)       # noqa: S102
    fn = ns["settled_casualty_state"]
    return lambda arm, draw: fn(arm, draw, book)


def drive_branch(block: list[str], *, fails: int, err: str, arm: str, draw: int,
                 counter: dict, with_guard: bool, book: list | None = None) -> dict:
    """Drive the EXACT branch text (extracted from a file) the way `drive()` runs it.

    The wrapper supplies a real `while` (so `continue` behaves) and a real function frame (so
    `return 3` behaves). Nothing in the branch is retyped — and when the guard is present, the name
    `settled_casualty_state` resolves to the helper exec'd from ITS own source and bound to `book`.

    NOTE ON A BUG THIS FILE ALREADY MADE ONCE: the helper's source must NOT be exec'd into this
    namespace (it would define an unbound `settled_casualty_state` and silently shadow the
    book-bound one), so the bound callable is injected and the helper text lives only in
    `make_guard`.
    """
    logged: list[str] = []
    summaries: list[dict] = []

    def _log(msg: str) -> None:
        logged.append(str(msg))

    def _write_summary(phase, ran, skipped, t0, t1, aborted=False, reason=""):
        summaries.append({"phase": phase, "aborted": bool(aborted), "reason": str(reason)})

    ns = {"time": time, "HARD_STOP": HARD_STOP, "X": X,
          "log": _log, "write_summary": _write_summary,
          "fails": fails, "i": 0, "err": err, "c": counter, "d": draw, "arm": arm,
          "phase": "b2", "ran": [], "skipped": [], "t0": 0.0}
    if with_guard:
        ns["settled_casualty_state"] = make_guard(book if book is not None else [])
    # `global fails, i` mirrors `drive()`'s own frame, where those two ARE names bound in the loop --
    # without it `fails += 1` would be an UnboundLocalError in the harness rather than a reading.
    src = ("def _probe():\n    global fails, i\n    passes = 0\n"
           "    while passes < 1:\n        passes += 1\n")
    src += "\n".join(block) + "\n"
    exec(compile(src, "<branch-under-test>", "exec"), ns)                   # noqa: S102
    rc = ns["_probe"]()
    fired = [m for m in logged if "CLOSED casualty" in m]
    return {"returned": rc, "aborted": rc == 3, "fails": ns["fails"], "i": ns["i"],
            "logged": logged, "summaries": summaries, "guard_fired": bool(fired)}


def main() -> int:
    problems: list[str] = []
    worlds: list[dict] = []

    def world(name: str, ok: bool, detail: str) -> bool:
        worlds.append({"world": name, "ok": bool(ok), "detail": detail})
        if not ok:
            problems.append(f"{name}: {detail}")
        return bool(ok)

    # ---- the write-watch goes on FIRST, so the imports are inside the watched window too --------
    writes_during_worlds: list[str] = []
    ledger_targets: list[str] = []
    runner_stdout: list[str] = []
    _real_write_text = Path.write_text

    def _watched_write_text(self, *a, **kw):
        writes_during_worlds.append(str(self))
        return _real_write_text(self, *a, **kw)

    Path.write_text = _watched_write_text

    live_ledger = EXP / "spend_ledger.jsonl"
    rec_dir = EXP / "recorder"
    ctr_dir = EXP / "counters"

    def fingerprints() -> dict:
        return {
            "driver": sha256_file(DRIVER),
            "runner": sha256_file(RUNNER),
            "ledger": sha256_file(live_ledger) if live_ledger.exists() else None,
            "recorder_store": sorted((p.name, sha256_file(p)) for p in rec_dir.glob("*.json")),
            "counters": len(list(ctr_dir.glob("*.json"))),
        }

    pre = fingerprints()
    _frozen_append = None
    start = -1            # the patch's insertion line; set inside the try, reported in the receipt
    global X, HARD_STOP
    try:
        import run_exp014 as X                 # read-only: the live runner (ledger key/rules)
        import drive_exp014 as D               # read-only: the live driver (HARD_STOP tuple)
        HARD_STOP = tuple(D.HARD_STOP)         # the driver's OWN tuple, never re-typed here

        # the pristine reference: captured BEFORE the wrapper is installed (the W7 lesson)
        _frozen_append = X._ledger_append

        def _watched_append(entry):
            ledger_targets.append(str(X.SPEND_LEDGER))
            return _frozen_append(entry)

        X._ledger_append = _watched_append

        live_src = DRIVER.read_text()
        live_lines = live_src.splitlines()

        # **************************************************************** 1. derive the branch ****
        census_fails = shape(live_lines, FAILS_LINE)
        census_abort = shape(live_lines, ABORT_COND)
        block = branch_of(live_lines, FAILS_LINE, BRANCH_END)
        world("derivation: the no-record branch is FOUND in the live driver, per-indent, and there "
              "is exactly ONE failure-counting site",
              census_fails == {INDENT: 1} and census_abort == {INDENT: 1} and len(block) >= 8,
              f"`{FAILS_LINE}` at indent census {census_fails}; `{ABORT_COND}` at {census_abort}; the "
              f"branch spans {len(block)} line(s) to the loop's own `{BRANCH_END}` — a single site, so "
              "the patch cannot miss a second copy of the policy (the failure mode that made the "
              "envelope landing a three-file event)")
        world("derivation: the extracted branch really is the abort decision",
              any(ln.strip() == ABORT_COND for ln in block)
              and any(ln.strip() == "return 3" for ln in block)
              and any("NO RECORD for" in ln for ln in block),
              f"the branch carries the no-record log, the abort condition and `return 3` "
              f"({len(block)} lines, {sum(len(ln) for ln in block)} chars)")
        pin = tuple(X.DRY_INSTRUMENTS)
        world("reading (not a defect): the dry-receipt pin does not cover the driver, and does not "
              "need to",
              DRIVER.name not in pin,
              f"DRY_INSTRUMENTS = {pin} — the pin certifies the RUNNER's record path; the abort "
              "policy decides WHEN a run is invoked, not what a record contains. Named so a reader "
              "can disagree on the record rather than discover it later.")

        # **************************************************************** 2. the patch, on a copy **
        start = live_lines.index(next(ln for ln in live_lines
                                      if ln.strip() == FAILS_LINE
                                      and ln.startswith(" " * INDENT)))
        patched_lines = live_lines[:start] + GUARD_INSERT + live_lines[start:]
        patched_src = "\n".join(patched_lines) + ("\n" if live_src.endswith("\n") else "")

        sm = difflib.SequenceMatcher(None, live_lines, patched_lines, autojunk=False)
        ops = [op for op in sm.get_opcodes() if op[0] != "equal"]
        removed = sum(op[2] - op[1] for op in ops)
        inserted = sum(op[4] - op[3] for op in ops)
        world("patch: the abort-policy change is a pure INSERTION — nothing in the driver is "
              "rewritten",
              removed == 0 and inserted == len(GUARD_INSERT) and len(ops) == 1
              and ops[0][0] == "insert",
              f"opcodes (non-equal) {ops}: {removed} line(s) removed, {inserted} added at line "
              f"{start + 1} (the helper is a separate module-level addition of "
              f"{len(GUARD_HELPER_SRC.splitlines())} lines)")

        tmp = Path(tempfile.mkdtemp(prefix="exp014_driver_abort_"))
        copy = tmp / "drive_exp014.py"
        _real_write_text(copy, patched_src)          # the throwaway copy is NOT a watched write
        world("patch: the patched copy differs from the live driver and COMPILES",
              copy.read_bytes() != DRIVER.read_bytes() and _compiles(patched_src, copy),
              f"copy {copy} differs from the live driver by exactly {inserted} inserted line(s); "
              "`compile()` accepted the patched source (syntax only — the copy is NOT imported, so "
              "no phase plan, pidfile or spend reading is claimed for it)")

        patched_block = branch_of(patched_src.splitlines(), GUARD_LINE, BRANCH_END)
        # ADJACENCY: the guard must sit IMMEDIATELY before the counting line, not somewhere above it
        # — `branch_of` will happily return a region that merely CONTAINS both.
        adj = (len(patched_block) == len(GUARD_INSERT) + len(block)
               and patched_block[len(GUARD_INSERT)].strip() == FAILS_LINE)
        world("patch: the guard sits INSIDE the branch, IMMEDIATELY before the counting line, "
              "appears ONCE in the copy and ZERO times in the live file — not a no-op",
              adj and patched_src.count("settled_casualty_state(arm, d)") == 1
              and "settled_casualty_state" not in live_src,
              f"patched branch {len(patched_block)} lines = {len(GUARD_INSERT)} guard + "
              f"{len(block)} live, and line {len(GUARD_INSERT) + 1} of the branch is "
              f"`{patched_block[len(GUARD_INSERT)].strip()}`; `settled_casualty_state` is referenced "
              "once in the copy and nowhere in the live driver")

        # **************************************************************** 3. build the WORLD BOOK ***
        # The guard's behaviour is a function of the ledger, so a branch driven against the LIVE book
        # reads the in-flight draw instead of the world the world means to describe. (Found on the
        # first run of this file: the "patched" drive read the live book, saw `R4` d7 still OPEN and
        # did not fire, and the world failed — the same class of error as the live-casualty probe's
        # first draft, a check that could not tell its subject from its neighbour.) Every settlement
        # below is written by the RUNNER's OWN path, and the runner's own stdout is captured as
        # evidence of which path wrote what.
        throwaway = tmp / "throwaway_ledger.jsonl"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with X.offline_ledger(throwaway):
                # two non-casualty closures first, so every derived bound below is non-trivial
                X._ledger_append({"event": "attempt_finished", "arm": "C1_field", "draw": 3,
                                  "attempt": 1, "cost_usd": 0.016240})
                X._ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": 3,
                                  "attempt": 1, "cost_usd": 0.001570})
                # (d) a HAND-RECONCILED pair — written FIRST because `reconcile_spend` resolves every
                # pair that is open at the moment it runs
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 10, "attempt": 1})
                X.reconcile_spend(0.0220, "rehearsal: a hand settlement")
                # (c) a pair closed by a RECORD
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 9, "attempt": 1})
                X._ledger_append({"event": "attempt_finished", "arm": "R4", "draw": 9, "attempt": 1,
                                  "cost_usd": 0.0110})
                # (a) TWO pairs the runner ITSELF settles at the crash site — the world under test
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 7, "attempt": 1})
                entry7 = X.close_transport_casualty("attempt_finished", "R4", 7, 1, 0.0005,
                                                    TimeoutError("The read operation timed out"))
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 11, "attempt": 1})
                entry11 = X.close_transport_casualty("attempt_finished", "R4", 11, 1, 0.0002,
                                                     TimeoutError("The read operation timed out"))
                # (e) a casualty on ANOTHER draw, with the draw under test left OPEN
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 12, "attempt": 1})
                # (f) a RECORDER death on the same draw as an OPEN arm draw (the role pole)
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 13, "attempt": 1})
                X._ledger_append({"event": "recorder_started", "arm": "recorder", "draw": 13,
                                  "attempt": 1})
                X.close_transport_casualty("recorder_finished", "recorder", 13, 1, 0.0,
                                           TimeoutError("The read operation timed out"))
                # (g) a casualty on a SUPERSEDED attempt ordinal
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 14, "attempt": 1})
                X.close_transport_casualty("attempt_finished", "R4", 14, 1, 0.0003,
                                           TimeoutError("The read operation timed out"))
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 14, "attempt": 2})
                # (b) the OPEN pair, announced LAST so the guard's refusal reading is about a
                # live-shaped book; draw 15 is never announced at all (the no-announcement pole)
                X._ledger_append({"event": "attempt_started", "arm": "R4", "draw": 8, "attempt": 1})
        runner_stdout = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
        book = [json.loads(t) for t in throwaway.read_text().splitlines() if t.strip()]
        world("book: the world book was written by the runner's OWN paths and every append "
              "targeted the THROWAWAY file",
              len(ledger_targets) >= 12 and all(p == str(throwaway) for p in ledger_targets)
              and len(book) == len(ledger_targets),
              f"{len(ledger_targets)} append(s) watched, all to {throwaway.name}; the book holds "
              f"{len(book)} lines, one per watched append — a detector that is asleep reads "
              "exactly like a clean book (tick-4's lesson), so the count is asserted non-zero as "
              "well as unanimous")
        world("book: the runner's own stdout names the settlement path for each closed pair",
              any("TRANSPORT CASUALTY R4 draw 7" in ln for ln in runner_stdout)
              and any("TRANSPORT CASUALTY R4 draw 11" in ln for ln in runner_stdout)
              and any("reconciled_usd" in ln for ln in runner_stdout),
              f"{len(runner_stdout)} captured line(s), including the two crash-site settlements and "
              "the hand reconciliation — the receipt can show WHO priced each loss, not just that "
              "something was priced")

        # **************************************************************** 4. drive BOTH branches ***
        counter = {"status": "started"}
        settled_err = "NO RECORD for the draw below (counter 'started')"
        live_run1 = drive_branch(block, fails=0, err=settled_err, arm="R4", draw=7,
                                 counter=counter, with_guard=False)
        live_run2 = drive_branch(block, fails=live_run1["fails"], err=settled_err, arm="R4", draw=11,
                                 counter=counter, with_guard=False)
        world("THE DEFECT, measured: with the LIVE branch, two SETTLED casualties abort the phase "
              "even though both deaths were priced at the crash site",
              live_run1["fails"] == 1 and not live_run1["aborted"]
              and live_run2["fails"] == 2 and live_run2["aborted"],
              f"live branch, settled casualty #1 (`R4` d7) -> fails={live_run1['fails']} (no abort); "
              f"settled casualty #2 (`R4` d11) -> fails={live_run2['fails']}, returned "
              f"{live_run2['returned']} (ABORT, reason {live_run2['summaries'][-1]['reason']!r}) — "
              "the phase stops on provider weather, which is exactly what the crash-site landing "
              "exists to distinguish from a broken lab")

        patched_run1 = drive_branch(patched_block, fails=0, err=settled_err, arm="R4", draw=7,
                                    counter=counter, with_guard=True, book=book)
        patched_run2 = drive_branch(patched_block, fails=patched_run1["fails"], err=settled_err,
                                    arm="R4", draw=11, counter=counter,
                                    with_guard=True, book=book)
        world("patched branch: the same two settled casualties no longer count, the phase keeps "
              "going, and the guard NAMES why",
              patched_run1["fails"] == 0 and patched_run2["fails"] == 0
              and not patched_run1["aborted"] and not patched_run2["aborted"]
              and patched_run1["i"] == 1 and patched_run2["i"] == 1
              and patched_run1["guard_fired"] and patched_run2["guard_fired"]
              and any("settled_casualty_state" in ln for ln in patched_block)
              and any("CLOSED casualty" in m for m in patched_run1["logged"]),
              f"patched branch: fails stays {patched_run2['fails']} across two settled casualties, "
              f"i advanced to {patched_run1['i']} both times (the draw is SKIPPED, not re-spent), no "
              f"abort; log: {patched_run1['logged'][-1][:160]!r}")

        open_err = "NO RECORD for the draw below (counter 'started')"
        open_run1 = drive_branch(patched_block, fails=0, err=open_err, arm="R4", draw=8,
                                 counter=counter, with_guard=True, book=book)
        open_run2 = drive_branch(patched_block, fails=open_run1["fails"], err=open_err, arm="R4",
                                 draw=8, counter=counter, with_guard=True, book=book)
        world("discipline kept: a no-record whose pair is still OPEN aborts at 2 exactly as before",
              open_run1["fails"] == 1 and not open_run1["aborted"]
              and open_run2["fails"] == 2 and open_run2["aborted"],
              f"two open-pair no-records (`R4` d8) -> fails={open_run2['fails']}, returned "
              f"{open_run2['returned']} (ABORT) — the guard discriminates on the ledger's own "
              "casualty flag, so it cannot launder a missing record into 'provider weather'")

        hard = drive_branch(patched_block, fails=0, err="REFUSING a live run: reached the "
                             "pre-registered stop-line", arm="R4", draw=7, counter=counter,
                             with_guard=True, book=book)
        world("discipline kept: a HARD_STOP marker aborts immediately even at fails=0, and a "
              "REFUSAL is never masked by a settlement on the same draw",
              hard["aborted"] and hard["returned"] == 3 and not hard["guard_fired"],
              f"HARD_STOP text on the settled `R4` d7 -> returned {hard['returned']} on the first "
              f"no-record ({HARD_STOP[:2]}...), guard_fired={hard['guard_fired']} — the driver's own "
              "docstring promises it \"stops the phase the moment the runner refuses\", so the guard "
              "requires the error to be free of every HARD_STOP marker")

        noann = drive_branch(patched_block, fails=0, err="NO RECORD for R4 draw 15", arm="R4",
                             draw=15, counter=counter, with_guard=True, book=book)
        world("discipline kept: a no-record with NO ledger announcement at all still counts as a "
              "failure",
              noann["fails"] == 1 and not noann["aborted"],
              f"`R4` d15 is never announced, so nothing can settle it: fails -> {noann['fails']}"
              if noann["fails"] else "the guard wrongly excused an unannounced no-record (a finding)")

        # **************************************************************** 5. the classifier poles **
        got7, why7 = make_guard(book)("R4", 7)
        world("classifier, TRUE direction: a pair the runner itself settled at the crash site is "
              "recognised, on the runner's own bytes",
              got7 is True and entry7.get("casualty") is True,
              f"`close_transport_casualty` wrote casualty=True for ${entry7.get('cost_usd')} "
              f"({entry7.get('partial_usd')} + bound {entry7.get('bound_usd')}); the classifier "
              f"reads {got7} — {why7}")
        got11, why11 = make_guard(book)("R4", 11)
        world("classifier, TRUE direction, second instance: both crash-site settlements qualify",
              got11 is True and entry11.get("casualty") is True,
              f"`R4` d11 reads {got11} (${entry11.get('cost_usd')}) — {why11}")

        got_open, why_open = make_guard(book)("R4", 8)
        with X.offline_ledger(throwaway):
            blocked = _raises(X.unreconciled_block)
        world("classifier, FALSE direction (open): an announced pair that never closed is NOT a "
              "settled casualty, and the guard refuses the next live run",
              got_open is False and blocked is not None,
              f"reads {got_open} — {why_open}; unreconciled_block() -> "
              f"{blocked.splitlines()[0] if blocked else None}")

        got_rec, why_rec = make_guard(book)("R4", 9)
        world("classifier, FALSE direction (record): a closure WITHOUT the casualty flag is not a "
              "casualty",
              got_rec is False,
              f"`R4` d9 closed with a record (cost_usd 0.0110, no flag); reads {got_rec} — {why_rec}")

        got_hand, why_hand = make_guard(book)("R4", 10)
        world("classifier, FALSE direction (hand reconciled) — the named conservative decision: an "
              "operator's reconciliation is NOT an automatic settlement",
              got_hand is False and "BY HAND" in why_hand,
              f"reads {got_hand} — {why_hand}")

        got_x, why_x = make_guard(book)("R4", 12)
        world("classifier, FALSE direction (other draw): a casualty on a DIFFERENT draw cannot "
              "settle this one",
              got_x is False,
              f"d11 is a closed casualty; d12 reads {got_x} — {why_x}")

        got_role, why_role = make_guard(book)("R4", 13)
        world("classifier, FALSE direction (other role): a recorder death on the same draw does not "
              "settle the ARM draw — the role is part of the key",
              got_role is False,
              f"recorder d13 settled; arm d13 reads {got_role} — {why_role}")

        got_att, why_att = make_guard(book)("R4", 14)
        world("classifier, FALSE direction (superseded attempt): attempt 1's settlement cannot "
              "excuse attempt 2's missing record",
              got_att is False,
              f"attempt 1 settled, attempt 2 is announced and unaccounted for; reads {got_att} — "
              f"{why_att}")

        got_noann, why_noann = make_guard(book)("R4", 15)
        world("classifier, FALSE direction (unannounced): a draw with no announcement anywhere "
              "cannot be settled by anything",
              got_noann is False and "no announcement" in why_noann,
              f"reads {got_noann} — {why_noann}")

        world("the ledger redirection did not leak (the live book was never the write target)",
              X.SPEND_LEDGER == live_ledger,
              f"SPEND_LEDGER restored to {X.SPEND_LEDGER.relative_to(LAB)}")

        # **************************************************************** 6. the live tree intact ***
        post = fingerprints()
        world("discipline: this rehearsal wrote NOTHING to the live tree (hashes before == after)",
              pre == post,
              f"drive_exp014.py, run_exp014.py, spend_ledger.jsonl, {len(pre['recorder_store'])} "
              f"recorder blocks and {pre['counters']} counters all byte-identical; the live dry pin "
              "is unchanged, so B2's next paid run is not disturbed")

    finally:
        Path.write_text = _real_write_text
        try:
            import run_exp014 as _X2
            if _frozen_append is not None:
                _X2._ledger_append = _frozen_append
        except Exception:                                   # noqa: BLE001 — restore is best-effort
            pass

    world("discipline: no file was written by this process while the worlds ran",
          writes_during_worlds == [],
          f"Path.write_text calls during the worlds: {writes_during_worlds} (the receipts are the "
          "only writes this script makes, and they happen after this check)")

    payload = {
        "experiment": "EXP-014", "at": STAMP,
        "instrument": "scripts/rehearse_driver_abort_014.py",
        "kind": ("abort-policy rehearsal (NOT a landing; the live driver is untouched and the "
                 "running driver still holds the OLD policy in memory)"),
        "staged_for": "the B2 boundary (LAB_RULES 9: no instrument edit under a live phase)",
        "cost_usd": 0.0, "network": False, "key_read": False, "live_calls": 0,
        "finding": {
            "what": ("drive_exp014.py counts a SETTLED casualty as a driver failure: two priced "
                     "provider deaths abort the phase (fails >= 2 -> return 3)"),
            "evidence": ("the live branch, driven: settled casualty #1 -> fails=1, #2 -> returned 3; "
                         "the patched branch -> fails=0 across both, no abort"),
            "consequence": ("B2 (and every later phase) can be stopped by provider weather that the "
                            "crash-site landing already priced — the exact confusion the landing "
                            "exists to remove"),
            "before_this_file": ("the abort policy had no fixture and no receipt anywhere; tick 11 "
                                 "named it, tick 12 authored it"),
        },
        "patch": {
            "file": f"scripts/{DRIVER.name}",
            "insertion_line": start + 1,
            "inserted_lines": len(GUARD_INSERT),
            "inserted_text": GUARD_INSERT,
            "helper_lines": len(GUARD_HELPER_SRC.splitlines()),
            "helper_text": GUARD_HELPER_SRC,
            "module_constant": ("a module-level `import run_exp014 as X` already exists in the "
                                "driver, so the helper needs no new import"),
            "removes_or_rewrites": 0,
        },
        "design_decision": {
            "hand_reconciled_closure_counts_as_failure": True,
            "reason": ("reconciliation is an operator action BETWEEN drives; meeting one mid-drive "
                       "means the book moved under the phase, which is a reason to stop and look. "
                       "Same conservative direction as the runner's classifier for a local defect "
                       "(casualty_fixture_014 W8). Matched by the runner's own TRIPLE `resolves` "
                       "format, which is what `reconcile_spend` writes."),
        },
        "self_findings": [
            ("DESIGN BUG the worlds caught before the boundary: the FIRST cut of the guard was "
             "`if settled:` alone, so a no-record that carried a HARD_STOP marker AND a settled "
             "casualty for the same draw would have been SKIPPED instead of aborting — masking a "
             "refusal with a settlement. The driver's own docstring promises it \"stops the phase the "
             "moment the runner refuses (stop-line, unreconciled attempt, dry receipt, starvation)\", "
             "so the guard now reads `if settled and not any(s in err for s in HARD_STOP)` and the "
             "world asserts `guard_fired is False` for that case."),
            ("FIRST DRAFT BUG, found on the first run and fixed here: the patched branch was "
             "extracted by anchoring on `fails += 1` — the UN-guarded line — so the world that "
             "claimed to drive the patched branch drove the LIVE block (`fails` stayed 2) and "
             "failed. The assertion could not distinguish the guard's presence from its absence "
             "beside the same needle: the same class of error as the live-casualty probe's first "
             "draft (a check that could not tell a re-run from damage). Fixed by anchoring on the "
             "guard's own first line and asserting ADJACENCY to the counting line."),
            ("SECOND DRAFT BUG, found on the second run: the branch drives ran against the LIVE "
             "book, so the guard read the in-flight `R4` d7 (announced, unclosed) and correctly "
             "declined to fire — the rehearsal was asking a question about a world it had not built "
             "yet. Fixed by building a throwaway world book from the runner's OWN settlement path "
             "FIRST and driving every branch against it."),
            ("the classifier's reason string read 'the announced pair is still OPEN' for a pair that "
             "a hand `reconciled` line had already closed. Repaired to name the reconciled route: a "
             "log line that misnames the route is how an operator learns the wrong lesson."),
            ("THIRD DRAFT BUG, found on the third run: the harness exec'd the helper's source into "
             "the SAME namespace it had injected the book-bound callable into, so the exec'd "
             "definition (which reads `X.spend_ledger()`, i.e. the LIVE book) silently SHADOWED the "
             "bound one and the guard asked the live book again. The rehearsal was extracting text "
             "faithfully and then overwriting the thing it had just built — a name collision, not a "
             "logic error, and it is why the patched world asserts `guard_fired` and the branch's own "
             "reference to the helper instead of trusting that the drive did what its label said."),
            ("the runner's stdout capture was first truncated to 12 lines, which cut the two "
             "crash-site settlement lines that print AFTER the reconciliation — the evidence check "
             "failed on its own truncation. Captured whole."),
        ],
        "not_exercised_here": (
            "the driver's real loop under a real death: that needs the boundary and a paid phase, "
            "and it is the next live test of the guard; the RUNNING driver (pid 86932) has the OLD "
            "policy loaded, so landing this changes only a FUTURE launch — if B2 self-aborts before "
            "the boundary, the relaunch is what carries the policy; and no claim is made about the "
            "provider's behaviour, only about the driver's own accounting of it."),
        "worlds": worlds, "problems": problems,
        "worlds_total": len(worlds), "worlds_passed": sum(1 for w in worlds if w["ok"]),
        "writes_during_worlds": writes_during_worlds,
        "ledger_appends_watched": ledger_targets,
        "runner_stdout": runner_stdout,
    }

    RECEIPT_JSON.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    lines = [f"driver abort-policy rehearsal ({len(worlds)} worlds) — $0.00, no key, no network",
             f"worlds passed {payload['worlds_passed']}/{payload['worlds_total']}",
             f"FINDING: {payload['finding']['what']}",
             f"  -> {payload['finding']['consequence']}"]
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


def _raises(fn) -> str | None:
    try:
        fn()
    except BaseException as exc:                    # noqa: BLE001 — we are classifying the refusal
        return f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}"
    return None


if __name__ == "__main__":
    sys.exit(main())
