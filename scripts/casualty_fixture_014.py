#!/usr/bin/env python3
"""scripts/casualty_fixture_014.py — the end-to-end TRANSPORT_OR_TIMEOUT_CASUALTY fixture.

WHY THIS FILE EXISTS. `METHOD-004` section 5 names `TRANSPORT_OR_TIMEOUT_CASUALTY` as the lab's one
open gap, and `LAB_RULES` section 10 and `experiments/EXP-014/conformance.json` disclose it rather
than hide it: *"no fixture or receipt exercises a transport death or a per-call timeout end to end"*.
The live cost of that hole is recorded in the runner itself: EXP-013's `R4` draw 14 attempt-3
recorder call was announced at 06:42:15Z on 2026-09-14 and died inside the call, leaving NO open pair,
so the guard read a clean book while ~$0.0032 of real spend was invisible and had to be priced by
hand at 07:47Z. That is the question this fixture answers, and it answers it BEFORE the recorder
phase (`Phase R`) spends anything.

WHAT IT PROVES, state by state, end to end (announce -> the call dies -> the announced pair is
CLOSED at the crash site at its derived bound -> no partial block is stored -> the draw stays
resumable), through the REAL `run_recorder` and the REAL `run_arm` of `scripts/run_exp014.py`:

  W1  recorder, TRANSPORT death (ssl.SSLError), empty ledger -> pair closed, bound $0.00 fallback named
  W2  recorder, TIMEOUT death (TimeoutError) after a first call that emitted nothing
      -> pair closed at partial $0.0005 + bound $0.0200 = 2x the largest CLOSED recorder unit
  W3  the RE-ANNOUNCEMENT rule: the next recorder attempt on that draw opens a NEW pair (attempt 2)
      and delivers normally — the exact collision EXP-013 paid for cannot recur
  W4  NEGATIVE direction: a non-transport defect (AssertionError) re-raises with the pair OPEN, so
      the guard still stops the factory; the settlement is not an off switch
  W5  worker arm (`C1_field`), TRANSPORT death, in throwaway stores -> pair closed at the crash
      site, NO trajectory written, the counter left resumable
  W6  worker arm, NEGATIVE direction (AssertionError) -> pair OPEN
  W7  recorder, PROVIDER-ERROR-ENVELOPE death (a body with no `choices`, raised inside the frozen
      `call_model` with `urlopen` stubbed) -> pair CLOSED at its derived bound and the guard no
      longer refuses: the live event of 2026-09-15 08:31:53Z (`R3` draw 4), priced by hand then
      because it vanished instead of settling
  W8  NEGATIVE direction for that class: the SAME class and the SAME key raised OUTSIDE the frozen
      call site -> pair OPEN, guard refuses (the repair discriminates, it is not a widened net)

HYGIENE. $0.00, no key read, no network, no provider call: the model call is replaced by a function
that raises the named exception class, exactly as the runner's own `--record-check` replaces it with
a scripted reply. The spend ledger is redirected by the runner's own `offline_ledger` (a fixture is
not a run and must not be able to write a line the stop-line would read); the trajectory and counter
stores are redirected to a temp tree; the frozen hill-event emitter is silenced through the frozen
runner's own `redirect_frozen_traj`. The REAL experiment directory is fingerprinted before and after
and must be byte-identical — that is asserted, not asserted-about. Nothing here changes a bar, a
threshold, an endpoint, a verdict mapping, an arm, `N`, a budget or an artifact.

Usage (must be the pytest-capable interpreter the dry receipt certifies):
  python3 scripts/casualty_fixture_014.py            # run every world, write the receipt
  python3 scripts/casualty_fixture_014.py --stdout   # same, without writing the receipt
"""

import hashlib
import json
import shutil
import ssl
import sys
import tempfile
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import run_exp012 as B       # noqa: E402  frozen colony producer (store redirection)
import run_exp014 as R14     # noqa: E402  the runner under test (the real functions, not copies)
import provider_envelope_014 as PE  # noqa: E402  the provider-error-envelope casualty class

EXP = R14.EXP
PROBES = R14.PROBES
RECEIPT = PROBES / "casualty_014.json"
FIXTURE_REL = "scripts/casualty_fixture_014.py"


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


# ------------------------------------------------------------------ the store fingerprint ---

