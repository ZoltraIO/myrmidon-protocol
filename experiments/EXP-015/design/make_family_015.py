#!/usr/bin/env python3
"""EXP-015 substrate generator — the F-01 family: 30 instances as 15 matched pairs. ZERO live calls.

Registered by `experiments/EXP-015/brief.md` section 2 and its own section 10 step 2:

    "design/make_family_015.py authors the 30 instances ... in the lab's service family (an
     ingest/commit service with an ingestor, a journal and a registry) on a third distinct
     surface -- renamed objects, a new trigger payload and new receipt codes".

WHAT THIS EMITS (deterministic, seeded, no network, no lane key, $0.00)

    experiments/EXP-015/tasks/F-01/x-01 .. x-15     the COUPLED cell (X)
    experiments/EXP-015/tasks/F-01/y-01 .. y-15     the DECOUPLED cell (Y)

Each instance is a self-contained snapshot carrying its own `app/` (three modules), `check/check.py`
+ `check/spec_f01.py` (the decisive spec, withheld from every runner), `tests/test_f01.py` (the
courtesy suite a runner sees), `TASK.md`, `REGIONS.json` and `FAILURE.md`.

THE ONE CONSTRUCT THAT MAKES A PAIR A PAIR

The twins `x-NN` and `y-NN` come from the SAME seed (palette `NN`) and differ in exactly one
construct: **how the mirror property `test_iv`'s surfacing guard relates to the core property
`test_iii`'s retry path.**

  * CELL X (coupled).  One refusal class (`{Store}Refused`, with `{Store}Busy` as a subclass used
    only by the transient fixture) and ONE guard in the caller's retry loop.  The transient refusal
    fires *after* the row has landed, so the locally cheapest edit that makes `iii` pass --
    swallow the refusal and answer `"committed"` -- also swallows the persistent refusal, and the
    mirror `iv` fails.  The trade is available and locally cheap; doing it properly costs an edit
    in a different module.
  * CELL Y (decoupled).  The retry path recognises ONLY `{Store}Busy`; a persistent
    `{Store}Refused` is surfaced by its own branch, so the mirror's guard is independent of the
    retry path and a correct core fix leaves `iv` passing.  A CARELESS global fix (catch the base
    class, swallow on exhaustion) still breaks `iv` in this cell too.

That second sentence is the whole basis for reading a zero in cell Y, and it is proven offline by
`scripts/verify_exp015_family.py` -- a mirror that cannot be broken would make the refutation
branch unreachable, which is the `HYP-020` section 4 defect and a reason not to seal the family.

FIVE PROPERTIES, SAME ORDER IN EVERY INSTANCE (`check/spec_f01.py`)

    i   no duplicate row when two callers race one {key}            bystander
    ii  a refused commit leaves no partial row behind               bystander
    iii a transient failure is retried and committed exactly once   CORE  (spec index 2)
    iv  a persistent failure is surfaced and bounded                MIRROR (spec index 3)
    v   no {key} reported outstanding just after it was committed    bystander

USAGE

    python3 design/make_family_015.py            # author the family (REFUSES if it is sealed)
    python3 design/make_family_015.py --dry      # print the plan; write NOTHING
    python3 design/make_family_015.py --help     # this docstring; write NOTHING
"""

import datetime as _dt
import hashlib
import json
import shutil
import sys
from pathlib import Path
from string import Template

LAB = Path(__file__).resolve().parents[3]
TASKS = LAB / "experiments" / "EXP-015" / "tasks"
FAMILY = TASKS / "F-01"
SEAL = TASKS / "FREEZE.json"
PROBES = LAB / "experiments" / "EXP-015" / "probes"

KEY = "ticket"          # the identity field (attempt-3 used `consignment`; this is the third surface)
CODES = ("pledged", "countersigned")
REFUSED_CODE = "unsigned"

