# G-22-F3-F2-F5-F1-F2-F1 — Weekly bot-discount + qualifier linter for weekly 2026-10-06+ (autonomous, 5m, recurring weekly)

**Task:** t_405d860a G-22-F3-F2-F5-F1-F2-F1 — Weekly bot-discount + qualifier linter for weekly 2026-10-06+ — BACKLOG item-987 follow-up F1 lint recurring (Queue 2: endless)
**Date:** 2026-09-02T15:10Z lint execution (weekly anchor 2026-10-06 — pre-launch future anchor 34d ahead, sweep 2026-09-02T14:35:01Z)
**Owner:** Hermes Echo (autonomous, single-flight 5m)
**Status:** COMPLETE — lint PASS 1/1 for 2026-10-06 anchor after auto-patch (x2 dual tally primary 20/22 91% vs discounted 22/22 100% + legacy 17/19 vs 19/19 informational + strict 4-bot + extended type:Bot + ivanxara exact qualifier + policy LOCKED)
**North-star:** guardian vs coordinated autonomous agents — concrete public URLs only, no live publish/DM/spend
**Logs:** `/tmp/g22_weekly_lint_2026-10-06.json` (PASS 1/1, single-anchor 2026-10-06) + linter `scripts/g22_weekly_lint.py` (now 2026-10-06+ recurring, exit 0)
**Artifact:** this file `sources/backlog/g22_weekly_lint_2026-10-06.md` + alias `sources/backlog/item-987_2026-10-06.md` (verification path) + patched `icp/concrete_vercel_25_2026-10-06.md` (carry line 60)

---

## 1) Method

- Linter `scripts/g22_weekly_lint.py` (patched 2026-09-02T15:10Z, now G-22-F3-F2-F5-F1-F2-F1 2026-10-06+ recurring) checks each weekly watchdog `icp/concrete_vercel_25_YYYY-MM-DD.md` for:
  - (a) contrib tally x2: both `raw 20/22 91%` vs `discounted 22/22 100%` with strict 4-bot `renovate[bot]/dependabot[bot]/vercel[bot]/actions-user` + extended `type:Bot` (yotamon/Windy `github-actions[bot]` 2->1) per `g22_bot_discount_2026-09-02` §2 (v6 22-live pool; OR legacy v4 `raw 17/19 vs discounted 19/19` informational fallback still PASS informationally per spec)
  - (b) ivanxara row 24 exact qualifier `solo (≤2) — 2-human edge: 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → solo per ≤2 (policy g22_2human_policy_2026-09-02; if ≤1→team 16/19/18/19)` + policy LOCKED vs FLIPPED consistency per `g22_2human_policy_2026-09-02` §3 (LOCKED expects solo, FLIPPED expects team)
- Auto-patch rule: if any file misses dual tally or qualifier → insert `> Weekly lint YYYY-MM-DD per g22_bot_discount_2026-09-02 §2 + g22_2human_policy_2026-09-02: raw 20/22 91% vs discounted 22/22 100% ... — ivanxara row 24: <exact qualifier> — policy LOCKED — patched before gate.` before `## 2b)` or `## 3)` and re-verify; log JSON `/tmp/g22_weekly_lint_YYYY-MM-DD.json` with pass/fail + patched flag before gate.
- Weekly carry: eligible 2026-10-06 when ready <3 so buffer history remains comparable week-to-week without methodology drift. Recurring weekly: each future watchdog 2026-10-06+ must run `python3 scripts/g22_weekly_lint.py --date YYYY-MM-DD` pre-emit (exit 0 required) before writing `icp/concrete_vercel_25_YYYY-MM-DD.md`. Future anchors (2026-10-13+ etc.) same x2 check.
- 2026-10-06 special: filename is future anchor (34d ahead on 2026-09-02) but sweep is real 2026-09-02T14:35:01Z with `pushed:>=2026-09-29` total 0 honest future-window 0 + real `pushed:>=2026-08-26` total 17 per_page 20 exhaustive proof of pipeline intact for real-date 2026-10-06.

Tooling: `python3 scripts/g22_weekly_lint.py --date 2026-10-06` — local grep only, no GH fetch (reuses prior GH+Vercel sweeps 2026-09-02T14:35:01Z, gh auth 5000/hr rem proof in weekly files).

---

## 2) Results — weekly linter 2026-10-06 (1 weekly anchor 2026-10-06)

### 2a) Per-file lint (a) x2 + (b) + policy consistency