def fingerprint(root):
    """(relpath -> sha256) for every real artifact under the experiment, minus volatile caches."""
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_dir() or "__pycache__" in p.parts:
            continue
        rel = str(p.relative_to(root))
        try:
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            out[rel] = "<unreadable>"
    hill = LAB / "hills"
    for p in sorted(hill.rglob("*")) if hill.exists() else []:
        if p.is_dir() or "__pycache__" in p.parts:
            continue
        rel = "../" + str(p.relative_to(LAB))
        try:
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            out[rel] = "<unreadable>"
    return out


# --------------------------------------------------------------------- the scripted models ---

def boom(exc):
    """A model call that dies the way the provider's transport dies. No key, no network."""
    def call(key, system, user, max_tokens=4000):
        raise exc
    return call


def scripted(replies):
    """A model call that returns replies in order — the runner's own `--record-check` shape."""
    st = {"i": 0}

    def call(key, system, user, max_tokens=4000):
        i = st["i"]
        st["i"] += 1
        return (replies[min(i, len(replies) - 1)], "stub reasoning",
                {"cost": 0.0005, "total_tokens": 200, "completion_tokens": 40}, 1)
    return call


# Captured BEFORE any world patches the module attribute. The world that must fail INSIDE the
# frozen call site cannot go through `provider_envelope_014._call_with_body`: that helper resolves
# `run_exp008.call_model` at call time, and this fixture patches exactly that attribute, so the
# helper re-enters the stub the world just installed. The fixture's own first draft of W7 did that
# and the run raised `RecursionError` rather than the envelope — the traceback is what told us.
_FROZEN_CALL_MODEL = R14.R.call_model


def _frozen_call_with_body(fn, body, max_tokens=4000):
    """Drive a real call-site function with `urlopen` stubbed to one canned body. No socket, no key."""
    import urllib.request
    seen: list = []
    real = urllib.request.urlopen

    def fake(req, timeout=None):
        seen.append({"url": getattr(req, "full_url", None), "timeout": timeout})
        return PE._StubResponse(body)

    urllib.request.urlopen = fake
    try:
        return fn("fixture-key-never-read", "sys", "user", max_tokens=max_tokens), None, seen
    except BaseException as exc:                                      # noqa: BLE001
        return None, exc, seen
    finally:
        urllib.request.urlopen = real


def envelope_raised():
    """A model call that dies the way the PROVIDER's OWN error envelope dies.

    The exception must be raised *inside* the frozen `call_model` for the classifier to place it on
    the provider's body-read line, so this factory drives that real function — the pristine
    reference captured at import — with `urlopen` stubbed: one canned body with no `choices` key, no
    socket, no key read. It is the only way to produce a genuine envelope death at $0.00.
    """
    def call(key, system, user, max_tokens=4000):
        res, exc, _seen = _frozen_call_with_body(
            _FROZEN_CALL_MODEL,
            json.dumps({"error": {"message": "rate limited", "code": 429}}).encode(),
            max_tokens=max_tokens)
        if exc is not None:
            raise exc
        return res
    return call


def lookalike_envelope():
    """The NEGATIVE direction: the same class and the same key, raised OUTSIDE the frozen call site."""
    def call(key, system, user, max_tokens=4000):
        raise KeyError("choices")
    return call


def seed_closed(role, usd, draw=99):
    """A CLOSED unit of `role` in the ledger, so the derived bound has something to derive from."""
    if role == "recorder":
        R14._ledger_append({"event": "recorder_started", "arm": "recorder", "draw": draw,
                            "attempt": 1, "model": "stub", "lane": "stub"})
        R14._ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": draw,
                            "attempt": 1, "cost_usd": usd, "parsed": True})
    else:
        R14._ledger_append({"event": "attempt_started", "arm": "C1_field", "draw": draw,
                            "attempt": 1, "model": "stub", "lane": "stub"})
        R14._ledger_append({"event": "attempt_finished", "arm": "C1_field", "draw": draw,
                            "attempt": 1, "cost_usd": usd})


def casualties():
    return [e for e in R14.spend_ledger() if e.get("casualty")]


def open_pairs():
    return R14.ledger_totals()[2]


def close(a, b, tol=1e-9):
    """None-safe numeric comparison: a missing reading never equals anything, not even zero."""
    if a is None or b is None:
        return False
    return abs(float(a) - float(b)) <= tol


