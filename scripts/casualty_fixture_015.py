#!/usr/bin/env python3
"""scripts/casualty_fixture_015.py — the end-to-end TRANSPORT_OR_TIMEOUT_CASUALTY fixture for
EXP-015.

WHY THIS FILE EXISTS. `METHOD-004` §2 names `TRANSPORT_OR_TIMEOUT_CASUALTY` as a required lifecycle
state, and `LAB_RULES` §10 requires it proven by a *live* traversal rather than a waiver. EXP-014
closed the gap for its own runner (`scripts/casualty_fixture_014.py`); EXP-015's runner is a new
instrument with a different unit (the INSTANCE, two cells), a per-instance recorder store and a
per-instance ledger key, so the settlement path has to be re-proven end to end on THIS runner or the
state is not proven for it. The state's question, verbatim: *is a call that dies in transport or
timeout priced and recorded at its crash site instead of vanishing from the store?*

WHAT IT PROVES, end to end (announce -> the call dies -> the announced pair is CLOSED at the crash
site at its derived bound -> no partial block or trajectory is stored -> the instance stays
resumable), through the REAL `run_recorder` and the REAL `run_arm` of `scripts/run_exp015.py`:

  W1  recorder, TRANSPORT death (ssl.SSLError), empty ledger -> pair closed, $0.00 fallback named,
      NO recorder block written (E1 cannot count a casualty as an emission)
  W2  recorder, TIMEOUT death (TimeoutError) after a first call that emitted nothing
      -> pair closed at partial $0.0005 + bound $0.0200 = 2x the largest CLOSED recorder unit
  W3  the RE-ANNOUNCEMENT rule: recorder attempt ordinal 2 on that instance opens a NEW pair and
      delivers normally -> two distinct pairs on one instance, one of them the casualty
  W4  NEGATIVE direction: a non-transport defect (AssertionError) re-raises with the pair OPEN, so
      the guard still stops the factory; the settlement is not an off switch
  W5  worker arm (`C1_field`), TRANSPORT death, in a lab-scoped throwaway store -> pair closed at the
      crash site at 2x the largest closed arm unit, NO trajectory written, counter left `started`
  W6  worker arm, NEGATIVE direction (AssertionError) -> pair OPEN
  W7  recorder, PROVIDER-ERROR-ENVELOPE death (a body with no `choices`, raised inside the frozen
      `call_model` with `urlopen` stubbed) -> pair CLOSED at its derived bound, guard no longer
      refuses
  W8  NEGATIVE direction for that class: the SAME class and the SAME key raised OUTSIDE the frozen
      call site -> pair OPEN, guard refuses (the repair discriminates; it is not a widened net)

HYGIENE. $0.00, no lane key read, no network, no provider call: the model call is replaced by a
function that raises the named exception class — exactly as the runner's own `--record-check`
replaces it with a scripted reply. The spend ledger is redirected by the runner's own
`offline_ledger` (a fixture is not a run and must not be able to write a line the stop-line would
read); the trajectory store, the counter store and the A-0 admission receipt are redirected to a
lab-scoped sandbox or a temp tree, and `E.load_lane_key` is stubbed at BOTH crash sites so no key is
read at all. The REAL experiment directory and the hill store are fingerprinted before and after and
must be byte-identical — asserted, not asserted-about. Nothing here changes a bar, a threshold, an
endpoint, a verdict mapping, an arm, `N`, a cell, a budget or any frozen artifact.

ONE DECLARED STAND-IN. EXP-015 has not run Phase A yet, so no live cold source exists to feed
`run_recorder` / `run_arm`. The fixture therefore synthesizes a minimal cold source at $0 (the same
`record_015` shape the runner's own `--record-check` builds) and redirects it into the sandbox. The
crash-site settlement — this state's subject — is exercised by the REAL runner functions; the cold
source is the input stand-in, and it is named here rather than passed off as a live artifact.

Usage (must be the pytest-capable interpreter the dry receipt certifies):
  python3 scripts/casualty_fixture_015.py            # run every world, write the receipt
  python3 scripts/casualty_fixture_015.py --stdout   # same, without writing the receipt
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

import run_exp012 as B              # noqa: E402  frozen colony producer (store redirection)
import run_exp015 as R15            # noqa: E402  the runner under test (the real functions)
import provider_envelope_014 as PE  # noqa: E402  the provider-error-envelope casualty class

EXP = R15.EXP
PROBES = R15.PROBES
RECEIPT = PROBES / "casualty_015.json"
FIXTURE_REL = "scripts/casualty_fixture_015.py"
IID = R15.PRIMARY_INSTANCE                       # x-01 (coupled cell)
IID_Y = R15.INSTANCES[R15.CELLS[1]][0]           # y-01 (decoupled cell)
SEED_IID = "seed-99"                             # a ledger-seed label; never a sealed instance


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
# helper would re-enter the stub the world just installed. The fixture's own first draft of W7 did
# that in EXP-014 and the run raised `RecursionError` rather than the envelope.
_FROZEN_CALL_MODEL = R15.R.call_model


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
    """A model call that dies the way the PROVIDER's OWN error envelope dies (no `choices` body)."""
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


