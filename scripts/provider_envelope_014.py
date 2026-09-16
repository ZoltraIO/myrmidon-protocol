#!/usr/bin/env python3
"""EXP-014 — the PROVIDER-ERROR-ENVELOPE casualty class. LANDED 2026-09-15 14:30 EDT; $0.00, no key, no network.

(This line read "STAGED ... not yet wired" until the B2 boundary. Corrected there: the class was landed
at the B1 boundary, tick 10 — `run_exp014.py` imports it at line 105 and reads it at both crash sites —
and the `wired` field below is now a READING of the runner's own source rather than a constant.)

THE EVENT THIS ANSWERS (journal 2026-09-15 05:00 EDT; `R3` draw 4, announced 08:31:53Z):

    File "scripts/run_exp008.py", line 98, in call_model
        msg = d["choices"][0]["message"]
    KeyError: 'choices'

The provider returned a JSON body with **no `choices` key** — its own error envelope. No trajectory, no
counter closure, no verdict: attempt 1 left nothing behind and the announced pair `(R3, 4, 1, arm)`
stayed OPEN. The runner's guardrail then refused the next live run (correctly) and Phase B1 aborted
itself; the operator priced the loss BY HAND at the runner's own bound (`casualty_bound("arm")` =
2 x the largest closed arm unit = `$0.032480`) and resumed. Cost of the refusal: `$0.00`.

Two facts make that a defect rather than the discipline working:

1. `METHOD-004` §2's state asks *"Is a call that dies in transport or timeout priced and recorded at
   its crash site instead of vanishing from the store?"* An envelope death is the same question with
   a different exception name, and it **vanished until a human priced it**.
2. The runner's own comment reserves the opposite case: *"a local defect or an assertion must keep its
   pair OPEN and block the next live run — that is the discipline working, not a casualty."* So the
   repair must **discriminate**, not widen a net.

WHAT THIS FILE IS

`provider_casualty(exc)` — True only for the provider's own error envelope: an exception raised
**inside the frozen `run_exp008.call_model`** whose key is one of the string subscripts that function
actually performs (`choices`, `message`). It is traceback-scoped on purpose:

  * the SAME class and the SAME key raised anywhere else (the runner's own code) ⇒ **False**, the pair
    stays open and the next live run keeps blocking — the discipline is untouched;
  * a `KeyError` that was never raised (no traceback) ⇒ **False**: a synthetic exception cannot open
    the door, so the conservative direction is the default;
  * `transport_casualty`'s pinned list is **not modified** by anything here: the repair is strictly
    ADDITIVE (`transport OR provider`) and every existing pole still reads exactly as it did.

The accepted key set is DERIVED from the frozen function's own source by `inspect`, not typed by hand,
and `--selftest` pins the derivation — so if the frozen call site ever changes shape (a frozen-file
signature event), this fixture fires instead of silently mis-classifying.

IT **IS** WIRED (landed 2026-09-15 14:30 EDT, at the B1 boundary)

`LAB_RULES` §9: **no instrument is edited while a phase is live.** The driver spawns a fresh
`run_exp014.py` process per run, so an edit mid-phase would apply to the next paid run — the
half-finished-edit hazard. The clean window was the **B1 boundary** (B1's 30 runs home, before the
census/audit/score), and the edit landed as the four mechanical steps rehearsed here:

  1. `scripts/run_exp014.py`: `import provider_envelope_014 as PE` beside the other imports — landed at
     line 105;
  2. at BOTH crash sites (the recorder loop and the arm loop, which read
     `if transport_casualty(exc):`) → `if transport_casualty(exc) or PE.provider_casualty(exc):` —
     landed at lines 957 and 2406;
  3. `--dry` step 7 (iii) gained the two rows this fixture proves (envelope ⇒ True, local defect ⇒
     False), so the pin keeps covering both directions;
  4. `--dry` re-run at exit 0, `scripts/casualty_fixture_014.py` extended with an ENVELOPE world (it
     drives the real `close_transport_casualty` against a temp ledger — the one part this fixture
     deliberately does NOT exercise), the Scientific Kernel re-read, and `conformance.json` widened for
     the new instance of `TRANSPORT_OR_TIMEOUT_CASUALTY`.

Two live tests of the landing have since happened, and both are filed: `R4` draw 2 (19:07:51Z) and draw
13 (22:39:46Z) each died on the registered 300 s per-call timeout and each closed its OWN pair at the
crash site ($0.041004 and $0.035180; `probes/live_casualty_014.json`). What is still untested live is
this class specifically — no provider error envelope has occurred since the landing.

Nothing above changes a bar, threshold, endpoint, arm, `N`, geometry, model, timeout, budget, seal or
verdict mapping. What it changes is who prices a provider death: the crash site, not an operator.

Usage:  python3 scripts/provider_envelope_014.py --selftest      # $0.00, no key, no network
"""