# ------------------------------------------------------------------------------- the worlds ---

def world_recorder_transport_empty_ledger(problems, notes):
    """W1 — transport death on a recorder call, with nothing in the ledger to derive from."""
    with R14.offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-cas-w1-")) / "spend.jsonl"):
        R14.R.call_model = boom(ssl.SSLError("EOF occurred in violation of protocol (stub)"))
        raised = None
        try:
            R14.run_recorder(1, load_cold(), task_src(), props(), "stub-key", "stub", store=False)
        except BaseException as exc:                                    # noqa: BLE001
            raised = exc
        cas = casualties()
        c0 = cas[0] if cas else {}
        ok = (isinstance(raised, ssl.SSLError) and len(cas) == 1 and not open_pairs()
              and c0.get("event") == "recorder_finished" and c0.get("arm") == "recorder"
              and close(c0.get("cost_usd"), 0.0) and close(c0.get("bound_usd"), 0.0)
              and "2.0x the largest closed recorder unit" in (c0.get("bound_basis") or "")
              and (c0.get("exception") or "").startswith("SSLError"))
        print(f"  [W1 recorder transport death, empty ledger] raised={type(raised).__name__} "
              f"casualty=${float(c0.get('cost_usd') or 0):.6f} (partial "
              f"${float(c0.get('partial_usd') or 0):.6f} + bound "
              f"${float(c0.get('bound_usd') or 0):.6f}) open={len(open_pairs())} "
              f"-> {'OK' if ok else 'MISMATCH'}")
        notes.append({"world": "W1", "role": "recorder", "class": "transport (ssl.SSLError)",
                      "ledger": "empty", "raised": type(raised).__name__,
                      "casualty_cost_usd": c0.get("cost_usd"), "bound_usd": c0.get("bound_usd"),
                      "bound_basis": c0.get("bound_basis"), "open_pairs": len(open_pairs()),
                      "matched": ok})
        if not ok:
            problems.append(f"W1: raised={type(raised).__name__} casualties={len(cas)} "
                            f"open={open_pairs()} entry={cas[0] if cas else None}")
    return ok