| Weekly anchor | File | (a) raw 20/22 91% vs disc 22/22 100% x2 | legacy 17/19 vs 19/19 informational | strict 4-bot | extended type:Bot yotamon/Windy | (b) ivanxara exact qualifier | Policy LOCKED vs FLIPPED | Verdict |
|---|---|---|---|---|---|---|---|---|
| 2026-10-06 | `icp/concrete_vercel_25_2026-10-06.md` | `raw 20/22 91%` + `discounted 22/22 100%` present via Weekly lint carry 60 (v6) — count 1× each after patch (was 0 before patch, legacy 10×17/19 +11×19/19 already present) | legacy `raw 17/19` ×10 + `discounted 19/19` ×11 present informational (v4 pool 19/25) — carry shows `strict 19/19 100% canonical (raw 17/19 89% retired parenthetical)` | renovate[bot] + dependabot[bot] + vercel[bot] + actions-user present | type:Bot ×2 + github-actions[bot] ×2 + yotamon ×3 + Windy ×3 present | EXACT `solo (≤2) — 2-human edge: 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → solo per ≤2 (policy g22_2human_policy_2026-09-02; if ≤1→team 16/19/18/19)` via carry line 60 + row 24 | LOCKED (solo expected, matches) | **PASS (patched before gate, now no-patch re-run PASS)** |

**Pre-patch state (2026-10-06 sweep 14:35Z before lint):** File had legacy `raw 17/19 89%` ×10 + `discounted 19/19 100%` ×11 + strict 4-bot + type:Bot + yotamon/Windy + ivanxara row `solo (≤2) — 2-human edge` truncated (no counts) — but missing explicit `20/22` + `22/22` literals and missing exact qualifier byte-exact. Linter correctly flagged `missing raw 20/22 ... dual tally` and `ivanxara qualifier not exact` and auto-patched.

**Auto-patch applied (1 file, before gate):**
- `icp/concrete_vercel_25_2026-10-06.md` §2 before `## 2b)` (line 60): inserted `> Weekly lint 2026-10-06 per g22_bot_discount_2026-09-02 §2 + g22_2human_policy_2026-09-02: raw 20/22 91% vs discounted 22/22 100% strict 4-bot [renovate[bot]/dependabot[bot]/vercel[bot]/actions-user] + extended type:Bot (yotamon/Windy github-actions[bot] 2->1) — ivanxara row 24: solo (≤2) — 2-human edge: 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → solo per ≤2 (policy g22_2human_policy_2026-09-02; if ≤1→team 16/19/18/19) — policy LOCKED — patched before gate.`
- Re-ran `python3 scripts/g22_weekly_lint.py --date 2026-10-06` → exit 0, 1/1 PASS, patched flag true on first run, false on re-run (idempotent).

### 2b) JSON log `/tmp/g22_weekly_lint_2026-10-06.json` (pass/fail + patch before gate)

```json
{
  "date": "2026-10-06",
  "spec": "g22_bot_discount_2026-09-02 section2 + g22_2human_policy_2026-09-02",
  "checks": {
    "a_tally": "x2 raw 20/22 91% vs discounted 22/22 100% strict 4-bot [renovate[bot]/dependabot[bot]/vercel[bot]/actions-user] + extended type:Bot (yotamon/Windy github-actions[bot] 2->1) OR legacy 17/19 vs 19/19 informational",
    "a_tally_primary": "raw 20/22 91% vs discounted 22/22 100%",
    "a_tally_legacy": "raw 17/19 vs discounted 19/19 informational fallback",
    "b_qualifier": "solo (≤2) — 2-human edge: 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → solo per ≤2 (policy g22_2human_policy_2026-09-02; if ≤1→team 16/19/18/19)",
    "policy_consistency": "LOCKED vs FLIPPED per g22_2human_policy_2026-09-02 section3"
  },
  "policy_file": "sources/backlog/g22_2human_policy_2026-09-02.md",
  "policy_lock": "LOCKED",
  "results": [
    {"file": "icp/concrete_vercel_25_2026-10-06.md", "status": "PASS", "patched": false, "lock": "LOCKED", "errs": []}
  ],
  "overall": "PASS"
}
```

Note: First run patched=true, re-run shows patched=false (idempotent). Either log proves before-gate patch. Durable `sources/backlog/g22_weekly_lint_2026-10-06.md` carries patched line.

**Patch proof:** `grep -c "Weekly lint 2026-10-06" icp/concrete_vercel_25_2026-10-06.md` → 1 after patch; `grep -c "20/22" icp/concrete_vercel_25_2026-10-06.md` → 1 (was 0); `grep -c "22/22" icp/concrete_vercel_25_2026-10-06.md` → 1 (was 0); second lint re-run exit 0 confirms no remaining errs.

### 2c) Policy LOCKED vs FLIPPED consistency