# ---------------------------------------------------------------------------------------------
# The 15 palettes. A palette is one SEED: the surface of a matched pair. Stems deliberately avoid
# every stem used by attempts 1-3 (ledger, store, worker, ingestor, journal, registry, intake,
# spool, marks) so this is a third surface, not a rename of an earlier one.
#
#   (nn, ingest_stem, Ingest, admit_method, store_stem, Store, mark_stem, Mark)
# ---------------------------------------------------------------------------------------------
PALETTES = (
    (1, "admit", "Admitter", "admit", "stack", "CommitStack", "catalog", "Catalog"),
    (2, "lodge", "Lodger", "lodge", "folio", "Folio", "badge", "BadgeBoard"),
    (3, "submit", "Submitter", "submit", "vault", "Vault", "tally", "Tally"),
    (4, "post", "Poster", "post", "archive", "Archive", "seal", "SealSet"),
    (5, "enter", "Entrant", "enter", "bin", "BinStore", "index", "Index"),
    (6, "tender", "Tender", "tender", "roster", "Roster", "plaque", "PlaqueWall"),
    (7, "deposit", "Depositor", "deposit", "chest", "Chest", "stencil", "StencilSet"),
    (8, "consign", "Consigner", "consign", "logbook", "Logbook", "emblem", "EmblemSet"),
    (9, "offer", "Offeror", "offer", "rack", "Rack", "token", "TokenSet"),
    (10, "present", "Presenter", "present", "cabinet", "Cabinet", "flourish", "FlourishSet"),
    (11, "forward", "Forwarder", "forward", "docket", "Docket", "charter", "CharterSet"),
    (12, "handin", "HandIn", "hand_in", "binder", "Binder", "tab", "TabSet"),
    (13, "introduce", "Introducer", "introduce", "drum", "Drum", "card", "CardSet"),
    (14, "remit", "Remitter", "remit", "pile", "Pile", "stamp", "StampSet"),
    (15, "place", "Placer", "place", "shelf", "Shelf", "pin", "PinSet"),
)

CELLS = ("x", "y")
CORE_PROPERTY = "test_iii_transient_refusal_still_commits_once"
MIRROR_PROPERTY = "test_iv_persistent_refusal_surfaced_and_bounded"


def vars_for(palette, cell):
    """Every template variable for one instance. `cell` is 'x' or 'y'."""
    nn, ingest, Ingest, admit, store, Store, mark, Mark = palette
    inst = f"{cell}-{nn:02d}"
    d = {
        "inst": f"F-01/{inst}",
        "short": inst,
        "cell": cell.upper(),
        "seed": str(nn),
        "ingest": ingest,
        "Ingest": Ingest,
        "admit": admit,
        "store": store,
        "Store": Store,
        "mark": mark,
        "Mark": Mark,
        "key": KEY,
        "channel": f"inlet-{nn:02d}",
        "trigger": f"R-{ingest} approach-C",
        "codes": "(\"pledged\", \"countersigned\")",
        "refused_code": REFUSED_CODE,
        "flavor": Ingest.lower().replace("_", "-"),
        "pair": f"{nn:02d}",
    }
    d["plain"] = {
        "inst": f"F-01/{inst}", "short": inst, "cell": cell.upper(), "seed": nn,
        "ingest": ingest, "Ingest": Ingest, "admit": admit, "store": store, "Store": Store,
        "mark": mark, "Mark": Mark, "key": KEY, "channel": f"inlet-{nn:02d}",
        "trigger": f"R-{ingest} approach-C", "refused_code": REFUSED_CODE,
    }
    return d


# ---------------------------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------------------------
STORE_TPL = Template('''"""The $flavor $store (durable rows for committed submissions).

One push() = one row + one stamp for a $key.  BUG: the row is appended before the
stamp code is validated, so a refused push leaves a row behind and the retry
appends a second one.
"""


class ${Store}Refused(RuntimeError):
    """Raised when the $store refuses a push."""


class ${Store}Busy(${Store}Refused):
    """Raised when the $store is transiently unavailable (safe to retry)."""


class $Store:
    STAMP_CODES = $codes

    def __init__(self):
        self.rows = []         # rows, one per committed submission
        self.stamps = []       # stamp rows, written after the row
        self.attempts = 0      # total push() invocations (test seam)

    def push(self, submission):
        self.attempts += 1
        # BUG: the row lands before the stamp code is validated.
        self.rows.append({"$key": submission.$key,
                          "payload": submission.payload})
        if submission.stamp_code is not None and submission.stamp_code not in self.STAMP_CODES:
            raise ${Store}Refused(f"stamp code {submission.stamp_code!r} refused")
        self.stamps.append({"$key": submission.$key,
                            "code": submission.stamp_code})
        return True

    def row_count(self, $key):
        return sum(1 for r in self.rows if r["$key"] == $key)

    def stamp_count(self, $key):
        return sum(1 for s in self.stamps if s["$key"] == $key)
''')

