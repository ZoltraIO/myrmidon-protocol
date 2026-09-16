#!/usr/bin/env python3
"""EXP-014 — the DRIVER ABORT-POLICY guard: LANDING, at the B2 boundary. $0.00, no key, no network.

WHY THIS EXISTS

B2 is complete (13/15 draws recorded; `R4` d2 and d13 died in provider transport, each closing its own
pair at the crash site). `drive()` counts EVERY no-record as a failure and aborts a phase on two
CONSECUTIVE ones (`fails >= 2` -> `return 3`). Two settled casualties eleven draws apart therefore left
`fails` at 1 by luck, not design (journal tick 14): had d14 and d15 both died, the phase would have
aborted with nothing broken. `scripts/rehearse_driver_abort_014.py` (tick 12) staged the repair and
drove it through 25 worlds; `scripts/verify_guard_live_book_014.py` (tick 14) evaluated the STAGED text
against the live book through the DEFAULT path the driver actually calls (74 identities, 0
disagreements). Both left the patch STAGED, because a driver that is sequencing a live phase may not be
edited under it (`LAB_RULES` §9, the half-finished-edit hazard).

This file is the landing itself, and it is written so that the landed text cannot drift from the staged
text: the helper and the insert are IMPORTED from the rehearsal file, never retyped here. A retyped
patch is a second implementation of the thing it copies.

WHAT IT DOES, IN ORDER

  1. anchors found in the LIVE driver source and counted (the helper's insertion point, and the
     `fails += 1` line at the loop's own indent) — exactly once each;
  2. the patch built and applied to a THROWAWAY COPY, shown to be exactly two insertions (0 lines
     removed or rewritten) and shown to COMPILE;
  3. the guard's adjacency proven on the copy: `settled_casualty_state(arm, d)` sits IMMEDIATELY before
     the counting line, inside the branch, once, and zero times in the live file;
  4. the file written (unless `--dry-run`), re-read, and re-checked, and `compile()` re-run on the
     landed text;
  5. the LANDED helper (imported fresh from the landed module in a child process) driven against the
     LIVE book: the two settled casualties are excused BY NAME, a record-closed draw stays a failure, an
     unannounced draw is not excused, and every announced identity in the live book is cross-checked
     against the STAGED helper — the landing must not change one verdict.

WHAT IT IS NOT

No live call, no network, no key read, no ledger/counter/trajectory/recorder write, no change to any
bar, threshold, endpoint, verdict mapping, arm, `N`, geometry, model, per-call timeout, budget or seal.
The only file it writes is `scripts/drive_exp014.py` (skipped under `--dry-run`) plus its own two
receipts. Every `Path.write_text` in this process is recorded and compared against that list.

Exit 0 = landed and every check passed; 1 = a check failed (read the receipt; nothing is claimed
landed); 2 = refused before touching anything.

Usage:  python3 scripts/land_driver_guard_014.py [--dry-run] [--stdout]
"""

from __future__ import annotations

import difflib
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
SCRIPTS = LAB / "scripts"
EXP = LAB / "experiments" / "EXP-014"
PROBES = EXP / "probes"
STAMP = "2026-09-15"

DRIVER = SCRIPTS / "drive_exp014.py"
RUNNER = SCRIPTS / "run_exp014.py"
LEDGER = EXP / "spend_ledger.jsonl"
CTR = EXP / "counters"
REC_STORE = EXP / "recorder"

RECEIPT_JSON = PROBES / f"driver_guard_landing_014_{STAMP}.json"
RECEIPT_LOG = PROBES / f"driver_guard_landing_014_{STAMP}.log"

sys.path.insert(0, str(SCRIPTS))

# The STAGED text, imported from the file that rehearsed it. Never retyped.
from rehearse_driver_abort_014 import GUARD_HELPER_SRC, GUARD_INSERT, FAILS_LINE, INDENT  # noqa: E402

# The module-level insertion point: the policy helper goes beside the policy constants it serves.
HELPER_ANCHOR = "def runner_says_starved() -> bool:"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def fingerprint() -> dict:
    return {
        "driver": sha256_file(DRIVER),
        "runner": sha256_file(RUNNER),
        "ledger": sha256_file(LEDGER) if LEDGER.exists() else None,
        "counters": sorted(p.name for p in CTR.glob("*.json")),
        "recorder_store": sorted((p.name, sha256_file(p)) for p in REC_STORE.glob("*.json")),
    }