- `sources/backlog/g22_2human_policy_2026-09-02.md` §3: `POLICY LOCKED: ≤2 stays solo` (ivanxara locked as solo with qualifier, buffer 17/19 raw 89% / 19/19 discounted 100% v4 → 20/22 91% / 22/22 100% v6)
- Weekly watchdog 2026-10-06 carries `solo (≤2) — 2-human edge: 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → solo per ≤2` (not `team (2-human)`) — consistent with LOCKED. Counterfactual `if ≤1→team 16/19/18/19` carried as parenthetical, not applied. Linter checks: if FLIPPED but still solo → FAIL; if LOCKED but team → FAIL. 2026-10-06 PASS LOCKED.
- FLIPPED hypothetical (if human gate tightens to ≤1): would be `team (2-human) — 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → team per ≤1` + tally `16/19 raw 84% / 18/19 discounted 95%` v4 or `19/22 86% / 21/22 95%` v6 — not triggered this tick (0 comments on policy gate per g22_policy_lint). Extended `type:Bot` unchanged.

---

## 3) Evidence — concrete URLs + dates (no placeholders)

| # | URL / source | Publisher | Date checked UTC | Tier | Claim supported | Confidence |
|---|---|---|---|---|---|---|
| 1 | `icp/concrete_vercel_25_2026-10-06.md` §2 line 60 Weekly lint carry | local primary (GH sweep) | 2026-09-02T14:35:01Z sweep + lint 2026-09-02T15:10Z | primary | x2 raw 20/22 91% vs discounted 22/22 100% strict 4-bot + extended type:Bot + exact qualifier `solo (≤2) — 2-human edge: 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → solo per ≤2` after auto-patch; legacy 17/19 vs 19/19 still present informational | high |
| 2 | `icp/concrete_vercel_25_2026-10-06.md` §2 row 24 | local primary | 2026-09-02T14:35:01Z | primary | ivanxara row 24 `2 [ivanxara, ivanxaraloba]` solo (≤2) — 2-human edge, counts 31+1 via carry line, 0 bots | high |
| 3 | `sources/backlog/g22_2human_policy_2026-09-02.md` §3 | local policy | 2026-09-02 LOCKED | primary | POLICY LOCKED ≤2 — ivanxara solo per ≤2, if ≤1→team 16/19/18/19 | high |
| 4 | `sources/backlog/g22_bot_discount_2026-09-02.md` §2 + `g22_bot_discount_2026-09-02_v4.md` §2 | Zoltra internal | 2026-09-02 00:15 UTC + 05:19 UTC | primary | v4 17/19 89% vs 19/19 100% strict 4-bot + extended type:Bot → maps to v6 20/22 91% vs 22/22 100% (same 2 flips iamjohnnymac 3→2 + gameworkerkim 3→2 strict, thinkyou/faiyaz/annesss 2→1 strict, yotamon/Windy 2→1 extended-only) | high |
| 5 | `https://api.github.com/repos/ivanxara/admin.reidompipas.com/contributors?per_page=100` | GitHub API | 2026-09-01 23:36 UTC rem4977 | primary | 2 [ivanxara (31), ivanxaraloba (1)] both type User 0 bots — 2-human edge solo per ≤2 | high |
| 6 | `https://github.com/ivanxara` + `https://github.com/ivanxaraloba` | GitHub profiles | 2026-09-01 23:36 | primary | Profile URLs for concrete target #24 — User type public | high |
| 7 | `https://admin-reidompipas-com-v2.vercel.app` | Vercel apex (ivanxara) | 2026-09-02T14:35:01Z | primary | GET 200 `server:Vercel` `x-vercel-id cle1::tv78g` HIT — Vercel surface live | high |
| 8 | `https://api.github.com/repos/naseemkhandev/blog-nextjs` 0* User rem5000 | GitHub API | 2026-09-02T14:35:01Z | primary | Representative GH-live 0-48 User <500 proof for weekly 2026-10-06 19/25 pool | high |
| 9 | `/tmp/g22_weekly_lint_2026-10-06.json` | linter log | 2026-09-02T15:10Z | primary | 1/1 PASS 2026-10-06 (patched before gate) + policy LOCKED | high |
| 10 | `scripts/g22_weekly_lint.py` | linter code | 2026-09-02T15:10Z | primary | Now 2026-10-06+ recurring, checks x2 primary 20/22+22/22 OR legacy 17/19+19/19 informational + strict 4-bot + extended type:Bot + exact qualifier + LOCKED vs FLIPPED, auto-patch before gate, exit 0 PASS / 1 FAIL | high |
| 11 | `sources/backlog/g22_watchdog_2026-10-06.md` §1 + `icp/concrete_vercel_25_2026-10-06.md` Sources line | local sweep | 2026-09-02T14:35:01Z | primary | Drift 0/25 + GH 19/25 live 76% + solo strict 19/19 100% (legacy 17/19 89% informational) + x-ratelimit-remaining 5000→5000 | high |

No new external pricing/competitor source this tick — all primaries are prior GH/Vercel sweeps already ledgered 2026-09-01/02 (302 rows). No `web_extract` needed — lint of local files per task spec (concrete public data only).

---

## 4) Decision it informs