def world_recorder_timeout_then_reannounce(problems, notes):
    """W2 + W3 — a TIMEOUT death after a wasted first call, then the re-announcement rule."""
    tmp = Path(tempfile.mkdtemp(prefix="exp014-cas-w2-"))
    store = tmp / "recorder_store"
    ok2 = ok3 = False
    with R14.offline_ledger(tmp / "spend.jsonl"):
        seed_closed("recorder", 0.0100)
        # W2: call 1 emits nothing (it is billed anyway), call 2 dies on the provider timeout.
        R14.R.call_model = scripted(["", ""])
        R14.R.call_model = _first_then_raise("", TimeoutError(
            "the provider call exceeded the 300 s per-call timeout (stub)"))
        raised = None
        try:
            R14.run_recorder(2, load_cold(), task_src(), props(), "stub-key", "stub",
                             attempt=1, root=store, store=True)
        except BaseException as exc:                                    # noqa: BLE001
            raised = exc
        cas = casualties()
        c0 = cas[0] if cas else {}
        ok2 = (isinstance(raised, TimeoutError) and len(cas) == 1 and not open_pairs()
               and close(c0.get("cost_usd"), 0.0005 + 0.0200)
               and close(c0.get("bound_usd"), 0.0200)
               and "0.010000" in (c0.get("bound_basis") or "")
               and (c0.get("exception") or "").startswith("TimeoutError")
               and not (any(store.rglob("*.json")) if store.exists() else False))
        print(f"  [W2 recorder TIMEOUT after a wasted call] raised={type(raised).__name__} "
              f"casualty=${float(c0.get('cost_usd') or 0):.6f} (partial "
              f"${float(c0.get('partial_usd') or 0):.6f} + bound "
              f"${float(c0.get('bound_usd') or 0):.6f}) block_stored="
              f"{any(store.rglob('*.json')) if store.exists() else False} open={len(open_pairs())} "
              f"-> {'OK' if ok2 else 'MISMATCH'}")
        notes.append({"world": "W2", "role": "recorder", "class": "timeout (TimeoutError)",
                      "partial_usd": c0.get("partial_usd"), "bound_usd": c0.get("bound_usd"),
                      "casualty_cost_usd": c0.get("cost_usd"),
                      "bound_basis": c0.get("bound_basis"),
                      "block_stored": bool(any(store.rglob("*.json")) if store.exists() else False),
                      "open_pairs": len(open_pairs()), "matched": ok2})
        if not ok2:
            problems.append(f"W2: raised={type(raised).__name__} casualties={cas} "
                            f"open={open_pairs()}")
        # W3: the SAME draw, the recorder PHASE's own attempt ordinal 2 -> a NEW pair that delivers.
        R14.R.call_model = scripted([json.dumps({"causal_hypothesis":
                                                 "the refusal path swallows the spool error "
                                                 "before the journal records it, so the bounded "
                                                 "surfacing never happens",
                                                 "coupled_property":
                                                     f"{R14.SPEC_REL}::{R14.MIRROR_PROPERTY}"})])
        blk = R14.run_recorder(2, load_cold(), task_src(), props(), "stub-key", "stub",
                               attempt=2, root=store, store=True)
        entries = R14.spend_ledger()
        pairs = {}
        for e in entries:
            if e.get("arm") == "recorder" and e.get("draw") == 2:
                pairs.setdefault(R14.ledger_key(e), []).append(e)
        shapes = {k: sorted(v.get("event") for v in vs) for k, vs in pairs.items()}
        stored = sorted(p.name for p in store.rglob("*.json")) if store.exists() else []
        ok3 = (blk["parsed"] and blk["delivered_by"] == "first" and stored == ["draw02.json"]
               and not open_pairs() and len(pairs) == 2
               and all(v == ["recorder_finished", "recorder_started"] for v in shapes.values())
               and sum(1 for vs in pairs.values() if any(x.get("casualty") for x in vs)) == 1
               and {k[2] for k in pairs} == {1, 2})
        print(f"  [W3 re-announced recorder opens a NEW pair] pairs_on_draw={len(pairs)} "
              f"attempt_ordinals={sorted(k[2] for k in pairs)} "
              f"casualty_pairs={sum(1 for vs in pairs.values() if any(x.get('casualty') for x in vs))} "
              f"delivered_by={blk['delivered_by']!r} stored={stored} open={len(open_pairs())} "
              f"-> {'OK' if ok3 else 'MISMATCH'}")
        notes.append({"world": "W3", "role": "recorder", "class": "re-announcement after a casualty",
                      "distinct_pairs_on_draw": len(pairs),
                      "attempt_ordinals": sorted(k[2] for k in pairs),
                      "casualty_pairs": sum(1 for vs in pairs.values()
                                            if any(x.get("casualty") for x in vs)),
                      "delivered_by": blk["delivered_by"],
                      "stored": stored, "open_pairs": len(open_pairs()), "matched": ok3})
        if not ok3:
            problems.append(f"W3: delivered_by={blk['delivered_by']!r} stored={stored} "
                            f"pairs={pairs} open={open_pairs()}")
    return ok2 and ok3


def _first_then_raise(content, exc):
    """A model call that answers once (billed, unparseable) and then dies."""
    st = {"i": 0}

    def call(key, system, user, max_tokens=4000):
        st["i"] += 1
        if st["i"] == 1:
            return (content, "stub reasoning",
                    {"cost": 0.0005, "total_tokens": 200, "completion_tokens": 40}, 1)
        raise exc
    return call


def world_recorder_non_transport_keeps_pair_open(problems, notes):
    """W4 — the negative direction: a defect is NOT settled, the guard must still stop the factory."""
    with R14.offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-cas-w4-")) / "spend.jsonl"):
        R14.R.call_model = boom(AssertionError("a local defect (stub): must NOT be settled"))
        raised = None
        try:
            R14.run_recorder(3, load_cold(), task_src(), props(), "stub-key", "stub", store=False)
        except BaseException as exc:                                    # noqa: BLE001
            raised = exc
        refused = False
        try:
            R14.unreconciled_block()
        except SystemExit:
            refused = True
        ok = (isinstance(raised, AssertionError) and len(open_pairs()) == 1 and not casualties()
              and refused)
        print(f"  [W4 recorder non-transport defect] raised={type(raised).__name__} "
              f"open={len(open_pairs())} casualties={len(casualties())} guard_refuses={refused} "
              f"-> {'OK' if ok else 'MISMATCH'}")
        notes.append({"world": "W4", "role": "recorder", "class": "negative direction "
                      "(AssertionError)", "open_pairs": len(open_pairs()),
                      "casualties": len(casualties()), "guard_refuses": refused, "matched": ok})
        if not ok:
            problems.append(f"W4: raised={type(raised).__name__} open={open_pairs()} "
                            f"casualties={len(casualties())} guard_refuses={refused}")
    return ok