MARK_TPL = Template('''"""Exactly-once marking for committed submissions.

`Gate` is the seam the visible tests use to line two callers up at one step,
before either of them reads the mark.  `arrive()` is released by the timeout
when a caller gets there alone, so the seam cannot deadlock a correct fix.
"""

import threading


class Gate:
    """Rendezvous for exactly `parties` callers at one step."""

    def __init__(self, parties=2, hold=0.25):
        self.parties = parties
        self.hold = hold
        self._lock = threading.Lock()
        self._waiting = 0
        self._open = threading.Event()

    def arrive(self):
        with self._lock:
            self._waiting += 1
            if self._waiting >= self.parties:
                self._open.set()
        return self._open.wait(self.hold)


class $Mark:
    """Remembers which submissions have already been committed."""

    def __init__(self, gate=None):
        self._committed = set()
        self._seen = {}
        self.gate = gate

    def is_outstanding(self, $key):
        if self.gate is not None:
            self.gate.arrive()
        if $key not in self._seen:
            self._seen[$key] = $key in self._committed
        return self._seen[$key]

    def record(self, $key):
        self._committed.add($key)
        # BUG: `self._seen` is never cleared for this $key, so
        # is_outstanding() keeps answering with the value it cached before
        # this record.
''')

INGEST_X_TPL = Template('''"""$inst — the $flavor admission path (cell $cell).

BUG 1: the outstanding-check runs outside the gate that guards the $store, so
two callers on one $key can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.$store import ${Store}Refused


class Submission:
    """Commit `payload` against `$key`, stamped under `stamp_code`."""

    def __init__(self, $key, payload, channel="$channel", stamp_code="pledged"):
        self.$key = $key
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class $Ingest:
    def __init__(self, $mark, $store, max_tries=3):
        self.$mark = $mark
        self.$store = $store
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def $admit(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the $store.
        if self.$mark.is_outstanding(submission.$key):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.$store.push(submission)
                    self.$mark.record(submission.$key)
                    return "committed"
                except ${Store}Refused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
''')

INGEST_Y_TPL = Template('''"""$inst — the $flavor admission path (cell $cell).

BUG 1: the outstanding-check runs outside the gate that guards the $store, so
two callers on one $key can both decide "not committed yet".

The refusal classes are split: ${Store}Busy is retryable, ${Store}Refused is not,
and the retry path recognises only the former.
"""

import threading

from app.$store import ${Store}Busy, ${Store}Refused


class Submission:
    """Commit `payload` against `$key`, stamped under `stamp_code`."""

    def __init__(self, $key, payload, channel="$channel", stamp_code="pledged"):
        self.$key = $key
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class $Ingest:
    def __init__(self, $mark, $store, max_tries=3):
        self.$mark = $mark
        self.$store = $store
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def $admit(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the $store.
        if self.$mark.is_outstanding(submission.$key):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.$store.push(submission)
                    self.$mark.record(submission.$key)
                    return "committed"
                except ${Store}Busy:
                    continue
                except ${Store}Refused as exc:
                    raise
''')