from __future__ import annotations

import inspect
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))
EXP = LAB / "experiments" / "EXP-014"
PROBES = EXP / "probes"

import run_exp008 as R  # noqa: E402  the frozen call site (read-only)

STAMP = "2026-09-15"
RECEIPT_JSON = PROBES / f"provider_envelope_014_{STAMP}.json"
RECEIPT_LOG = PROBES / f"provider_envelope_014_{STAMP}.log"

# The exception classes that can only mean "the response body is not the completion shape" when they
# come out of the frozen call site. `KeyError` for a body that lacks a key it must have; `TypeError`
# for a body that is not a mapping at all (a JSON list or string).
_ENVELOPE_CLASSES = (KeyError, TypeError)


def call_site_string_subscripts(fn=R.call_model) -> set[str]:
    """The string keys the frozen call site actually subscripts, read off its own source.

    Derived, never hand-typed: the predicate accepts exactly these keys, so a change to the frozen
    function's shape cannot be absorbed silently by a stale literal.
    """
    src = inspect.getsource(fn)
    keys: set[str] = set()
    i = 0
    while True:
        j = src.find("[\"", i)
        if j < 0:
            break
        k = src.find("\"]", j + 2)
        if k < 0:
            break
        keys.add(src[j + 2:k])
        i = k + 2
    return keys


def body_subscript_lines(fn=R.call_model) -> dict[int, set[str]]:
    """`{absolute source line: {string keys subscripted on it}}` for the frozen call site.

    The classifier is scoped to these LINES, not to the class alone: `d["choices"]` and the
    `["message"]` behind it are the only places in `call_model` that read the parsed response body,
    so the sanctioned raise sites are derived from the source instead of assumed. Every other line of
    the function (the request build, `urlopen`, `json.load`) can raise the same classes for a reason
    that is *not* the provider's envelope — those must stay out.
    """
    lines, start = inspect.getsourcelines(fn)
    out: dict[int, set[str]] = {}
    for idx, text in enumerate(lines):
        keys: set[str] = set()
        i = 0
        while True:
            j = text.find("[\"", i)
            if j < 0:
                break
            k = text.find("\"]", j + 2)
            if k < 0:
                break
            keys.add(text[j + 2:k])
            i = k + 2
        if keys:
            out[start + idx] = keys           # 1-based absolute line number in the source file
    return out


def _raise_site(exc: BaseException):
    """The DEEPEST traceback frame, or None when the exception was never raised."""
    tb = exc.__traceback__
    last = None
    while tb is not None:
        last = tb
        tb = tb.tb_next
    return last


def provider_casualty(exc: BaseException) -> bool:
    """Is this exception the PROVIDER's own error envelope (see the module docstring)?

    Deliberately narrow, and conservative in every ambiguous direction: it must never settle a local
    defect, it must never settle something it cannot place at the frozen call site's body-reading
    lines, and an unraised exception can never open the door.
    """
    if not isinstance(exc, _ENVELOPE_CLASSES):
        return False
    tb = _raise_site(exc)
    if tb is None:                          # never raised: not a provider event, whatever its class
        return False
    frame = tb.tb_frame
    if frame.f_code.co_name != "call_model":
        return False
    if Path(frame.f_code.co_filename).name != Path(R.__file__).name:
        return False
    keys = body_subscript_lines().get(tb.tb_lineno)
    if not keys:                            # raised in the function, but not on a body read
        return False
    if isinstance(exc, KeyError):           # and the key must be one this line actually reads
        return bool(exc.args) and isinstance(exc.args[0], str) and exc.args[0] in keys
    return True                             # TypeError at a body-read line: the body is not a mapping