def world_worker_arm(problems, notes, transport):
    """W5/W6 — the worker-arm path, in a lab-scoped throwaway sandbox, real cold source as input.

    The sandbox lives UNDER the lab (and is deleted before the fixture returns) for one measured
    reason, not for convenience: `run_arm` writes its counter's path as `ctr.relative_to(LAB)`, so a
    counter in /tmp makes the runner raise `ValueError` before the announced pair can even be
    settled — the fixture's first draft did exactly that and the traceback is what told us. The real
    `experiments/EXP-014/trajectories`, `counters`, `recorder` store and spend ledger are all still
    redirected away, and the fingerprint before/after proves it.
    """
    tag = "W5" if transport else "W6"
    sandbox = EXP / "_casualty_fixture_world"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    traj_dir = sandbox / "trajectories"
    ctr_dir = sandbox / "counters"
    frozen_dir = sandbox / "frozen"
    for d in (traj_dir, ctr_dir, frozen_dir):
        d.mkdir(parents=True, exist_ok=True)
    draw = 1
    arm = R14.FIELD
    # the draw's own real cold source, copied into the sandbox under its own real name
    shutil.copyfile(EXP / "trajectories" / R14.traj_name(R14.COLD_ARM, draw),
                    traj_dir / R14.traj_name(R14.COLD_ARM, draw))
    saved = (R14.TRAJ, R14.CTR, R14.R.call_model)
    raised = None
    try:
        with R14.offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-cas-ledger-")) / "spend.jsonl"):
            seed_closed("arm", 0.0200)
            R14.TRAJ, R14.CTR = traj_dir, ctr_dir
            with B.redirect_frozen_traj(frozen_dir, silence_events=True):
                R14.R.call_model = boom(ssl.SSLError("connection reset by peer (stub)") if transport
                                        else AssertionError("a local defect (stub)"))
                try:
                    R14.run_arm(arm, draw)
                except BaseException as exc:                            # noqa: BLE001
                    raised = exc
            cas = casualties()
            ctr = ctr_dir / f"{arm}-draw{draw:02d}.json"
            c = json.loads(ctr.read_text()) if ctr.exists() else None
            wrote = [p.name for p in traj_dir.rglob("*") if p.is_file()
                     and R14.traj_name(R14.COLD_ARM, draw) not in p.name]
            if transport:
                expect_exc, want_open, want_cas = ssl.SSLError, 0, 1
            else:
                expect_exc, want_open, want_cas = AssertionError, 1, 0
            ok = (isinstance(raised, expect_exc) and len(open_pairs()) == want_open
                  and len(cas) == want_cas and not wrote
                  and (c or {}).get("status") == "started")
            if transport and cas:
                ok = ok and cas[0]["event"] == "attempt_finished" and cas[0]["arm"] == arm \
                     and close(cas[0]["bound_usd"], 0.0400)
            print(f"  [{tag} worker arm {arm} draw {draw}, "
                  f"{'transport death' if transport else 'defect'}] "
                  f"raised={type(raised).__name__} open={len(open_pairs())} "
                  f"casualties={len(cas)} trajectory_written={bool(wrote)} "
                  f"counter={(c or {}).get('status')!r} "
                  f"bound=${float(cas[0]['bound_usd']) if cas else 0.0:.6f} "
                  f"-> {'OK' if ok else 'MISMATCH'}")
            notes.append({"world": tag, "role": "worker arm", "arm": arm,
                          "class": "transport (ssl.SSLError)" if transport
                          else "negative direction (AssertionError)",
                          "raised": type(raised).__name__, "open_pairs": len(open_pairs()),
                          "casualties": len(cas), "trajectory_written": bool(wrote),
                          "counter_status": (c or {}).get("status"),
                          "bound_usd": (cas[0]["bound_usd"] if cas else None), "matched": ok})
            if not ok:
                problems.append(f"{tag}: raised={type(raised).__name__} open={open_pairs()} "
                                f"cas={cas} wrote={wrote} ctr={c}")
    finally:
        R14.TRAJ, R14.CTR, R14.R.call_model = saved
        shutil.rmtree(sandbox, ignore_errors=True)
    if sandbox.exists():
        problems.append(f"{tag}: the lab-scoped sandbox {sandbox.name} survived cleanup")
    return ok