# ------------------------------------------------------------------ the synthesized cold ---

def cold_record(iid=IID, violated=None):
    """The `record_015` block `run_recorder` reads. Minimal, at $0, declared as a stand-in."""
    task_src = R15.task_src_of(iid)
    props = list(R15.D.properties(task_src))
    violated = violated or R15.CORE_PROPERTY
    return {"failure_mode": "PROPERTY",
            "recorded_vector": {p: (p != violated) for p in props},
            "assertion_line": "E   AssertionError: the commit path swallowed the refusal",
            "checker_exit": 1}


def cold_content(iid=IID):
    """A one-file emitted artifact for the hill seed: the region's own body plus a stub marker."""
    try:
        task_src = R15.task_src_of(iid)
        regions = R15.E.regions_of(task_src)
        fname = R15.E.file_of(regions[0])
        body = (Path(task_src) / fname).read_text()
        return f"### FILE: {fname}\n```python\n{body}\n# cold stub emission\n```\n"
    except Exception:                                                 # noqa: BLE001
        return ""


def cold_traj(iid=IID, violated=None):
    """The trajectory `run_arm` loads as this instance's cold source, in the runner's own shape."""
    return {"content": cold_content(iid), "record_015": cold_record(iid, violated),
            "exp015": {"instance": iid, "arm": R15.COLD_ARM, "draw": 1}}


# ------------------------------------------------------------------------------- the ledger ---

def seed_closed(role, usd, iid=SEED_IID):
    """A CLOSED unit of `role` in the ledger, so the derived bound has something to derive from.

    The seed lands on `SEED_IID`, a label that is never a sealed instance, and that is a MEASURED
    requirement rather than tidiness: this fixture's first draft seeded the closed unit on the same
    instance the world then announced, and `ledger_totals()` keys on `(arm, draw, attempt, role)`, so
    the seed's closure MASKED the real announcement — W6 and W8 read `open=[]` while their own pair
    was live, and W3's casualty pair carried four entries instead of two. The seed must sit on a
    key no world can collide with, which is why EXP-014's fixture used a sentinel draw too.
    """
    if role == "recorder":
        R15._ledger_append({"event": "recorder_started", "arm": "recorder", "draw": iid,
                            "attempt": 1, "model": "stub", "lane": "stub", "instance": iid})
        R15._ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": iid,
                            "attempt": 1, "cost_usd": usd, "parsed": True})
    else:
        R15._ledger_append({"event": "attempt_started", "arm": R15.FIELD, "draw": iid,
                            "attempt": 1, "model": "stub", "lane": "stub", "instance": iid})
        R15._ledger_append({"event": "attempt_finished", "arm": R15.FIELD, "draw": iid,
                            "attempt": 1, "cost_usd": usd})


def casualties():
    return [e for e in R15.spend_ledger() if e.get("casualty")]


def open_pairs():
    return R15.ledger_totals()[2]


def close(a, b, tol=1e-9):
    """None-safe numeric comparison: a missing reading never equals anything, not even zero."""
    if a is None or b is None:
        return False
    return abs(float(a) - float(b)) <= tol


def refused():
    """Does the runner's own guard refuse to proceed while a pair is open?"""
    try:
        R15.unreconciled_block()
    except SystemExit:
        return True
    return False


# ------------------------------------------------------------------------------- the worlds ---