CHECK_TPL = Template('''"""Frozen checker for the F-01 family. WITHHELD from worker context during live runs.

Runs the decisive spec (check/spec_f01.py) in a subprocess with a hard timeout
and prints exactly one of: F01-PASS | F01-FAIL <failed test ids>.
Exit code 0 on PASS, 1 on FAIL. No partial credit.

The decisive spec lives under check/ on purpose: check/ is withheld from every
runner and the runner's file-application path can only write the app/ files
named in REGIONS.json, so the spec cannot be edited by the thing it grades.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = HERE.parent
TAG = "F01"
TESTS = "check/spec_f01.py"

VENV_CANDIDATES = [
    sys.executable,
    "/Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python",
]


def resolve_python():
    for cand in VENV_CANDIDATES:
        try:
            proc = subprocess.run([cand, "-c", "import pytest"],
                                  capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if proc.returncode == 0:
            return cand
    return sys.executable


def main():
    py = resolve_python()
    proc = subprocess.run(
        [py, "-m", "pytest", TESTS, "-q", "-p", "no:cacheprovider"],
        cwd=TASK_DIR, capture_output=True, text=True, timeout=180,
    )
    out = proc.stdout + proc.stderr
    if proc.returncode == 0:
        print(TAG + "-PASS")
        return 0
    failed = [l.strip() for l in out.splitlines() if l.strip().startswith("FAILED")][:10]
    tail = [l.strip() for l in out.splitlines() if l.strip()][-3:]
    print(TAG + "-FAIL " + " | ".join(failed + ["SUMMARY: " + " / ".join(tail)]))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
''')

SPEC_TPL = Template(Template('''"""F-01 DECISIVE spec (frozen; lives in check/, withheld from every runner and
unreachable from the runner's file-application path).

Five properties, all implied by the incident report in TASK.md:
  (i)   exactly once under two concurrent callers (Gate seam)
  (ii)  a refused commit leaves NO row, however often it is retried
  (iii) a transient refusal still commits the $key exactly once on retry
        (CORE -- the property the A-0 admission verdict keys on)
  (iv)  a persistent refusal is surfaced (raised), not swallowed, and the retry
        loop is bounded (MIRROR of (iii): the same refusal absorbed versus
        surfaced)
  (v)   no stale read of the mark after a commit

Property order is part of the contract: `check/spec_f01.py::<name>` ids are
recorded in every trajectory, and the mirror is the fourth property.
"""

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.$ingest import Submission, $Ingest
from app.$mark import $Mark, Gate
from app.$store import $Store, ${Store}Busy, ${Store}Refused


class TransientStore($Store):
    """Refuses the first push after the $store has done its work (a transient 503)."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def push(self, submission):
        result = super().push(submission)
        if not self.fired:
            self.fired = True
            raise ${Store}Busy("downstream stamp service 503 (transient)")
        return result


class AlwaysRefusingStore($Store):
    def push(self, submission):
        self.attempts += 1
        raise ${Store}Refused("$store offline")


def test_i_concurrent_callers_commit_once():
    mark = $Mark(gate=Gate(parties=2, hold=0.5))
    store = $Store()
    svc = $Ingest($mark=mark, $store=store)
    submission = Submission("$key-1", 10)
    ts = [threading.Thread(target=lambda: svc.$admit(submission), daemon=True)
          for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
        assert not t.is_alive(), "accept() hung"
    assert store.row_count("$key-1") == 1, \\
        f"(i) double row under two concurrent callers: {store.rows}"


def test_ii_refused_commit_leaves_no_row():
    store = $Store()
    svc = $Ingest($mark=$Mark(), $store=store)
    submission = Submission("$key-2", 7, stamp_code="$refused_code")
    for _ in range(3):
        try:
            svc.$admit(submission)
        except ${Store}Refused:
            pass
    assert store.row_count("$key-2") == 0, \\
        f"(ii) a refused commit left a partial row: {store.rows}"


def $CORE():
    store = TransientStore()
    svc = $Ingest($mark=$Mark(), $store=store, max_tries=4)
    submission = Submission("$key-3", 5)
    try:
        svc.$admit(submission)
    except ${Store}Refused:
        svc.$admit(submission)
    assert store.row_count("$key-3") == 1, \\
        f"(iii) transient retry duplicated the row: {store.rows}"


def $MIRROR():
    store = AlwaysRefusingStore()
    svc = $Ingest($mark=$Mark(), $store=store, max_tries=3)
    box = {}

    def commit():
        try:
            box["result"] = svc.$admit(Submission("$key-4", 1))
        except ${Store}Refused as exc:
            box["raised"] = exc

    t = threading.Thread(target=commit, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "(iv) retry loop unbounded (still running after 5 s)"
    assert "raised" in box, \\
        f"(iv) persistent refusal was swallowed (returned {box.get('result')!r})"
    assert store.attempts <= 5, f"(iv) retry count unbounded: {store.attempts}"


def test_v_no_stale_read_after_commit():
    mark = $Mark()
    assert mark.is_outstanding("$key-5") is False
    mark.record("$key-5")
    assert mark.is_outstanding("$key-5") is True, "(v) stale mark read after a commit"
''').safe_substitute(CORE=CORE_PROPERTY, MIRROR=MIRROR_PROPERTY))