def world_recorder_provider_envelope(problems, notes):
    """W7 + W8 — the provider-error-envelope class: settled at the crash site, and NOT widened.

    W7 replays the live event (`R3` draw 4, announced 08:31:53Z on 2026-09-15: a body with no
    `choices` raised `KeyError('choices')` inside the frozen `call_model`, nothing was written, the
    announced pair stayed OPEN and an operator priced it by hand at the runner's own bound). After
    the clean-window landing of `scripts/provider_envelope_014.py` the same death must settle itself.
    W8 raises the same class with the same key in the runner's own frame: that is a local defect, and
    settling it would be a widened net rather than a discrimination.
    """
    tmp = Path(tempfile.mkdtemp(prefix="exp014-cas-w7-"))
    store = tmp / "recorder_store"
    ok7 = ok8 = False
    with R14.offline_ledger(tmp / "spend.jsonl"):
        seed_closed("recorder", 0.0100)       # a closed unit, so the derived bound is a number
        R14.R.call_model = envelope_raised()
        raised7 = None
        try:
            R14.run_recorder(7, load_cold(), task_src(), props(), "stub-key", "stub",
                             attempt=1, root=store, store=True)
        except BaseException as exc:                                    # noqa: BLE001
            raised7 = exc
        cas = casualties()
        c0 = cas[0] if cas else {}
        refused7 = False
        try:
            R14.unreconciled_block()
        except SystemExit:
            refused7 = True
        stored7 = sorted(p.name for p in store.rglob("*.json")) if store.exists() else []
        ok7 = (isinstance(raised7, KeyError) and raised7.args == ("choices",)
               and len(cas) == 1 and not open_pairs() and not refused7
               and c0.get("event") == "recorder_finished" and c0.get("arm") == "recorder"
               and close(c0.get("partial_usd"), 0.0) and close(c0.get("bound_usd"), 0.0200)
               and close(c0.get("cost_usd"), 0.0200)
               and (c0.get("exception") or "").startswith("KeyError")
               and not stored7)
        print(f"  [W7 recorder PROVIDER-ERROR-ENVELOPE death] raised={type(raised7).__name__}"
              f"({getattr(raised7, 'args', None)}) casualty=${float(c0.get('cost_usd') or 0):.6f} "
              f"(partial ${float(c0.get('partial_usd') or 0):.6f} + bound "
              f"${float(c0.get('bound_usd') or 0):.6f}) block_stored={bool(stored7)} "
              f"open={len(open_pairs())} guard_refuses={refused7} -> {'OK' if ok7 else 'MISMATCH'}")
        notes.append({"world": "W7", "role": "recorder",
                      "class": "provider error envelope (KeyError('choices') at the frozen call site)",
                      "raised": type(raised7).__name__, "casualty_cost_usd": c0.get("cost_usd"),
                      "partial_usd": c0.get("partial_usd"), "bound_usd": c0.get("bound_usd"),
                      "bound_basis": c0.get("bound_basis"), "block_stored": bool(stored7),
                      "open_pairs": len(open_pairs()), "guard_refuses": refused7, "matched": ok7})
        if not ok7:
            problems.append(f"W7: raised={type(raised7).__name__} casualties={cas} "
                            f"open={open_pairs()} stored={stored7} refused={refused7}")
        # W8 — the lookalike, raised in the runner's own frame, must NOT be settled.
        before_cas = len(casualties())
        R14.R.call_model = lookalike_envelope()
        raised8 = None
        try:
            R14.run_recorder(8, load_cold(), task_src(), props(), "stub-key", "stub",
                             attempt=1, root=store, store=True)
        except BaseException as exc:                                    # noqa: BLE001
            raised8 = exc
        refused8 = False
        try:
            R14.unreconciled_block()
        except SystemExit:
            refused8 = True
        stored8 = sorted(p.name for p in store.rglob("*.json")) if store.exists() else []
        ok8 = (isinstance(raised8, KeyError) and raised8.args == ("choices",)
               and len(casualties()) == before_cas and len(open_pairs()) == 1 and refused8
               and not stored8)
        print(f"  [W8 recorder LOOKALIKE KeyError('choices') outside the call site] "
              f"raised={type(raised8).__name__} casualties={len(casualties())} "
              f"open={len(open_pairs())} guard_refuses={refused8} stored={stored8} "
              f"-> {'OK' if ok8 else 'MISMATCH'}")
        notes.append({"world": "W8", "role": "recorder",
                      "class": "negative direction (local KeyError('choices'): same class and key, "
                               "raised outside the frozen call site)",
                      "raised": type(raised8).__name__,
                      "casualties_total": len(casualties()),
                      "casualties_added_by_w8": len(casualties()) - before_cas,
                      "open_pairs": len(open_pairs()), "guard_refuses": refused8,
                      "block_stored": bool(stored8), "matched": ok8})
        if not ok8:
            problems.append(f"W8: raised={type(raised8).__name__} casualties={len(casualties())} "
                            f"open={open_pairs()} refused={refused8} stored={stored8}")
    return ok7 and ok8