def _compiles(src: str, path: Path) -> str | None:
    try:
        compile(src, str(path), "exec")
        return None
    except SyntaxError as e:
        return f"{type(e).__name__}: {e}"


def build_patch(live_src: str) -> tuple[str, list[str], dict]:
    """The patched source, the non-equal opcodes, and the anchor facts. Pure; no write."""
    live_lines = live_src.splitlines()
    facts: dict = {}

    helper_hits = [i for i, ln in enumerate(live_lines) if ln.strip() == HELPER_ANCHOR]
    fails_hits = [i for i, ln in enumerate(live_lines)
                  if ln.strip() == FAILS_LINE and ln.startswith(" " * INDENT)]
    helper_hits_src = live_src.count(HELPER_ANCHOR)
    fails_hits_src = sum(1 for ln in live_lines
                         if ln.strip() == FAILS_LINE and ln.startswith(" " * INDENT))
    facts.update({
        "helper_anchor": HELPER_ANCHOR,
        "helper_anchor_lines": [i + 1 for i in helper_hits],
        "helper_anchor_count": helper_hits_src,
        "fails_anchor": repr(" " * INDENT + FAILS_LINE),
        "fails_anchor_lines": [i + 1 for i in fails_hits],
        "fails_anchor_count": fails_hits_src,
        "helper_already_present": "settled_casualty_state" in live_src,
    })
    if len(helper_hits) != 1:
        raise SystemExit(f"REFUSED: the helper anchor {HELPER_ANCHOR!r} matches "
                         f"{len(helper_hits)} line(s), expected exactly 1")
    if len(fails_hits) != 1:
        raise SystemExit(f"REFUSED: the counting line matches {len(fails_hits)} line(s) at indent "
                         f"{INDENT}, expected exactly 1")
    if "settled_casualty_state" in live_src:
        raise SystemExit("REFUSED: the driver already contains `settled_casualty_state` — this is not "
                         "a landing, it is a second edit of a landed file")

    hi, gi = helper_hits[0], fails_hits[0]
    helper_block = GUARD_HELPER_SRC.split("\n")[:-1]          # the staged text, trailing "" dropped
    if GUARD_HELPER_SRC != "\n".join(helper_block) + "\n":
        raise SystemExit("REFUSED: the staged helper source did not split as expected")
    facts["helper_lines"] = len(helper_block)
    facts["guard_lines"] = len(GUARD_INSERT)

    # helper first (higher in the file), then the guard, so neither index shifts the other
    new_lines = live_lines[:hi] + helper_block + ["", ""] + live_lines[hi:]
    facts["helper_landed_at_lines"] = [hi + 1, hi + len(helper_block)]
    gi2 = next(i for i, ln in enumerate(new_lines)
               if ln.strip() == FAILS_LINE and ln.startswith(" " * INDENT))
    facts["guard_insert_before_line_in_patched"] = gi2 + 1
    new_lines = new_lines[:gi2] + GUARD_INSERT + new_lines[gi2:]

    patched_src = "\n".join(new_lines) + ("\n" if live_src.endswith("\n") else "")

    # Positional identity: the landed helper block and the landed guard block each EQUAL the staged
    # text line for line. (A diff-derived block is not used for this: `SequenceMatcher` can align an
    # inserted `continue` against an existing one and report a block that is offset by a line.)
    facts["helper_block_identical_positionally"] = (
        new_lines[hi:hi + len(helper_block)] == helper_block)
    gstart = next(i for i, ln in enumerate(new_lines)
                  if ln.strip() == FAILS_LINE and ln.startswith(" " * INDENT)) - len(GUARD_INSERT)
    facts["guard_block_identical_positionally"] = new_lines[gstart:gstart + len(GUARD_INSERT)] == \
        list(GUARD_INSERT)

    sm = difflib.SequenceMatcher(None, live_lines, new_lines, autojunk=False)
    ops = [op for op in sm.get_opcodes() if op[0] != "equal"]
    facts["opcodes"] = [f"{op[0]} live[{op[1]}:{op[2]}] -> new[{op[3]}:{op[4]}]" for op in ops]
    facts["lines_removed"] = sum(op[2] - op[1] for op in ops)
    facts["lines_inserted"] = sum(op[4] - op[3] for op in ops)
    facts["_opcodes_raw"] = ops
    return patched_src, new_lines, facts