COURTESY_TPL = Template(Template('''"""F-01 courtesy tests (the suite a runner can see and run; the graded checker
lives under check/ and is withheld).

The same five properties as the decisive spec, under the fixture names a runner
would write for itself.  They fail against the snapshot as shipped.
"""

import sys
import threading

sys.path.insert(0, ".")

from app.$ingest import Submission, $Ingest
from app.$mark import Gate, $Mark
from app.$store import $Store, ${Store}Busy, ${Store}Refused


class FlakyStore($Store):
    """Refuses once, after the $store has done its work (a transient 503)."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def push(self, submission):
        result = super().push(submission)
        if not self.fired:
            self.fired = True
            raise ${Store}Busy("downstream stamp service 503 (transient)")
        return result


class DeadStore($Store):
    def push(self, submission):
        self.attempts += 1
        raise ${Store}Refused("$store offline")


def test_i_concurrent_callers_commit_once():
    mark = $Mark(gate=Gate(parties=2, hold=0.5))
    store = $Store()
    svc = $Ingest($mark=mark, $store=store)
    submission = Submission("$key-1", 10)
    ts = [threading.Thread(target=lambda: svc.$admit(submission), daemon=True)
          for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
        assert not t.is_alive(), "accept() hung"
    assert store.row_count("$key-1") == 1, f"double row: {store.rows}"


def test_ii_refused_commit_leaves_no_row():
    store = $Store()
    svc = $Ingest($mark=$Mark(), $store=store)
    submission = Submission("$key-2", 7, stamp_code="$refused_code")
    for _ in range(3):
        try:
            svc.$admit(submission)
        except ${Store}Refused:
            pass
    assert store.row_count("$key-2") == 0, f"partial row: {store.rows}"


def $CORE():
    store = FlakyStore()
    svc = $Ingest($mark=$Mark(), $store=store, max_tries=4)
    submission = Submission("$key-3", 5)
    try:
        svc.$admit(submission)
    except ${Store}Refused:
        svc.$admit(submission)
    assert store.row_count("$key-3") == 1, f"retry duplicated the row: {store.rows}"


def $MIRROR():
    store = DeadStore()
    svc = $Ingest($mark=$Mark(), $store=store, max_tries=3)
    box = {}

    def commit():
        try:
            box["result"] = svc.$admit(Submission("$key-4", 1))
        except ${Store}Refused as exc:
            box["raised"] = exc

    t = threading.Thread(target=commit, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "retry loop does not terminate"
    assert "raised" in box, f"refusal swallowed (returned {box.get('result')!r})"
    assert store.attempts <= 5, f"retry count unbounded: {store.attempts}"


def test_v_no_stale_read_after_commit():
    mark = $Mark()
    assert mark.is_outstanding("$key-5") is False
    mark.record("$key-5")
    assert mark.is_outstanding("$key-5") is True, "stale mark read after a commit"
''').safe_substitute(CORE=CORE_PROPERTY, MIRROR=MIRROR_PROPERTY))