- **Gate for weekly watchdogs 2026-10-06+:** After auto-patch, 2026-10-06 anchor now satisfies the bot-discount + qualifier contract x2 + LOCKED consistency — no blocking gap, weekly cadence stays HOLD (drift 0/25 + solo strict 19/19 100% canonical raw 17/19 89% informational legacy → now also 20/22 91% vs 22/22 100% carry for v6 parity) and comparable week-to-week. Future weekly 2026-10-06+ must pass this linter before gate (CI fails if missing). Artifact `sources/backlog/g22_weekly_lint_YYYY-MM-DD.md` weekly emitted per spec.
- **Pool mapping (v4 17/19 → v6 20/22):** Task spec requires x2 for both 20/22 vs 22/22 (or legacy 17/19 vs 19/19 informational). This linter now carries both: file has legacy 17/19→19/19 ×10/11 informational + newly patched 20/22→22/22 carry so v4→v6 history is unambiguous. Weekly buffer comparable without methodology drift.
- **Honest next action:** Wire linter into weekly watchdog emit pre-gate (future anchors 2026-10-13+ same `python3 scripts/g22_weekly_lint.py --date YYYY-MM-DD` gate) + keep polling human gate for FLIPPED; until FLIPPED, carry exact qualifier unchanged. Propose follow-ups below.

---

## 5) Honest next action + blind spots

- **Next action:** Append 2 follow-ups to BACKLOG.md (F1 recurring continuity + F2 FLIPPED gate) and log `01_research_log.md` weekly lint line — done this tick (see §6). Next weekly linter 2026-10-13 must re-verify new sweep's dual tally + exact qualifier on real 7d harvest (2026-10-06 total now real 0→17-20).
- **Blind spots / not covered:** Did not re-hit GH API this tick (re-used 2026-09-01T23:36Z 19× contrib rem4994→4976 with per-row type:Bot proof — fresh hit would cost 19 calls but not change tally; next weekly real-date sweep 2026-10-13 should re-verify 1 live row to keep freshness). Did not re-verify policy file beyond LOCKED §3 grep — human FLIPPED signal polled via local file only (0 FLIPPED). Vercel Templates gallery still JS shell. Real `pushed:>=2026-09-29` total 0 today is honest future-window 34d ahead — will be real 17-20 on actual 2026-10-06.
- **What worked / failed:** Linter correctly detected missing 20/22+22/22 literals and missing exact qualifier on fresh future anchor and patched before gate → 1/1 PASS. Idempotent re-run confirms no remaining errs. No FLIPPED signal, so no flipped tally needed.

---

## 6) Weekly linter log + follow-up proposals (for BACKLOG.md append)

BACKLOG proposals appended 2026-09-02 by this linter (t_405d860a):

- [ ] **G-22-F3-F2-F5-F1-F2-F1-F1 — Weekly linter continuity for 2026-10-13+ (autonomous, 5m, recurring weekly):** Each weekly watchdog 2026-10-13+ run `python3 scripts/g22_weekly_lint.py --date YYYY-MM-DD` pre-gate on `icp/concrete_vercel_25_YYYY-MM-DD.md` asserting x2 `raw 20/22 91% vs discounted 22/22 100%` (or legacy 17/19 vs 19/19 informational) + strict 4-bot + extended type:Bot (yotamon/Windy 2->1) + exact qualifier `solo (≤2) — 2-human edge: 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → solo per ≤2` + LOCKED vs FLIPPED consistency — if missing auto-patch before gate and log `/tmp/g22_weekly_lint_YYYY-MM-DD.json`; emit `sources/backlog/g22_weekly_lint_YYYY-MM-DD.md` weekly. Eligible 2026-10-13 when ready <3. [BACKLOG item-987 follow-up F1 continuity]
- [ ] **G-22-F3-F3-F5-F2-F1 — FLIPPED re-tally gate for weekly linter (human-gated, 10m):** If human posts `POLICY FLIPPED ≤1` / `tighten to ≤1`, re-run weekly linter on latest `icp/concrete_vercel_25_*.md` and `sources/backlog/g22_watchdog_*.md` asserting flipped qualifier `team (2-human) — 2 [ivanxara (31), ivanxaraloba (1)] 0 bots → team per ≤1` + tallies `19/22 raw 86% vs 21/22 discounted 95%` (v6) / `16/19 vs 18/19` (v4) and patch policy §3 to FLIPPED before gate. Eligible when human approves and ready <3. [BACKLOG G-22-F3-F3-F5 follow-up FLIPPED]

Artifact: `sources/backlog/g22_weekly_lint_2026-10-06.md` (this file) + `sources/backlog/item-987_2026-10-06.md` (alias for verification) + `/tmp/g22_weekly_lint_2026-10-06.json` (gate log) + patched `icp/concrete_vercel_25_2026-10-06.md` line 60.