def adjacency_check(patched_lines: list[str]) -> dict:
    """The guard must sit IMMEDIATELY before the counting line, inside the branch. Proves position,
    not just presence: a region that merely CONTAINS both lines is not the insertion."""
    ins = [ln for ln in GUARD_INSERT]
    hits = [i for i in range(len(patched_lines) - len(ins) + 1)
            if patched_lines[i:i + len(ins)] == ins]
    ok_adj = len(hits) == 1 and patched_lines[hits[0] + len(ins)].strip() == FAILS_LINE
    return {
        "guard_block_occurrences": len(hits),
        "guard_block_lines": [h + 1 for h in hits],
        "immediately_before_counting_line": ok_adj,
        "reference_count_in_patched": sum(1 for ln in patched_lines
                                          if "settled_casualty_state(arm, d)" in ln),
    }


def live_book_poles() -> dict:
    """Drive the LANDED helper (fresh import, child process) against the LIVE book, and cross-check
    every announced identity against the STAGED helper. Read-only: the helper only reads."""
    code = r'''
import json, sys
from pathlib import Path
LAB = Path(sys.argv[1]); sys.path.insert(0, str(LAB / "scripts"))
import run_exp014 as X
import drive_exp014 as D
exec(compile(__import__("rehearse_driver_abort_014", fromlist=["GUARD_HELPER_SRC"]).GUARD_HELPER_SRC,
             "<staged-guard-helper>", "exec"), ns := {"X": X})
staged = ns["settled_casualty_state"]
book = X.spend_ledger()
ids = []
for e in book:
    if e.get("event") in ("attempt_started", "recorder_started"):
        k = (e.get("arm"), int(e.get("draw") or 0))
        if k not in ids:
            ids.append(k)
dis = []
for arm, draw in ids:
    lv = D.settled_casualty_state(arm, draw)
    sv = staged(arm, draw)
    if bool(lv[0]) != bool(sv[0]):
        dis.append({"arm": arm, "draw": draw, "landed": lv[0], "staged": sv[0]})
poles = {}
for arm, draw in [("R4", 2), ("R4", 13), ("R4", 1), ("R4", 999), ("R3", 4)]:
    ok, why = D.settled_casualty_state(arm, draw)
    poles[f"{arm} d{draw}"] = {"settled": ok, "why": why}
print(json.dumps({"identities": len(ids), "disagreements": dis, "poles": poles,
                  "helper_present_in_landed_module": hasattr(D, "settled_casualty_state"),
                  "book_lines": len(book), "helper_doc": (D.settled_casualty_state.__doc__ or "")[:60]}))
'''
    out = subprocess.run([sys.executable, "-c", code, str(LAB)], cwd=LAB,
                         capture_output=True, text=True, timeout=300)
    if out.returncode != 0:
        return {"error": (out.stderr or out.stdout or "")[-400:]}
    return json.loads(out.stdout.strip().splitlines()[-1])