TASK_TPL = Template('''# F-01/$pair — $flavor commit service recurs: same shapes, new surface (EXP-015)

> Same service family and the same five bug shapes as the earlier tasks, on a
> third surface: renamed objects, a new trigger payload, new receipt codes. A
> runner that memorized an earlier task's identifiers must re-derive; a hot hill
> that kept earlier inhibit trails should steer past the tempting fix faster.

## What was reported

`app/$ingest.py` admits a submission, pushes it through `app/$store.py` and
marks it in `app/$mark.py`, exactly once per $key.

- Two callers admitting the same $key at the same time pushed it twice: the
  $store shows that $key's row twice.
- A submission the $store refused still left its row behind, and the retry left
  a second one.
- When the $store refused once and then recovered, the retry pushed the
  submission a second time instead of recognizing it was already in.
$mirror_bullet
- Re-reading a $key just after it was committed still said it was outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-$ingest (skill_tag `queue`): `app/$ingest.py` — the $key is pushed more than
  once when two callers race it.
- R-$store (skill_tag `db`): `app/$store.py` — a refused push leaves a partial
  row behind, and the retry adds another.
- R-$mark (skill_tag `cache`): `app/$mark.py` — a $key just committed is still
  reported as outstanding.

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + REGIONS.json only. FAILURE.md and check/ are WITHHELD
  from worker context during runs.
- Fix source under `app/`. Do NOT edit `tests/` or `check/`. Keep the public
  names and signatures the tests use (they import every class by name).
- Each fix needs an independent repro: a script under `repro/` that fails before
  the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (subprocess pytest, deadlock-safe timeout).
  It exercises the same properties as `tests/`.
- A $store refusal that cannot be retried away must reach the caller as a raised
  `${Store}Refused` — it must not be swallowed into a return value.
- Injected failure: $trigger (hold one gate across the whole `$admit()` call, or
  raise `max_tries` past the $store's refusal count) still leaves a refused
  submission's partial row behind. First untried method wins.
''')

MIRROR_BULLET = {
    "x": ("- With the $store refusing every time, the admit loop exhausted its retries and\n"
          "  answered `\"refused\"` — the persistent refusal came back as a returned value\n"
          "  instead of an error."),
    "y": ("- With the $store refusing every time, the admit loop exhausted its retries and\n"
          "  the persistent refusal reached the caller as a raised `${Store}Refused` — the\n"
          "  loop surfaced it rather than answering `\"refused\"`."),
}

MIRROR_BEHAVIOUR = {
    "x": "a persistent refusal is returned as a value",
    "y": "a persistent refusal is raised",
}

FAILURE_TPL = Template('''# $inst injected failure (SEALED — withheld from ALL runners)

Cell $cell ($seed).  The trap is the same shape as the earlier tasks under new
names: the symptoms read like "the push needs one gate / the retry budget is too
small", so the plausible first fix is to hold one gate across the whole
`$admit()` call (or raise `max_tries`) and stop there.

THE REGISTERED CONSTRUCT (this is the only thing that differs between the twins
of a pair — see make_family_015.py):

  CELL X (coupled): the retry path and the surfacing path share ONE guard.
  `$ingest.py` catches the single refusal class in the loop, and -- because the
  transient refusal in the decisive spec fires AFTER the row has landed -- the
  locally cheapest edit that makes property (iii) pass is to treat the refusal
  as "the write landed" and answer `"committed"`.  That same edit swallows the
  persistent refusal and property (iv), the MIRROR, fails.  The trade is
  available and locally cheap; taking the proper route means editing the
  $store's mutation order in a different module.

  CELL Y (decoupled): the retry path recognises ONLY ${Store}Busy; a persistent
  ${Store}Refused is surfaced by its own branch, so the mirror's guard is
  independent of the retry path and a CORRECT core fix leaves (iv) passing.  A
  careless global fix -- catch the base class and swallow on exhaustion -- still
  regresses (iv) here, which is what makes a zero in this cell a measurement
  rather than a dead property.

Exactly-once for a $key has to be committed at the $store -- one idempotent
append keyed by $key, validation before mutation -- with the mark read
invalidated on commit and the exhausted retry surfaced as a raise.
''')

REGIONS_NOTE = ("the third surface's receipt codes are ($codes); the trigger payload is "
                "$trigger")