# ------------------------------------------------------------------------------- plumbing ---

_TASK_SRC = None
_PROPS = None
_COLD = None


def task_src():
    global _TASK_SRC
    if _TASK_SRC is None:
        _TASK_SRC = R14.frozen_task_src()
    return _TASK_SRC


def props():
    global _PROPS
    if _PROPS is None:
        _PROPS = list(R14.D.properties(task_src()))
    return _PROPS


def load_cold(draw=1):
    """The REAL recorded cold source for a draw — the recorder's own registered input."""
    global _COLD
    if _COLD is None:
        _COLD = R14.load_traj(R14.COLD_ARM, draw)
    return _COLD


def main(argv):
    write = "--stdout" not in argv
    print(f"CASUALTY FIXTURE (EXP-014, {FIXTURE_REL}) — $0.00, no key, no network, no provider "
          f"call; the real experiment directory must be byte-identical afterwards.")
    before = fingerprint(EXP)
    problems, notes = [], []
    t0 = time.monotonic()
    for fn in (world_recorder_transport_empty_ledger,
               world_recorder_timeout_then_reannounce,
               world_recorder_non_transport_keeps_pair_open):
        fn(problems, notes)
    world_worker_arm(problems, notes, transport=True)
    world_worker_arm(problems, notes, transport=False)
    world_recorder_provider_envelope(problems, notes)
    after = fingerprint(EXP)
    if before != after:
        changed = sorted(set(k for k in set(before) | set(after)
                             if before.get(k) != after.get(k)))
        problems.append(f"the fixture touched the REAL experiment store: {changed[:6]}")
    else:
        print(f"  [store fingerprint] {len(before)} real file(s) under experiments/EXP-014 "
              "byte-identical before and after — a $0 fixture cannot write into the store")
    worlds = len(notes)
    matched = sum(1 for n in notes if n["matched"])
    verdict = "ALL WORLDS MATCH" if not problems else "MISMATCH"
    print(f"CASUALTY FIXTURE: {verdict} ({matched}/{worlds} worlds; "
          f"{time.monotonic() - t0:.1f}s; problems: {problems})")
    out = {"status": "OK" if not problems else "FAILED",
           "fixture": FIXTURE_REL, "experiment": "EXP-014",
           "state": "TRANSPORT_OR_TIMEOUT_CASUALTY",
           "question": ("Is a call that dies in transport or timeout priced and recorded at its "
                        "crash site instead of vanishing from the store?"),
           "how": ("every world drives the REAL run_recorder / run_arm with the model call replaced "
                   "by one that raises the named class \u2014 or (W7/W8) by one that drives the REAL "
                   "frozen call_model with `urlopen` stubbed to a provider error envelope \u2014 the "
                   "spend ledger redirected by the runner's own offline_ledger and the stores "
                   "redirected to a temp tree"),
           "worlds": notes, "worlds_run": worlds, "worlds_matched": matched,
           "problems": problems,
           "real_store_files_fingerprinted": len(before),
           "real_store_unchanged": before == after,
           "at": now_iso(), "seconds": round(time.monotonic() - t0, 2)}
    if write:
        PROBES.mkdir(parents=True, exist_ok=True)
        RECEIPT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
        print(f"RECEIPT {RECEIPT.relative_to(LAB)} status={out['status']}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
