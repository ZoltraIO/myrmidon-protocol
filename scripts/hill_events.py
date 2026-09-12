#!/usr/bin/env python3
"""hill_events.py — the immutable Hill event ledger (METHOD-002).

Adopted 2026-09-12 from Echo review item 5: mutable Hill tables (regions, trails,
claims, pressures) should become *projections of immutable history*, so the lab
gets exact replay, causal attribution, counterfactual Queen training and RL
transition datasets for free later.

Design laws:
  1. **Append-only.** No event is ever edited or deleted; a correction is a new
     event that references the old one.
  2. **Hash-chained.** Each event carries `prev_hash` and its own `hash`, so a
     tampered record is detectable with no database and no trust.
  3. **Derived, never authored.** Events for a run are produced *from the
     trajectory file the scorer reads* (`events_from_trajectory`), so the ledger
     cannot silently disagree with the results. The lab does not hand-write
     events to make a run look better.
  4. **No history is retrofitted.** The ledger starts at EXP-011; earlier
     experiments keep their trajectory files as their record. Back-filling an
     immutable fossil record for runs whose mutable tables are gone would be
     manufacturing evidence.

CLI:
  python3 scripts/hill_events.py --selftest          # chain + tamper test, $0.00
  python3 scripts/hill_events.py --verify            # verify the whole ledger
  python3 scripts/hill_events.py --from <traj.json>  # derive events from a trajectory
  python3 scripts/hill_events.py --tail 20           # last N events
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
LEDGER = LAB / "hills" / "hill-v0" / "events" / "hill_events.jsonl"

KINDS = (
    "MISSION_SEEDED", "WORKER_SPAWNED", "REGION_PERCEIVED", "CLAIM_ACQUIRED",
    "ARTIFACT_EMITTED", "TRAIL_REINFORCED", "TRAIL_INHIBITED", "CLAIM_EXPIRED",
    "QUORUM_REACHED", "QUEEN_MUTATION", "CHECKER_VERDICT", "EXPERIMENT_FAILED",
    "FAILURE_RECORDED",
    # A correction is a NEW event that references the event it corrects (design law 1). Added
    # 2026-09-12 for issue-0003: the derived CHECKER_VERDICT read only the colony-shaped
    # top-level `checker_verdict`, so solo-shaped trajectories produced a null verdict beside a
    # real token. The null events stay exactly as they are.
    "CORRECTION",
)

GENESIS = "0" * 64


def _canon(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _hash(ev: dict) -> str:
    body = {k: v for k, v in ev.items() if k != "hash"}
    return hashlib.sha256(_canon(body).encode()).hexdigest()


def _last_hash(path: Path) -> str:
    if not path.exists():
        return GENESIS
    last = GENESIS
    for line in path.read_text().splitlines():
        if line.strip():
            last = json.loads(line)["hash"]
    return last


def emit(kind: str, mission: str, run: str, actor: str, payload: dict | None = None,
         path: Path | None = None) -> dict:
    """Append one event to the ledger and return it. Raises on an unknown kind:
    an unlisted event type is a schema change, not a typo to be tolerated."""
    if kind not in KINDS:
        raise ValueError(f"unknown event kind {kind!r}; add it to KINDS deliberately")
    path = path or LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    prev = _last_hash(path)
    ev = {
        "seq": sum(1 for l in path.read_text().splitlines() if l.strip()) if path.exists() else 0,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mission": mission, "run": run, "kind": kind, "actor": actor,
        "payload": payload or {}, "prev_hash": prev,
    }
    ev["hash"] = _hash(ev)
    with path.open("a") as fh:
        fh.write(_canon(ev) + "\n")
    return ev


def derive(events: list[dict], mission: str, run: str, path: Path | None = None) -> int:
    n = 0
    for e in events:
        emit(e["kind"], mission, run, e["actor"], e.get("payload"), path)
        n += 1
    return n


def events_from_trajectory(traj_path: Path, path: Path | None = None) -> list[dict]:
    """Turn one trajectory file into the event set it implies. Pure function of
    the file — the same artifact the scorer reads."""
    d = json.loads(Path(traj_path).read_text())
    arm = d.get("arm", "?")
    task = str(d.get("task", "?"))
    attempt = "attempt-2" if "attempt-2" in str(traj_path) else "attempt-1"
    run = f"{arm}-{task}-{attempt}"
    mission = task.split("-attempt")[0]
    out: list[dict] = []

    def add(kind, actor, payload):
        out.append({"kind": kind, "actor": actor, "payload": payload})

    add("MISSION_SEEDED", arm, {"task": task, "arm": arm, "model": d.get("model"),
                                "runner": d.get("runner"), "budget": d.get("budget"),
                                "hill_start": d.get("hill_start"),
                                "handed_record": (d.get("handed_record") or {}).get("form")
                                if isinstance(d.get("handed_record"), dict)
                                else d.get("handed_record")})
    for w in (d.get("worker_ids") or []):
        add("WORKER_SPAWNED", w, {"specialty": (d.get("species", {}).get(w) or {}).get("specialty")})
    for rnd in d.get("rounds", []) or []:
        r = rnd.get("round")
        add("REGION_PERCEIVED", f"round-{r}",
            {"regions": sorted({w.get("region") for w in rnd.get("workers", [])})})
        for w, cl in (rnd.get("claims") or {}).items():
            add("CLAIM_ACQUIRED", w, {"round": r, "region": cl.get("region"), "how": cl.get("how")})
        for w in rnd.get("workers", []) or []:
            add("ARTIFACT_EMITTED", w.get("worker"), {
                "round": r, "region": w.get("region"), "file": w.get("file"),
                "emitted": bool(w.get("content")), "absorbed": w.get("absorbed"),
                "repair_calls": w.get("repair_calls"),
                "reasoning_chars": len(w.get("reasoning") or ""),
                "usage": (w.get("usage") or {}).get("completion_tokens_details"),
                "cost": (w.get("usage") or {}).get("cost"),
            })
        for t in rnd.get("hill_trails", []) or []:
            add("TRAIL_REINFORCED" if t.get("kind") == "attract" else "TRAIL_INHIBITED",
                t.get("evidence", "?"),
                {"round": t.get("round", r), "region": t.get("region"),
                 "strength": t.get("strength"), "kind": t.get("kind")})
    for q in d.get("queen_ledger", []) or []:
        add("QUEEN_MUTATION", "queen", {"round": q.get("round"), "action": q.get("action"),
                                        "reason": q.get("reason")})
    exit_code = d.get("checker_exit")
    verdict, evidence = None, None
    if isinstance(d.get("checker"), dict):
        exit_code = d["checker"].get("exit_code", exit_code)
    # Two trajectory schemas carry the checker's own token (issue-0003): colony-shaped runs write
    # the verdict string at the top level, solo-shaped runs write it under `checker`
    # (`verdict_marker`, with `output_tail` as the fallback). Reading only the top-level field
    # left every solo run with `verdict: null` beside a real token.
    if isinstance(d.get("checker_verdict"), str) and d["checker_verdict"].strip():
        verdict, evidence = d["checker_verdict"], "checker_verdict (colony-shaped, top level)"
    elif isinstance(d.get("checker"), dict):
        marker = d["checker"].get("verdict_marker")
        tail = d["checker"].get("output_tail")
        if isinstance(marker, str) and marker.strip():
            verdict, evidence = marker, "checker.verdict_marker (solo-shaped)"
        elif isinstance(tail, str) and tail.strip():
            verdict, evidence = tail, "checker.output_tail (solo-shaped, no marker)"
    add("CHECKER_VERDICT", "checker", {"exit_code": exit_code,
                                       "verdict": verdict[:300] if isinstance(verdict, str) else None,
                                       "evidence": evidence})
    if exit_code not in (0, None):
        add("EXPERIMENT_FAILED", arm, {"task": task, "exit_code": exit_code})
    return out


def correct_null_verdicts(traj_dir, path: Path | None = None) -> int:
    """Append a CORRECTION event for every trajectory whose derived CHECKER_VERDICT was null.

    issue-0003's repair, and it is a REPAIR, not a re-read: the null events stay in the ledger
    exactly as they were written (design law 1), and each correction carries the token the
    trajectory itself holds, the sha256 of the file it came from, and a pointer at the event it
    corrects. Returns the number of corrections appended.
    """
    path = path or LEDGER
    traj_dir = Path(traj_dir)
    if not path.exists():
        return 0
    events = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    corrected = 0
    for p in sorted(traj_dir.glob("*.json")):
        derived = events_from_trajectory(p)
        cv = [e for e in derived if e["kind"] == "CHECKER_VERDICT"]
        if not cv or not cv[-1]["payload"].get("verdict"):
            continue
        stem, experiment = p.stem, p.parent.parent.name
        run = f"{experiment}:{stem}"
        mission = stem.split("-attempt")[0].split("-", 1)[-1] or stem
        target = None
        for e in events:
            if (e.get("kind") == "CHECKER_VERDICT" and e.get("run") == run
                    and (e.get("payload") or {}).get("verdict") is None):
                target = e
        if target is None:
            continue
        emit("CORRECTION", mission, run, "hill_events", {
            "corrects": {"seq": target["seq"], "hash": target["hash"],
                         "kind": "CHECKER_VERDICT"},
            "reason": "the derived CHECKER_VERDICT read only the colony-shaped top-level "
                      "`checker_verdict` and wrote null on a solo-shaped trajectory whose own "
                      "`checker.verdict_marker` carries the token (issue-0003)",
            "payload_was": target["payload"], "payload_should_be": cv[-1]["payload"],
            "trajectory": p.name,
            "trajectory_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }, path)
        corrected += 1
    return corrected


def derive_from_trajectory(traj_path: Path, path: Path | None = None) -> int:
    """Convenience entry point for runners: derive and append the event set for
    one trajectory file, naming the mission/run from the file itself."""
    traj_path = Path(traj_path)
    stem = traj_path.stem
    experiment = traj_path.parent.parent.name
    mission = stem.split("-attempt")[0].split("-", 1)[-1] or stem
    run = f"{experiment}:{stem}"
    return derive(events_from_trajectory(traj_path), mission, run, path)


def verify(path: Path | None = None) -> tuple[bool, int, str | None]:
    """Verify the hash chain end to end. Returns (ok, n_events, first_error)."""
    path = path or LEDGER
    if not path.exists():
        return True, 0, None
    prev = GENESIS
    n = 0
    for ln, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        ev = json.loads(line)
        if ev.get("prev_hash") != prev:
            return False, n, f"line {ln}: prev_hash {ev.get('prev_hash')[:12]} != {prev[:12]}"
        if ev.get("hash") != _hash(ev):
            return False, n, f"line {ln}: content hash mismatch (event tampered)"
        if ev.get("kind") not in KINDS:
            return False, n, f"line {ln}: unknown kind {ev.get('kind')!r}"
        prev = ev["hash"]
        n += 1
    return True, n, None


def _selftest() -> int:
    import tempfile
    tmp = Path(tempfile.mkdtemp()) / "ledger.jsonl"
    bad = []
    try:
        emit("MISSION_SEEDED", "T-9", "run-1", "A", {"x": 1}, tmp)
        emit("CLAIM_ACQUIRED", "T-9", "run-1", "W-a", {"region": "R-1"}, tmp)
        emit("CHECKER_VERDICT", "T-9", "run-1", "checker", {"exit_code": 1}, tmp)
        ok, n, err = verify(tmp)
        if not (ok and n == 3):
            bad.append(f"clean chain failed: ok={ok} n={n} err={err}")
        # unknown kind must be rejected
        try:
            emit("MADE_UP_EVENT", "T-9", "run-1", "x", {}, tmp)
            bad.append("unknown kind was accepted")
        except ValueError:
            pass
        # tamper one payload byte -> chain must break
        lines = tmp.read_text().splitlines()
        ev = json.loads(lines[1])
        ev["payload"]["region"] = "R-EVIL"
        lines[1] = _canon(ev)
        tmp.write_text("\n".join(lines) + "\n")
        ok2, _, err2 = verify(tmp)
        if ok2 or "hash mismatch" not in (err2 or ""):
            bad.append(f"tamper not detected: ok={ok2} err={err2}")
        # deleting a middle event must break the chain
        lines = [l for i, l in enumerate(tmp.read_text().splitlines()) if i != 1]
        tmp.write_text("\n".join(lines) + "\n")
        ok3, _, err3 = verify(tmp)
        if ok3 or "prev_hash" not in (err3 or ""):
            bad.append(f"deletion not detected: ok={ok3} err={err3}")
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass

    # issue-0003: BOTH trajectory schemas must carry the checker's own token into the derived
    # event, and a null event must be correctable by a new event, never by an edit.
    import tempfile as _tf
    tmpd = Path(_tf.mkdtemp())
    led = tmpd / "ledger.jsonl"
    trajdir = tmpd / "trajectories"
    trajdir.mkdir(parents=True)
    try:
        solo = {"arm": "A_cold", "task": "J-01-attempt-2", "checker_exit": 1,
                "checker": {"exit_code": 1, "verdict_marker": "J01A2-FAIL",
                            "output_tail": "FAILED check/spec_j1a2.py::test_iii"}}
        colony = {"arm": "C_single_R1", "task": "J-01-attempt-2",
                  "checker_verdict": "J01A2-FAIL: 1 failed",
                  "checker": {"exit_code": 1}}
        blank = {"arm": "A_R1", "task": "J-01-attempt-2", "checker": {"exit_code": 1}}
        files = {}
        for name, obj in (("solo", solo), ("colony", colony), ("blank", blank)):
            p = trajdir / f"{name}-J-01-attempt-2-mimo-v2.5.json"
            p.write_text(json.dumps(obj))
            files[name] = p
        got = {k: [e for e in events_from_trajectory(p) if e["kind"] == "CHECKER_VERDICT"][-1]
               for k, p in files.items()}
        if got["solo"]["payload"].get("verdict") != "J01A2-FAIL":
            bad.append(f"solo-schema verdict not recovered: {got['solo']['payload']}")
        if got["colony"]["payload"].get("verdict") != "J01A2-FAIL: 1 failed":
            bad.append(f"colony-schema verdict not recovered: {got['colony']['payload']}")
        if got["blank"]["payload"].get("verdict") is not None:
            bad.append(f"a tokenless run must stay null: {got['blank']['payload']}")
        # derive the solo one into a fresh ledger, blank its verdict, then correct it
        solo_run = f"{tmpd.name}:solo-J-01-attempt-2-mimo-v2.5"
        for e in events_from_trajectory(files["solo"]):
            emit(e["kind"], "J-01", solo_run, e["actor"],
                 dict(e["payload"], verdict=None) if e["kind"] == "CHECKER_VERDICT"
                 else e["payload"], led)
        n_corr = correct_null_verdicts(trajdir, led)
        evs = [json.loads(l) for l in led.read_text().splitlines() if l.strip()]
        corr = [e for e in evs if e["kind"] == "CORRECTION"]
        if n_corr != 1 or len(corr) != 1:
            bad.append(f"expected exactly 1 correction, got {n_corr}/{len(corr)}")
        elif corr[0]["payload"]["payload_should_be"]["verdict"] != "J01A2-FAIL":
            bad.append(f"the correction does not carry the token: {corr[0]['payload']}")
        okc, nc, errc = verify(led)
        if not okc:
            bad.append(f"the chain broke after a correction: {errc}")
        # the null event itself must still be there, unedited
        if not any(e["kind"] == "CHECKER_VERDICT" and (e["payload"] or {}).get("verdict") is None
                   for e in evs):
            bad.append("the corrected event was edited instead of left in place")
    finally:
        import shutil as _sh
        _sh.rmtree(tmpd, ignore_errors=True)

    if bad:
        print("SELFTEST FAIL")
        for b in bad:
            print("  " + b)
        return 1
    print("SELFTEST OK — append-only chain verifies, unknown kinds rejected, payload tamper "
          "detected, middle-event deletion detected, both trajectory schemas carry their own "
          "verdict token, and a null verdict is corrected by a new event (never an edit)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--from", dest="src")
    ap.add_argument("--correct-verdicts", dest="traj_dir",
                    help="append CORRECTION events for null derived CHECKER_VERDICT events "
                         "(issue-0003); takes a trajectory directory")
    ap.add_argument("--tail", type=int)
    a = ap.parse_args()
    if a.selftest:
        return _selftest()
    if a.verify:
        ok, n, err = verify()
        print(json.dumps({"ledger": str(LEDGER), "ok": ok, "events": n, "error": err}))
        return 0 if ok else 1
    if a.traj_dir:
        n = correct_null_verdicts(Path(a.traj_dir))
        ok, n_ev, err = verify()
        print(json.dumps({"corrections_appended": n, "events": n_ev, "ok": ok, "error": err,
                          "from": a.traj_dir}))
        return 0 if ok else 1
    if a.src:
        evs = events_from_trajectory(Path(a.src))
        n = derive(evs, Path(a.src).name, Path(a.src).stem)
        print(json.dumps({"derived": n, "from": a.src}))
        return 0
    if a.tail:
        if not LEDGER.exists():
            print(json.dumps({"events": 0}))
            return 0
        for line in LEDGER.read_text().splitlines()[-a.tail:]:
            print(line)
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