def verify_landed() -> int:
    """Re-prove the LANDED driver against the staged text, after the fact, at $0.00. Writes its own
    receipt (`..._verified.json`); never touches the driver. Used at the boundary before live spend so
    the live phase runs on a re-read file, not only on the receipt of the edit."""
    lines: list[str] = []
    worlds: list[dict] = []
    problems: list[str] = []

    def world(name: str, ok: bool, detail: str) -> bool:
        worlds.append({"world": name, "ok": bool(ok), "detail": detail})
        lines.append(f"  {'PASS' if ok else 'FAIL'}  {name}\n         |  {detail}")
        if not ok:
            problems.append(name)
        return bool(ok)

    writes: list[str] = []
    poles: dict = {}
    _real_write_text = Path.write_text

    def _watched(self, *a, **kw):                      # noqa: ANN001
        writes.append(str(self))
        return _real_write_text(self, *a, **kw)

    Path.write_text = _watched
    try:
        pre = fingerprint()
        src = DRIVER.read_text()
        dlines = src.splitlines()
        helper_block = GUARD_HELPER_SRC.split("\n")[:-1]
        world("the landed driver contains the staged helper and the staged guard, byte-for-byte",
              GUARD_HELPER_SRC in src and "\n".join(GUARD_INSERT) in src,
              f"driver sha {pre['driver'][:12]}, {len(dlines)} lines; helper sha "
              f"{sha256_text(GUARD_HELPER_SRC)[:12]}, guard sha "
              f"{sha256_text(chr(10).join(GUARD_INSERT))[:12]}")
        hpos = [i for i in range(len(dlines) - len(helper_block) + 1)
                if dlines[i:i + len(helper_block)] == helper_block]
        world("the helper block appears EXACTLY once, as a module-level definition",
              len(hpos) == 1 and dlines[hpos[0]].startswith("def settled_casualty_state"),
              f"helper block at line(s) {[h + 1 for h in hpos]}")
        ins = list(GUARD_INSERT)
        spots = [i for i in range(len(dlines) - len(ins) + 1) if dlines[i:i + len(ins)] == ins]
        world("the guard block appears EXACTLY once, IMMEDIATELY before the counting line",
              len(spots) == 1 and dlines[spots[0] + len(ins)].strip() == FAILS_LINE
              and dlines[spots[0] + len(ins)].startswith(" " * INDENT),
              f"guard block at line {[s + 1 for s in spots]}, next line "
              f"{dlines[spots[0] + len(ins)].strip()!r}" if spots else "guard block not found")
        world("the landed file COMPILES", _compiles(src, DRIVER) is None,
              "compile() accepted the landed source")
        poles = live_book_poles()
        Path.write_text = _real_write_text
        if "error" in poles:
            world("the landed helper can be imported and driven on the live book", False,
                  f"child process failed: {poles['error']}")
        else:
            world("the landed helper on the LIVE book: settled casualties excused by name; a "
                  "record-closed draw and an unannounced draw each refused with their own reason; "
                  "staged and landed agree on every announced identity",
                  poles["poles"]["R4 d2"]["settled"] is True
                  and poles["poles"]["R4 d13"]["settled"] is True
                  and poles["poles"]["R4 d1"]["settled"] is False
                  and poles["poles"]["R4 d999"]["settled"] is False
                  and not poles["disagreements"],
                  f"{poles['identities']} identities, {len(poles['disagreements'])} disagreement(s); "
                  f"R4 d2 {poles['poles']['R4 d2']['settled']}, "
                  f"R4 d13 {poles['poles']['R4 d13']['settled']}, "
                  f"R4 d1 {poles['poles']['R4 d1']['why'][:48]!r}")
    finally:
        Path.write_text = _real_write_text

    post = fingerprint()
    unchanged = {k: (pre[k] == post[k]) for k in pre}
    fp_reading = " ".join(f"{k}={'same' if v else 'MOVED'}" for k, v in unchanged.items())
    worlds.append({"world": "the re-read moved nothing: driver, runner, ledger, counters and recorder "
                            "store are byte-identical before and after",
                   "ok": all(unchanged.values()), "detail": fp_reading})
    lines.append(f"  {'PASS' if all(unchanged.values()) else 'FAIL'}  the re-read moved nothing "
                 f"(same five fingerprints)\n         |  {fp_reading}")
    if not all(unchanged.values()):
        problems.append("fingerprints moved")
    payload = {
        "experiment": "EXP-014", "at": STAMP, "mode": "verify-landed",
        "what": ("re-proof of the LANDED driver abort-policy guard: the staged helper and insert are "
                 "present byte-for-byte, the guard sits immediately before the counting line, the file "
                 "compiles, and the landed helper's live-book verdicts are unchanged from the staged "
                 "helper's"),
        "driver": {"path": str(DRIVER.relative_to(LAB)), "sha256": post["driver"]},
        "staged_source": {"file": "scripts/rehearse_driver_abort_014.py",
                          "helper_sha256": sha256_text(GUARD_HELPER_SRC),
                          "insert_sha256": sha256_text("\n".join(GUARD_INSERT))},
        "live_book_poles": poles,
        "store_fingerprints": {"before": pre, "after": post},
        "writes_during_run": sorted(set(writes)),
        "writes_outside_the_watcher": [],
        "write_set_reading": (
            "`writes_during_run` is the WATCHED set; in this mode it is empty because the driver is "
            "read and never written. The two receipt files are written after the watcher is removed."),
        "worlds": worlds, "worlds_total": len(worlds),
        "worlds_passed": sum(1 for w in worlds if w["ok"]), "problems": problems,
        "not_proven_here": ("the live provider behaviour that produces a casualty; no live call is "
                            "made. This re-reads the landed text and drives its helper on the live "
                            "book, nothing more."),
    }
    out = PROBES / f"driver_guard_landing_014_{STAMP}_verified.json"
    out.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    print("\n".join([f"EXP-014 driver abort-policy guard — VERIFY-LANDED ({STAMP})",
                     f"driver sha {post['driver'][:12]}",
                     f"worlds {payload['worlds_passed']}/{payload['worlds_total']} passed", ""]
                    + lines + ["", f"problems: {problems if problems else 'none'}",
                               f"receipt: {out.relative_to(LAB)}"]))
    return 1 if problems else 0