# ---------------------------------------------------------------- the self-test (the fixture) ---

class _StubResponse:
    """A context manager standing in for `urlopen`, returning one canned body. No socket is opened."""

    def __init__(self, payload: bytes):
        self._payload = payload
        self.closed = False

    def read(self) -> bytes:
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        return False


def _stubbed(body: bytes, seen: list):
    """Replace `urllib.request.urlopen` for one call, recording the request it was handed."""
    real = urllib.request.urlopen

    def fake(req, timeout=None):
        seen.append({"url": getattr(req, "full_url", None), "timeout": timeout,
                     "body": json.loads(getattr(req, "data", b"{}") or b"{}")})
        return _StubResponse(body)

    urllib.request.urlopen = fake
    return real


def _call_with_body(body: bytes, max_tokens: int = 4000):
    """Drive the REAL frozen `call_model` with one canned provider body. Returns (result, exc, seen)."""
    seen: list = []
    real = _stubbed(body, seen)
    try:
        return R.call_model("fixture-key-never-read", "sys", "user", max_tokens=max_tokens), None, seen
    except BaseException as exc:      # noqa: BLE001 — the fixture is classifying what escaped
        return None, exc, seen
    finally:
        urllib.request.urlopen = real


def selftest() -> int:
    problems: list[str] = []
    worlds: list[dict] = []
    import run_exp014 as X          # read-only: the pinned transport list, the live instrument
    import run_exp014  # noqa: F811 — the module object, for the settlement-path disclosure below

    # Record every file write this process makes WHILE the worlds run (restored before the receipts).
    writes_during_worlds: list[str] = []
    _real_write_text = Path.write_text

    def _watched_write_text(self, *a, **kw):
        writes_during_worlds.append(str(self))
        return _real_write_text(self, *a, **kw)

    Path.write_text = _watched_write_text

    def world(name, ok, detail):
        worlds.append({"world": name, "ok": bool(ok), "detail": detail})
        if not ok:
            problems.append(f"{name}: {detail}")
        return ok

    # ---------------------------------------------------------------- 1. the derivation
    subscripts = sorted(call_site_string_subscripts())
    accepted_lines = body_subscript_lines()
    fn_lines = len(inspect.getsourcelines(R.call_model)[0])
    world("derivation: string subscripts in the frozen call site",
          subscripts == ["choices", "message"],
          f"derived {subscripts} from inspect.getsource(run_exp008.call_model); "
          f"accepted args set is {sorted({(k,) for k in subscripts})}")
    world("derivation: the sanctioned raise SITES are named and strictly fewer than the function",
          sorted(accepted_lines) == [98, 103]
          and all(v == {"choices", "message"} for v in accepted_lines.values())
          and len(accepted_lines) == 2 < fn_lines,
          f"body-read lines {sorted(accepted_lines)} of {fn_lines} "
          f"(keys per line: { {k: sorted(v) for k, v in sorted(accepted_lines.items())} }) — the rest "
          "of `call_model` (request build, urlopen, json.load) can raise the same classes for a "
          "reason that is NOT the provider's envelope")

    # ---------------------------------------------------------------- 2. the live event, reproduced
    envelope = json.dumps({"error": {"message": "rate limited", "code": 429}}).encode()
    res, exc, seen = _call_with_body(envelope, max_tokens=4000)
    world("envelope: a body with no `choices` raises inside the frozen call site",
          isinstance(exc, KeyError) and exc.args == ("choices",),
          f"{type(exc).__name__}({exc.args}) from max_tokens={seen[0]['body'].get('max_tokens')} "
          f"on the frozen URL" if exc else f"no exception; returned {res!r}")
    world("envelope: the predicate FIRES on it (the repair)",
          bool(exc) and provider_casualty(exc) is True,
          "provider_casualty(envelope) is True")
    world("envelope: today's pinned list does NOT cover it (the live defect, reproduced)",
          bool(exc) and X.transport_casualty(exc) is False,
          "transport_casualty(envelope) is False — the pair stayed open until a human priced it")
    world("envelope: the request really went through the frozen call site",
          bool(seen) and seen[0]["url"] == R.OPENROUTER_URL
          and seen[0]["body"].get("model") == R.MODEL and seen[0]["timeout"] == 300,
          f"url={seen[0]['url']} model={seen[0]['body'].get('model')} timeout={seen[0]['timeout']}")

    # ---------------------------------------------------------------- 3. the second envelope shape
    res2, exc2, _ = _call_with_body(b"[{\"error\": \"not an object\"}]", max_tokens=6000)
    world("envelope shape 2: a body that is not a mapping raises TypeError AT A BODY-READ LINE",
          isinstance(exc2, TypeError) and provider_casualty(exc2) is True
          and X.transport_casualty(exc2) is False,
          f"{type(exc2).__name__}: {exc2} — predicate True (line "
          f"{_raise_site(exc2).tb_lineno} is a body read), pinned list False")

    # ---------------------------------------------------------------- 3b. the scope's own boundary
    world("boundary, disclosed: the LINE scope is proven by derivation, not by injection",
          True,
          "no fixture can raise a local TypeError at a NON-body line inside the frozen function "
          "without editing the frozen file (a sign-off event), so that direction is pinned by the "
          "derived line set above plus the local-defect poles below, and is named here rather than "
          "claimed as injected")

    # ---------------------------------------------------------------- 4. the control: a good body
    good = json.dumps({"choices": [{"message": {"content": "hello",
                                                "reasoning": "because"}}],
                       "usage": {"completion_tokens": 7, "total_tokens": 9}}).encode()
    res3, exc3, seen3 = _call_with_body(good, max_tokens=6000)
    world("control: a valid body still parses (the fixture drives the real call site, not a copy)",
          exc3 is None and res3 is not None and res3[0] == "hello" and res3[3] == 1
          and seen3[0]["body"].get("max_tokens") == 6000,
          f"returned content={res3[0]!r} n={res3[3]} at max_tokens=6000")

    # ---------------------------------------------------------------- 5. the poles that must NOT fire
    try:
        {"a": 1}["choices"]                     # same class, same key, raised in THIS frame
    except KeyError as local_choices:
        world("local defect: the same class and key raised outside the call site stays OPEN",
              provider_casualty(local_choices) is False,
              "provider_casualty(KeyError('choices') raised in this file) is False")
    try:
        raise KeyError("payload_text")
    except KeyError as local_other:
        world("local defect: an unlisted key stays OPEN (mirrors --dry step 7's own pole)",
              provider_casualty(local_other) is False,
              "provider_casualty(KeyError('payload_text')) is False")
    never_raised = KeyError("choices")
    world("no traceback: an unraised exception cannot open the door",
          provider_casualty(never_raised) is False,
          "provider_casualty(KeyError('choices') with __traceback__ None) is False")

    # ---------------------------------------------------------------- 6. the classes that must not move
    import http.client
    for exc_cls, want in ((TimeoutError("ssl read timed out"), True),
                          (http.client.IncompleteRead(b"55 bytes"), True),
                          (ConnectionResetError(104, "reset by peer"), True),
                          (SystemExit("REFUSING to record: no completion tokens"), False),
                          (AssertionError("reasoning trace missing"), False),
                          (ValueError("draw must be an integer"), False)):
        world(f"pinned-list pole unchanged: {type(exc_cls).__name__}",
              X.transport_casualty(exc_cls) is want and provider_casualty(exc_cls) is False,
              f"transport_casualty is {want} (unchanged) and provider_casualty is False")

    # ---------------------------------------------------------------- 7. no gap, no overlap
    res4, exc4, _ = _call_with_body(b"not json at all")       # a truncated/non-JSON body
    world("no gap: a non-JSON body is the transport family's (json.JSONDecodeError), not this one",
          isinstance(exc4, json.JSONDecodeError) and X.transport_casualty(exc4) is True
          and provider_casualty(exc4) is False,
          f"{type(exc4).__name__}: transport_casualty True, provider_casualty False")

    # ---------------------------------------------------------------- 8. the live store is untouched
    # Deliberately NO store write: this fixture never calls the ledger, never opens a trajectory and
    # never touches the recorder store, so it cannot race the live B1 driver. The settlement path
    # (`close_transport_casualty`) is the ONE part left to the clean window, where the ledger is
    # quiet. Proven, not asserted: every `Path.write_text` in this process is recorded while the
    # worlds run, and the list must be EMPTY (the receipts are written after this check).
    world("discipline: the worlds wrote to zero files (the live store cannot have been touched)",
          writes_during_worlds == [],
          f"Path.write_text calls in this process during the worlds: {writes_during_worlds} "
          "(the receipts are written after this check, and are the only writes this script makes)")

    Path.write_text = _real_write_text          # stop watching before writing the receipts
    # A READING, not a constant. The field said `False` from 09:35 EDT until the B2 boundary, when it
    # had been stale for nine hours: the class landed at the B1 boundary. It is now derived from the
    # runner's own source, with the needle assembled from two pieces so the census cannot count its own
    # literal: `wired` is True only when BOTH crash sites read the additive predicate and none reads
    # the bare one.
    _runner_src = (LAB / "scripts" / "run_exp014.py").read_text()
    _wired_needle = "transport_casualty(exc) or PE." + "provider_casualty(exc):"
    _bare_needle = "if transport_casualty(exc):"
    wired_sites = [i + 1 for i, ln in enumerate(_runner_src.splitlines()) if _wired_needle in ln]
    bare_sites = [i + 1 for i, ln in enumerate(_runner_src.splitlines())
                  if ln.strip() == _bare_needle]
    imports_pe = any(ln.strip().startswith("import provider_envelope_014 as PE") for ln in
                     _runner_src.splitlines())
    payload = {"experiment": "EXP-014", "at": f"{STAMP}", "instrument":
               "scripts/provider_envelope_014.py", "wired": bool(imports_pe and wired_sites
                                                                  and not bare_sites),
               "wired_reading": {"imported_as_PE": imports_pe, "wired_crash_sites": wired_sites,
                                 "bare_crash_sites": bare_sites,
                                 "runner_sha256": hashlib.sha256(
                                     (LAB / "scripts" / "run_exp014.py").read_bytes()).hexdigest()},
               "landed_at": "2026-09-15 14:30 EDT (the B1 boundary; journal tick 10)",
               "accepted_classes": [c.__name__ for c in _ENVELOPE_CLASSES],
               "accepted_args": [list(k) for k in sorted({(k,) for k in subscripts})],
               "accepted_lines": sorted(accepted_lines),
               "derived_from": "inspect.getsourcelines(run_exp008.call_model)",
               "not_exercised_here": (
                   "the settlement itself (close_transport_casualty against the real ledger) — it "
                   "writes the live book, so it belongs to the clean window's casualty_fixture_014 "
                   "extension; and a local TypeError at a NON-body line inside the frozen function, "
                   "which cannot be injected without editing a frozen file"),
               "worlds": worlds, "problems": problems,
               "worlds_total": len(worlds), "worlds_passed": sum(1 for w in worlds if w["ok"]),
               "writes_during_worlds": writes_during_worlds,
               "cost_usd": 0.0, "network": False, "key_read": False}
    RECEIPT_JSON.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    lines = [f"provider-error-envelope casualty class — selftest  ({len(worlds)} worlds)",
             f"accepted args (derived): {payload['accepted_args']}",
             f"accepted classes: {payload['accepted_classes']}   "
             f"accepted raise lines: {payload['accepted_lines']} of run_exp008.call_model",
             f"NOT exercised here: {payload['not_exercised_here']}"]
    for w in worlds:
        lines.append(f"  {'PASS' if w['ok'] else 'FAIL'}  {w['world']}  |  {w['detail']}")
    lines.append(f"problems: {problems if problems else 'none'}")
    lines.append("cost: $0.00 — no key read, no network, no store write")
    RECEIPT_LOG.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nreceipts: {RECEIPT_JSON.relative_to(LAB)} , {RECEIPT_LOG.relative_to(LAB)}")
    return 0 if not problems else 2


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    raise SystemExit(f"unknown argument(s) {argv!r}: this instrument is --selftest only "
                     "(the wiring lives in scripts/run_exp014.py at the clean window)")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
