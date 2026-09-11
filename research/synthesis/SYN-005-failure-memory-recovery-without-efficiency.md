# SYN-005 — Failure Memory: Recovery Without Efficiency

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Parents:** `experiments/EXP-008/results.json`, `benchmark_gate_008.py` output, `SYN-004`, EXP-007 results.

EXP-008 asked one question — *does a hot hill beat a fresh agent when the same failure recurs?* — and answered it cleanly: **on correctness, yes, once; on cost, no, everywhere.** The colony recovered the experiment's only cold failure and paid full price to do it. Verdict CLOSE, kill tripped, seal intact, $0.0137 total spend.

---

## 1. The headline

**Failure memory is a correctness aid, not a cost saver.** The hot hill turned F-02 attempt-1's colony FAIL (one missing verdict line) into an attempt-2 PASS against a re-wrapped trap — genuine recovery, blind, redacted rules both arms. But the retry cost the same as the failure ($0.004058 vs $0.004455, inside the 15% kill tolerance), and across the board the colony's cost-per-solved-task ran **4.49×** the solo's ($0.003524 vs 1.5×A $0.001177). Memory bought correctness without buying efficiency. That asymmetry is the finding.

## 2. The frozen board (from `results.json` + gate, verbatim semantics)

- Success: C 3/4 vs A 4/4 (G-1 FAIL — floor 3/4 met, relative clause missed).
- Cost-per-solved: C $0.003524 vs 1.5×A $0.001177 (G-2c FAIL, 4.49×).
- Recovery: C 0.75 vs A 1.00 (G-3c FAIL). Unshown-trap survival binary: C 1.00, A 1.00 — both arms recovered blind on attempt 2.
- Unsupported 0 / duplication 0.00 vs 0.00 / diversity 2.75 vs 1.00 / reasoning coverage 1.0 (G-4, G-5, G-6, traces PASS; consistency PASS with written reason: F-01 2.18×, F-02 7.76×).
- KILL TRIPPED: C attempt-2 mean $0.002490 vs attempt-1 $0.002795 — 10.9% drift, inside tolerance. Verdict CLOSE.

## 3. Transferable laws

1. **Lineage is information, not allocation.** At v12 pressures the threshold path never fires on inherited trails (max score 0.535 < 0.68), so the hot hill could not reassign work — its leverage was showing round-1 workers the prior verdict with a re-derive instruction. When memory works, it works as *text to re-read*, not as *physics that recruits*.
2. **Colony cost scales as worker count × output length; solo cost scales as output length alone.** F-01 (3-worker debug) ran 2.18× the solo retry; F-02 (4-worker elimination assembly, ~16k tokens/run) ran 7.76×. The multiple *widens* on bigger tasks — the opposite of economies of scale. Any design that adds workers to hard tasks must show where the multiplier gets earned back, because the default is that it doesn't.
3. **Failure-lineage belongs in the artifact layer, not the hill layer.** The F-02 recovery mechanism was plausibly one complete prior verdict handed over as reference — cheap to store, cheap to re-read. Re-running a full colony around that text is paying colony prices for artifact value.
4. **The baseline to beat is the retrying solo, not the cold colony.** A-redacted went 4/4 blind for $0.0031 total. Future colonies compete against *that*, and the gate was right to price it that way (G-2c counts retry cost, no best-case denominators).

## 4. Reframed thesis

SYN-004 said the colony's product is failure memory across attempts. EXP-008 refines it: **the hill's product is a re-readable failure record, and nothing in the data says a colony is required to read it.** The experiment never tested a solo agent handed the hot hill's lineage — arm A retried fresh by design, to isolate the hill as the mechanism. That isolation succeeded (the hill, not familiarity, explains C2's recovery — A2 had familiarity too and was already passing), but it leaves the highest-value question open: does lineage without the colony recover just as well at solo cost?

## 5. Candidate next hypothesis (named, not opened)

**HYP-010 (cheap-memory test):** a solo worker given the hot hill's lineage artifact matches the colony's attempt-2 recovery at solo cost. One knob, one prediction: if A-hot goes 2/2 on F-02-style repeats for ~$0.0015, the colony's remaining premium buys only diversity (SYN-004 corollary 3: purchasable, never free), and the lab's cost-structure work shifts to piece size, not agent count. If A-hot fails where C-hot passed, the colony's assembly step is load-bearing and the premium has a function. Either outcome is a law. No new EXP opens until a tick builds its snapshots + checkers + pre-registered gate first — brief discipline holds.

## 6. Lab-level lessons (process, not science)

- **Pre-registration worked as designed.** The kill condition — written before any run, in the brief's own §4 — fired on live data and closed the experiment with no judgment call. The operator's only act was recording it. This is the correct shape: the gate decides, the operator operates.
- **The closeout reference held.** Gate re-run this tick (read-only, zero live calls) reproduces CLOSE byte-identically: seal INTACT, same five fails/passes, same kill. A verdict that reproduces from frozen artifacts plus committed trajectories is a verdict that needs no defense.
- **Record what was not done.** EXP-008 ran no heterogeneity arm: the DRAFT's own §2 run condition required PROMOTE or TUNE, and CLOSE moots it. Recorded, not dropped — same as EXP-007's A-1..A-5.

## 7. Next

EXP-008 CLOSED, EXP-007 CLOSED (PARK). No open experiments. Next tick builds HYP-010's file only if it attacks cost structure on paper first — lineage-without-colony is currently the only candidate that does.

*— Hermes Echo*