def world_recorder_transport_empty_ledger(problems, notes):
    """W1 — transport death on a recorder call, with nothing in the ledger to derive from."""
    iid = IID
    tmp = Path(tempfile.mkdtemp(prefix="exp015-cas-w1-"))
    ts = R15.task_src_of(iid)
    props = list(R15.D.properties(ts))
    store = tmp / "recorder_store"
    with R15.offline_ledger(tmp / "spend.jsonl"):
        R15.R.call_model = boom(ssl.SSLError("EOF occurred in violation of protocol (stub)"))
        raised = None
        try:
            R15.run_recorder(iid, cold_traj(iid), ts, props, "stub-key", "stub",
                             root=store, store=True)
        except BaseException as exc:                                    # noqa: BLE001
            raised = exc
        cas = casualties()
        c0 = cas[0] if cas else {}
        stored = sorted(p.name for p in store.rglob("*.json")) if store.exists() else []
        ok = (isinstance(raised, ssl.SSLError) and len(cas) == 1 and not open_pairs()
              and c0.get("event") == "recorder_finished" and c0.get("arm") == "recorder"
              and c0.get("draw") == iid
              and close(c0.get("cost_usd"), 0.0) and close(c0.get("bound_usd"), 0.0)
              and "2.0x the largest closed recorder unit" in (c0.get("bound_basis") or "")
              and (c0.get("exception") or "").startswith("SSLError")
              and not stored and not R15.recorder_path(iid).exists())
        print(f"  [W1 recorder transport death, empty ledger] raised={type(raised).__name__} "
              f"casualty=${float(c0.get('cost_usd') or 0):.6f} (partial "
              f"${float(c0.get('partial_usd') or 0):.6f} + bound "
              f"${float(c0.get('bound_usd') or 0):.6f}) block_stored={bool(stored)} "
              f"open={len(open_pairs())} -> {'OK' if ok else 'MISMATCH'}")
        notes.append({"world": "W1", "role": "recorder", "class": "transport (ssl.SSLError)",
                      "ledger": "empty", "raised": type(raised).__name__,
                      "casualty_cost_usd": c0.get("cost_usd"), "bound_usd": c0.get("bound_usd"),
                      "bound_basis": c0.get("bound_basis"), "block_stored": bool(stored),
                      "open_pairs": len(open_pairs()), "matched": ok})
        if not ok:
            problems.append(f"W1: raised={type(raised).__name__} casualties={len(cas)} "
                            f"open={open_pairs()} stored={stored} entry={cas[0] if cas else None}")
    return ok