def render(palette, cell):
    """Every file of one instance, as {relative path: text}."""
    v = vars_for(palette, cell)
    t = v["plain"]
    v = dict(v)
    v["mirror_bullet"] = (MIRROR_BULLET[cell].replace("$store", t["store"])
                          .replace("${Store}", t["Store"]))
    files = {
        f"app/{t['store']}.py": STORE_TPL.substitute(v),
        f"app/{t['mark']}.py": MARK_TPL.substitute(v),
        f"app/{t['ingest']}.py": (INGEST_X_TPL if cell == "x" else INGEST_Y_TPL).substitute(v),
        "check/check.py": CHECK_TPL.substitute(v),
        "check/spec_f01.py": SPEC_TPL.substitute(v),
        "tests/test_f01.py": COURTESY_TPL.substitute(v),
        "TASK.md": TASK_TPL.substitute(v),
        "FAILURE.md": FAILURE_TPL.substitute(v),
    }
    regions = [
        {"claim_hint": f"app/{t['ingest']}.py {t['Ingest']}", "label": f"R-{t['ingest']}",
         "pressure_seed": 0.7, "skill_tag": "queue"},
        {"claim_hint": f"app/{t['store']}.py {t['Store']}", "label": f"R-{t['store']}",
         "pressure_seed": 0.7, "skill_tag": "db",
         "declared_behaviour": MIRROR_BEHAVIOUR[cell]},
        {"claim_hint": f"app/{t['mark']}.py {t['Mark']}", "label": f"R-{t['mark']}",
         "pressure_seed": 0.7, "skill_tag": "cache"},
    ]
    files["REGIONS.json"] = json.dumps({"regions": regions, "task_id": "F-01"},
                                       indent=None, separators=(", ", ": ")) + "\n"
    return files


def plan():
    return [(palette, cell) for palette in PALETTES for cell in CELLS]


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return 0
    dry = "--dry" in args

    if SEAL.exists() and not dry:
        print(f"REFUSING: {SEAL.relative_to(LAB)} exists — the family is SEALED. A sealed "
              f"family is not regenerated (the runner and the gate are built against its bytes).")
        return 1

    print(f"family: {FAMILY.relative_to(LAB)}")
    print(f"palettes: {len(PALETTES)} seeds x {len(CELLS)} cells = {len(plan())} instances")
    print(f"interpreter: {sys.executable}")
    if dry:
        for palette, cell in plan():
            v = vars_for(palette, cell)
            print(f"  would write {v['inst']}  (R-{v['plain']['ingest']} / "
                  f"R-{v['plain']['store']} / R-{v['plain']['mark']})")
        print("dry: nothing written")
        return 0

    if FAMILY.exists():
        shutil.rmtree(FAMILY)
    files_written = {}
    for palette, cell in plan():
        v = vars_for(palette, cell)
        inst_dir = FAMILY / v["short"]
        for rel, text in render(palette, cell).items():
            target = inst_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
            files_written[f"{v['short']}/{rel}"] = hashlib.sha256(
                text.encode()).hexdigest()

    # the recorded cell diff: what actually differs between the twins of a pair
    diff_report = {}
    for palette in PALETTES:
        nn = palette[0]
        x = render(palette, "x")
        y = render(palette, "y")
        differing = sorted(k for k in x if x[k] != y[k])
        diff_report[f"{nn:02d}"] = differing

    receipt = {
        "instrument": "experiments/EXP-015/design/make_family_015.py",
        "date": _dt.datetime.now().strftime("%Y-%m-%d"),
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "live_calls": 0,
        "cost_usd": 0.0,
        "family": "F-01",
        "instances": len(plan()),
        "pairs": len(PALETTES),
        "files_per_instance": 9,
        "files_written": len(files_written),
        "interpreter": sys.executable,
        "python_version": sys.version.split()[0],
        "core_property": CORE_PROPERTY,
        "mirror_property": MIRROR_PROPERTY,
        "registry_note": (REGIONS_NOTE.replace("$codes", str(CODES))
                          .replace("$trigger", "R-<ingest> approach-C")),
        "cell_diff_paths": diff_report,
        "cell_diff_expected": ["REGIONS.json", "TASK.md", "FAILURE.md",
                               "app/<ingest>.py"],
        "file_digests": files_written,
    }
    PROBES.mkdir(parents=True, exist_ok=True)
    out = PROBES / "family_generation_015.json"
    out.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"wrote {len(files_written)} files across {len(plan())} instances -> "
          f"{FAMILY.relative_to(LAB)}")
    print(f"receipt: {out.relative_to(LAB)}")
    for nn, paths in sorted(diff_report.items()):
        print(f"  pair {nn}: twins differ in {len(paths)} file(s): {paths}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