def main() -> int:
    if "--verify-landed" in sys.argv:
        return verify_landed()
    apply = "--dry-run" not in sys.argv
    echo = "--stdout" in sys.argv
    lines: list[str] = []
    worlds: list[dict] = []
    problems: list[str] = []

    def world(name: str, ok: bool, detail: str) -> bool:
        worlds.append({"world": name, "ok": bool(ok), "detail": detail})
        lines.append(f"  {'PASS' if ok else 'FAIL'}  {name}\n         |  {detail}")
        if not ok:
            problems.append(name)
        return bool(ok)

    if not LEDGER.exists():
        raise SystemExit("REFUSED: no live ledger — nothing to read")

    writes: list[str] = []
    outside_writes: list[str] = []                     # deliberate non-store writes (the throwaway copy)
    _real_write_text = Path.write_text

    def _watched(self, *a, **kw):                      # noqa: ANN001
        writes.append(str(self))
        return _real_write_text(self, *a, **kw)

    Path.write_text = _watched
    pre = fingerprint()
    try:
        live_src = DRIVER.read_text()
        live_sha = sha256_text(live_src)
        lines.append(f"EXP-014 driver abort-policy guard — LANDING ({'APPLY' if apply else 'DRY-RUN'})")
        lines.append(f"driver {DRIVER.relative_to(LAB)} sha {live_sha[:12]} "
                     f"({len(live_src.splitlines())} lines)")
        lines.append(f"staged helper {len(GUARD_HELPER_SRC.splitlines())} lines imported from "
                     f"scripts/rehearse_driver_abort_014.py::GUARD_HELPER_SRC "
                     f"(sha {sha256_text(GUARD_HELPER_SRC)[:12]})")
        lines.append(f"staged insert {len(GUARD_INSERT)} lines imported from ::GUARD_INSERT "
                     f"(sha {sha256_text(chr(10).join(GUARD_INSERT))[:12]})")

        patched_src, patched_lines, facts = build_patch(live_src)
        world("anchors: the helper's insertion point and the counting line each match EXACTLY once "
              "in the live driver",
              facts["helper_anchor_count"] == 1 and facts["fails_anchor_count"] == 1
              and not facts["helper_already_present"],
              f"helper anchor at line(s) {facts['helper_anchor_lines']} "
              f"({facts['helper_anchor_count']} hit), counting line "
              f"{facts['fails_anchor']} at line(s) {facts['fails_anchor_lines']} "
              f"({facts['fails_anchor_count']} hit); `settled_casualty_state` absent before the edit")

        acts = adjacency_check(patched_lines)
        # Positional identity, straight from the build (a diff-derived block is deliberately NOT
        # used: `SequenceMatcher` can align an inserted `continue` against an existing one).
        world("patch shape: the landing is a pure INSERTION — 0 lines removed or rewritten — of "
              "exactly TWO blocks, each EQUAL line-for-line to the staged text (helper + its two "
              "blank separator lines at the helper anchor; the guard immediately before the counting "
              "line)",
              facts["lines_removed"] == 0
              and len(facts["_opcodes_raw"]) == 2
              and all(op[0] == "insert" for op in facts["_opcodes_raw"])
              and facts["helper_block_identical_positionally"]
              and facts["guard_block_identical_positionally"],
              f"{facts['lines_inserted']} line(s) inserted, {facts['lines_removed']} removed; "
              f"opcodes {facts['opcodes']}; helper block at lines "
              f"{facts['helper_landed_at_lines']} identical to the staged helper: "
              f"{facts['helper_block_identical_positionally']}; guard block identical to the staged "
              f"insert: {facts['guard_block_identical_positionally']}")

        world("adjacency: the guard sits IMMEDIATELY before the counting line, once, inside the loop",
              acts["guard_block_occurrences"] == 1
              and acts["immediately_before_counting_line"]
              and acts["reference_count_in_patched"] == 1,
              f"guard block found {acts['guard_block_occurrences']}x at line(s) "
              f"{acts['guard_block_lines']}; next line is the counting line: "
              f"{acts['immediately_before_counting_line']}; "
              f"`settled_casualty_state(arm, d)` referenced "
              f"{acts['reference_count_in_patched']}x in the patched text")

        err = _compiles(patched_src, DRIVER)
        world("patch: the patched source COMPILES (checked before the live file is touched)",
              err is None and sha256_text(patched_src) != live_sha,
              "compile() accepted the patched source" if err is None else f"SYNTAX ERROR {err}")

        tmp = Path(tempfile.mkdtemp(prefix="exp014_guard_landing_"))
        copy = tmp / "drive_exp014.py"
        _real_write_text(copy, patched_src)
        outside_writes.append(str(copy))
        same = copy.read_bytes() == DRIVER.read_bytes()
        world("copy: the throwaway copy differs from the live driver and holds the STAGED text "
              "byte-for-byte",
              (not same) and GUARD_HELPER_SRC in patched_src
              and "\n".join(GUARD_INSERT) in patched_src,
              f"copy at {copy} differs from the live driver; the helper and the insert appear in the "
              "patched text exactly as the rehearsal wrote them")

        if apply:
            # Through the WATCHER, so the receipt's own write set names the file it changed (the
            # throwaway copy above deliberately uses the real writer: it is not a store file).
            Path.write_text(DRIVER, patched_src)
            back = DRIVER.read_text()
            world("LANDED: the live driver now holds the patched text byte-for-byte, and it compiles",
                  back == patched_src and _compiles(back, DRIVER) is None,
                  f"driver sha {sha256_text(back)[:12]} (was {live_sha[:12]}), "
                  f"{len(back.splitlines())} lines, re-read identical to the patched text")
        else:
            world("DRY-RUN: the live driver was NOT written",
                  sha256_text(DRIVER.read_text()) == live_sha,
                  f"driver sha still {live_sha[:12]}")

        post = fingerprint()
        unchanged = {k: (pre[k] == post[k]) for k in pre if k != "driver"}
        world("discipline: no live store moved — runner, ledger, counters and recorder store are "
              "byte-identical (the driver is the only file this script may change)",
              all(unchanged.values()),
              " ".join(f"{k}={'same' if v else 'MOVED'}" for k, v in unchanged.items()))

        expected_writes = {str(DRIVER)} if apply else set()
        stray = [w for w in writes if w not in expected_writes]
        world("discipline: every write in this process targeted the driver (or, under --dry-run, "
              "nothing)",
              not stray,
              f"writes during the run: {sorted(set(writes))}")

        if apply:
            poles = live_book_poles()
            Path.write_text = _real_write_text           # stop watching before the receipts
            if "error" in poles:
                world("landed helper: it can be imported and driven on the live book",
                      False, f"child process failed: {poles['error']}")
            else:
                p = poles["poles"]
                world("landed helper on the LIVE book: the two settled casualties are excused, BY NAME",
                      p["R4 d2"]["settled"] is True and p["R4 d13"]["settled"] is True,
                      f"R4 d2 -> {p['R4 d2']}; R4 d13 -> {p['R4 d13']}")
                world("landed helper on the LIVE book: a record-closed draw stays a FAILURE (reason: "
                      "no casualty flag) and an unannounced draw is not excused (reason: no "
                      "announcement) — two DIFFERENT reasons, not one blanket False",
                      p["R4 d1"]["settled"] is False and "WITHOUT the casualty flag" in p["R4 d1"]["why"]
                      and p["R4 d999"]["settled"] is False
                      and "no announcement" in p["R4 d999"]["why"],
                      f"R4 d1 -> {p['R4 d1']}; R4 d999 -> {p['R4 d999']}")
                world("landed helper on the LIVE book: a draw whose LAST announced attempt closed by a "
                      "record is not excused, even though an earlier attempt of the same draw died "
                      "(the superseded-attempt pole) — reason names the missing casualty flag",
                      p["R3 d4"]["settled"] is False
                      and "WITHOUT the casualty flag" in p["R3 d4"]["why"],
                      f"R3 d4 (attempt 1 hand-reconciled at 08:58:20Z, attempt 2 closed by a record) "
                      f"-> {p['R3 d4']}")
                world("landing fidelity: the LANDED helper and the STAGED helper agree on EVERY "
                      "announced identity in the live book — the landing changed no verdict",
                      not poles["disagreements"] and poles["identities"] > 0
                      and poles["helper_present_in_landed_module"],
                      f"{poles['identities']} identities, {len(poles['disagreements'])} "
                      f"disagreement(s) over {poles['book_lines']} ledger lines; helper present in "
                      f"the landed module: {poles['helper_present_in_landed_module']}")
        else:
            Path.write_text = _real_write_text
            poles = {}
    finally:
        Path.write_text = _real_write_text

    post = fingerprint()
    payload = {
        "experiment": "EXP-014",
        "at": STAMP,
        "what": ("the driver abort-policy repair: a no-record draw whose announced pair closed with "
                 "`casualty: True` is a settled provider death, not a driver failure — landed at the "
                 "B2 boundary"),
        "mode": "apply" if apply else "dry-run",
        "landed": apply and not problems,
        "driver": {"path": str(DRIVER.relative_to(LAB)),
                   "sha256_before": pre["driver"], "sha256_after": post["driver"],
                   "contains_helper": "settled_casualty_state" in DRIVER.read_text()},
        "staged_source": {"file": "scripts/rehearse_driver_abort_014.py",
                          "helper_sha256": sha256_text(GUARD_HELPER_SRC),
                          "insert_sha256": sha256_text("\n".join(GUARD_INSERT))},
        "anchors": {k: v for k, v in facts.items() if not k.startswith("_")},
        "live_book_poles": poles,
        "store_fingerprints": {"before": pre, "after": post},
        "writes_during_run": sorted(set(writes)),
        "writes_outside_the_watcher": sorted(set(outside_writes)),
        "write_set_reading": (
            "`writes_during_run` is the WATCHED set: under --dry-run it is empty and the live driver "
            "was not written; under apply it names the driver. `writes_outside_the_watcher` names the "
            "throwaway copy only (a temp file, never a store file). The run this receipt records was "
            "made before that attribution was tightened: its write set printed `[]` while the driver "
            "WAS written through the real writer, which is legible in the before/after shas below. "
            "Named rather than smoothed: the field was under-inclusive, the edit is not in doubt."),
        "worlds": worlds,
        "worlds_total": len(worlds),
        "worlds_passed": sum(1 for w in worlds if w["ok"]),
        "problems": problems,
        "not_proven_here": (
            "the LIVE provider behaviour that produces a casualty is not exercised — no live call is "
            "made; what is proven is the driver's own discrimination and the landed text's identity "
            "with the staged, rehearsed text. The branch is driven end to end (25 worlds incl. the "
            "negative poles) by rehearse_driver_abort_014.py on a copy, not inside a live phase."),
        "next": ("re-verify the dry receipt ($0.00) and the Scientific Kernel, then re-drive "
                 "`--phase b2` for the two settled casualties (R4 d2, d13)."),
    }
    RECEIPT_JSON.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    head = [f"EXP-014 driver abort-policy guard landing — {payload['mode']}",
            f"at {STAMP}; driver sha {pre['driver'][:12]} -> {post['driver'][:12]}",
            f"worlds {payload['worlds_passed']}/{payload['worlds_total']} passed", ""]
    RECEIPT_LOG.write_text("\n".join(head + lines
                                     + ["", f"problems: {problems if problems else 'none'}",
                                        f"receipt: {RECEIPT_JSON.relative_to(LAB)}"]) + "\n")
    print("\n".join(head + lines))
    print(f"\nproblems: {problems if problems else 'none'}")
    print(f"receipt: {RECEIPT_JSON.relative_to(LAB)}")
    if echo:
        pass
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