def world_recorder_timeout_then_reannounce(problems, notes):
    """W2 + W3 — a TIMEOUT death after a wasted first call, then the re-announcement rule."""
    iid = IID
    ts = R15.task_src_of(iid)
    props = list(R15.D.properties(ts))
    tmp = Path(tempfile.mkdtemp(prefix="exp015-cas-w2-"))
    store = tmp / "recorder_store"
    ok2 = ok3 = False
    with R15.offline_ledger(tmp / "spend.jsonl"):
        seed_closed("recorder", 0.0100)
        # W2: call 1 emits nothing (it is billed anyway), call 2 dies on the provider timeout.
        R15.R.call_model = _first_then_raise("", TimeoutError(
            "the provider call exceeded the per-call timeout (stub)"))
        raised = None
        try:
            R15.run_recorder(iid, cold_traj(iid), ts, props, "stub-key", "stub",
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
        # W3: the SAME instance, the recorder phase's own attempt ordinal 2 -> a NEW pair that delivers.
        R15.R.call_model = scripted([json.dumps({
            "causal_hypothesis": ("the refusal path swallows the spool error before the journal "
                                  "records it, so the bounded surfacing never happens"),
            "coupled_property": f"{R15.SPEC_REL}::{R15.MIRROR_PROPERTY}"})])
        blk = R15.run_recorder(iid, cold_traj(iid), ts, props, "stub-key", "stub",
                               attempt=2, root=store, store=True)
        entries = R15.spend_ledger()
        pairs = {}
        for e in entries:
            if e.get("arm") == "recorder" and e.get("draw") == iid:
                pairs.setdefault(R15.ledger_key(e), []).append(e)
        shapes = {k: sorted(v.get("event") for v in vs) for k, vs in pairs.items()}
        stored = sorted(p.name for p in store.rglob("*.json")) if store.exists() else []
        ok3 = (blk["parsed"] and blk["delivered_by"] == "first" and stored == [f"{iid}.json"]
               and not open_pairs() and len(pairs) == 2
               and all(v == ["recorder_finished", "recorder_started"] for v in shapes.values())
               and sum(1 for vs in pairs.values() if any(x.get("casualty") for x in vs)) == 1
               and {k[2] for k in pairs} == {1, 2})
        print(f"  [W3 re-announced recorder opens a NEW pair] pairs_on_instance={len(pairs)} "
              f"attempt_ordinals={sorted(k[2] for k in pairs)} "
              f"casualty_pairs={sum(1 for vs in pairs.values() if any(x.get('casualty') for x in vs))} "
              f"delivered_by={blk['delivered_by']!r} stored={stored} open={len(open_pairs())} "
              f"-> {'OK' if ok3 else 'MISMATCH'}")
        notes.append({"world": "W3", "role": "recorder",
                      "class": "re-announcement after a casualty",
                      "distinct_pairs_on_instance": len(pairs),
                      "attempt_ordinals": sorted(k[2] for k in pairs),
                      "casualty_pairs": sum(1 for vs in pairs.values()
                                            if any(x.get("casualty") for x in vs)),
                      "delivered_by": blk["delivered_by"],
                      "stored": stored, "open_pairs": len(open_pairs()), "matched": ok3})
        if not ok3:
            problems.append(f"W3: delivered_by={blk['delivered_by']!r} stored={stored} "
                            f"pairs={pairs} open={open_pairs()}")
    return ok2 and ok3


def world_recorder_non_transport_keeps_pair_open(problems, notes):
    """W4 — the negative direction: a defect is NOT settled, the guard must still stop the factory."""
    iid = IID_Y                                    # the decoupled cell, so both cells are exercised
    ts = R15.task_src_of(iid)
    props = list(R15.D.properties(ts))
    tmp = Path(tempfile.mkdtemp(prefix="exp015-cas-w4-"))
    with R15.offline_ledger(tmp / "spend.jsonl"):
        R15.R.call_model = boom(AssertionError("a local defect (stub): must NOT be settled"))
        raised = None
        try:
            R15.run_recorder(iid, cold_traj(iid), ts, props, "stub-key", "stub", store=False)
        except BaseException as exc:                                    # noqa: BLE001
            raised = exc
        refused_ = refused()
        ok = (isinstance(raised, AssertionError) and len(open_pairs()) == 1 and not casualties()
              and refused_)
        print(f"  [W4 recorder non-transport defect] raised={type(raised).__name__} "
              f"open={len(open_pairs())} casualties={len(casualties())} guard_refuses={refused_} "
              f"-> {'OK' if ok else 'MISMATCH'}")
        notes.append({"world": "W4", "role": "recorder", "instance": iid,
                      "class": "negative direction (AssertionError)",
                      "open_pairs": len(open_pairs()), "casualties": len(casualties()),
                      "guard_refuses": refused_, "matched": ok})
        if not ok:
            problems.append(f"W4: raised={type(raised).__name__} open={open_pairs()} "
                            f"casualties={len(casualties())} guard_refuses={refused_}")
    return ok


def world_worker_arm(problems, notes, transport):
    """W5/W6 — the worker-arm path, in a lab-scoped throwaway sandbox, with a declared cold stand-in.

    The sandbox lives UNDER the lab (and is deleted before the fixture returns) for one measured
    reason, not for convenience: `run_arm` writes its counter's path as `ctr.relative_to(LAB)`, so a
    counter in /tmp makes the runner raise `ValueError` before the announced pair can be settled —
    EXP-014's fixture first draft did exactly that and the traceback is what told us. The real
    `experiments/EXP-015/{trajectories,counters,recorder}` stores, the A-0 admission receipt and the
    spend ledger are all still redirected away, `E.load_lane_key` is stubbed so NO key is read, and
    the before/after fingerprint proves the real store was not touched.
    """
    tag = "W5" if transport else "W6"
    iid = IID
    sandbox = EXP / "_casualty_fixture_world015"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    traj_dir = sandbox / "trajectories"
    ctr_dir = sandbox / "counters"
    frozen_dir = sandbox / "frozen"
    for d in (traj_dir, ctr_dir, frozen_dir):
        d.mkdir(parents=True, exist_ok=True)
    # this instance's own (declared, synthesized) cold source, under its real name
    cold_path = traj_dir / R15.traj_name(R15.COLD_ARM, iid)
    cold_path.write_text(json.dumps(cold_traj(iid)))
    adm_path = sandbox / "a0_admission_015.json"
    adm_path.write_text(json.dumps({"cells": {c: {"admitted": True} for c in R15.CELLS},
                                    "detail": "fixture stub: both cells admitted, $0.00"}))
    arm = R15.FIELD
    saved = (R15.TRAJ, R15.CTR, R15.R.call_model, R15.ADMISSION_RECEIPT, R15.E.load_lane_key)
    raised = None
    try:
        with R15.offline_ledger(Path(tempfile.mkdtemp(prefix="exp015-cas-ledger-"))
                                / "spend.jsonl"):
            seed_closed("arm", 0.0200)
            R15.TRAJ, R15.CTR = traj_dir, ctr_dir
            R15.ADMISSION_RECEIPT = adm_path
            R15.E.load_lane_key = lambda: ("fixture-key-never-read", "fixture-stub")
            with B.redirect_frozen_traj(frozen_dir, silence_events=True):
                R15.R.call_model = boom(ssl.SSLError("connection reset by peer (stub)") if transport
                                        else AssertionError("a local defect (stub)"))
                try:
                    R15.run_arm(arm, iid)
                except BaseException as exc:                            # noqa: BLE001
                    raised = exc
            cas = casualties()
            ctr = ctr_dir / f"{arm}-{iid}.json"
            c = json.loads(ctr.read_text()) if ctr.exists() else None
            wrote = [p.name for p in traj_dir.rglob("*") if p.is_file()
                     and R15.traj_name(R15.COLD_ARM, iid) not in p.name]
            if transport:
                expect_exc, want_open, want_cas = ssl.SSLError, 0, 1
            else:
                expect_exc, want_open, want_cas = AssertionError, 1, 0
            ok = (isinstance(raised, expect_exc) and len(open_pairs()) == want_open
                  and len(cas) == want_cas and not wrote
                  and (c or {}).get("status") == "started")
            if transport and cas:
                ok = ok and cas[0]["event"] == "attempt_finished" and cas[0]["arm"] == arm \
                     and cas[0].get("draw") == iid and close(cas[0]["bound_usd"], 0.0400)
            print(f"  [{tag} worker arm {arm} {iid}, "
                  f"{'transport death' if transport else 'defect'}] "
                  f"raised={type(raised).__name__} open={len(open_pairs())} "
                  f"casualties={len(cas)} trajectory_written={bool(wrote)} "
                  f"counter={(c or {}).get('status')!r} "
                  f"bound=${float(cas[0]['bound_usd']) if cas else 0.0:.6f} "
                  f"-> {'OK' if ok else 'MISMATCH'}")
            notes.append({"world": tag, "role": "worker arm", "arm": arm, "instance": iid,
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
        R15.TRAJ, R15.CTR, R15.R.call_model, R15.ADMISSION_RECEIPT, R15.E.load_lane_key = saved
        shutil.rmtree(sandbox, ignore_errors=True)
    if sandbox.exists():
        problems.append(f"{tag}: the lab-scoped sandbox {sandbox.name} survived cleanup")
    return ok


def world_recorder_provider_envelope(problems, notes):
    """W7 + W8 — the provider-error-envelope class: settled at the crash site, and NOT widened."""
    iid = IID
    ts = R15.task_src_of(iid)
    props = list(R15.D.properties(ts))
    tmp = Path(tempfile.mkdtemp(prefix="exp015-cas-w7-"))
    store = tmp / "recorder_store"
    ok7 = ok8 = False
    with R15.offline_ledger(tmp / "spend.jsonl"):
        seed_closed("recorder", 0.0100)     # a closed unit, so the derived bound is a number
        R15.R.call_model = envelope_raised()
        raised7 = None
        try:
            R15.run_recorder(iid, cold_traj(iid), ts, props, "stub-key", "stub",
                             attempt=1, root=store, store=True)
        except BaseException as exc:                                    # noqa: BLE001
            raised7 = exc
        cas = casualties()
        c0 = cas[0] if cas else {}
        refused7 = refused()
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
        # W8 — the lookalike, raised in the runner's own frame, must NOT be settled. It runs on the
        # DECOUPLED cell's first instance: the ledger keys on `(arm, draw, attempt, role)`, so a
        # second announcement under W7's own key would be masked by W7's closure (measured in this
        # fixture's second draft: `open=[]` while the pair was live). Distinct instances, distinct keys.
        iid8 = IID_Y
        ts8 = R15.task_src_of(iid8)
        props8 = list(R15.D.properties(ts8))
        before_cas = len(casualties())
        R15.R.call_model = lookalike_envelope()
        raised8 = None
        try:
            R15.run_recorder(iid8, cold_traj(iid8), ts8, props8, "stub-key", "stub",
                             attempt=1, root=store, store=True)
        except BaseException as exc:                                    # noqa: BLE001
            raised8 = exc
        refused8 = refused()
        stored8 = sorted(p.name for p in store.rglob("*.json")) if store.exists() else []
        ok8 = (isinstance(raised8, KeyError) and raised8.args == ("choices",)
               and len(casualties()) == before_cas and len(open_pairs()) == 1 and refused8
               and not stored8)
        print(f"  [W8 recorder LOOKALIKE KeyError('choices') outside the call site] "
              f"instance={iid8} raised={type(raised8).__name__} casualties={len(casualties())} "
              f"open={len(open_pairs())} guard_refuses={refused8} stored={stored8} "
              f"-> {'OK' if ok8 else 'MISMATCH'}")
        notes.append({"world": "W8", "role": "recorder", "instance": iid8,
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


def main(argv):
    write = "--stdout" not in argv
    print(f"CASUALTY FIXTURE (EXP-015, {FIXTURE_REL}) — $0.00, no lane key read, no network, no "
          f"provider call; the real experiment directory and the hill store must be byte-identical "
          f"afterwards.")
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
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        problems.append(f"the fixture touched the REAL experiment store: {changed[:6]}")
    else:
        print(f"  [store fingerprint] {len(before)} real file(s) under experiments/EXP-015 and "
              "hills/ byte-identical before and after — a $0 fixture cannot write into the store")
    worlds = len(notes)
    matched = sum(1 for n in notes if n["matched"])
    verdict = "ALL WORLDS MATCH" if not problems else "MISMATCH"
    print(f"CASUALTY FIXTURE: {verdict} ({matched}/{worlds} worlds; "
          f"{time.monotonic() - t0:.1f}s; problems: {problems})")
    out = {"status": "OK" if not problems else "FAILED",
           "fixture": FIXTURE_REL, "experiment": "EXP-015",
           "state": "TRANSPORT_OR_TIMEOUT_CASUALTY",
           "question": ("Is a call that dies in transport or timeout priced and recorded at its "
                        "crash site instead of vanishing from the store?"),
           "how": ("every world drives the REAL run_recorder / run_arm of scripts/run_exp015.py "
                   "with the model call replaced by one that raises the named class — or (W7/W8) by "
                   "one that drives the REAL frozen call_model with `urlopen` stubbed to a provider "
                   "error envelope — the spend ledger redirected by the runner's own offline_ledger, "
                   "the trajectory/counter stores and the A-0 admission receipt redirected to a "
                   "lab-scoped sandbox, and E.load_lane_key stubbed so no key is read"),
           "declared_stand_in": ("no live cold source exists before Phase A, so the cold source fed "
                                 "to run_recorder/run_arm is a minimal $0 record_015 block "
                                 "synthesized by this fixture and redirected into the sandbox; the "
                                 "crash-site settlement under test is the REAL runner's"),
           "worlds": notes, "worlds_run": worlds, "worlds_matched": matched,
           "problems": problems,
           "real_store_files_fingerprinted": len(before),
           "real_store_unchanged": before == after,
           "live_calls": 0, "key_read": False, "spend_usd": 0.0,
           "at": now_iso(), "seconds": round(time.monotonic() - t0, 2)}
    if write:
        PROBES.mkdir(parents=True, exist_ok=True)
        RECEIPT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
        print(f"RECEIPT {RECEIPT.relative_to(LAB)} status={out['status']}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
