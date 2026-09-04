"""Threshold-responder worker: worker-spec.md section 2 loop, verbatim.

Scripted (zero LLM). reasoning_kind='rule_trace' in every trajectory step --
honestly labeled; live runners must persist model traces instead (AGENTS.md).
"""
import json
import uuid

from hill import decayed_strength

EXPLORE_PRIOR = 0.50  # s_eff for regions with no attract trail (harness param)


class Worker:
    def __init__(self, worker_id, skills, explore_budget=3):
        self.id = worker_id
        self.skills = skills  # {skill_tag: 0..1}, self-declared (spec section 3)
        self.explore_budget = explore_budget
        self.steps = []  # trajectory steps (rule traces)
        self.tool_calls = 0
        self.claim_conflicts = 0
        self.idles = 0

    def skill_match(self, tag):
        return self.skills.get(tag, 0.15)

    def step(self, hill, mission_id, harness, handlers, snapshot=None):
        """One perceive -> claim -> act -> emit -> reinforce cycle."""
        H = harness
        view = snapshot if snapshot is not None else hill.perceive(mission_id)
        scored = []
        for rid, bundle in view.items():
            r = bundle["region"]
            if r["claimed_by"] is not None:
                continue  # dup-0: someone is there
            if r["status"] not in ("open", "claimed"):
                continue
            s_attract, inhibit_hot = 0.0, False
            freshest_div = 0.33
            for t in bundle["trails"]:
                age = t["age_min"] or 0.0
                s_eff = decayed_strength(t["strength"], age,
                                         t["evidence_diversity"],
                                         r["pressure"])
                if t["kind"] == "attract":
                    if s_eff > s_attract:
                        s_attract = s_eff
                        freshest_div = t["evidence_diversity"]
                elif s_eff > 0.5:
                    inhibit_hot = True
            # F-1: method choice reads lineage (which approaches already failed
            # with a still-fresh inhibit), not just max attract strength.
            failed = hill.failed_methods(rid)
            approach = "approach-B" if "approach-A" in failed else "approach-A"
            s_use = s_attract if s_attract > 0 else 1.0
            # Skill modulates (0.5..1.0), never vetoes: threshold gates
            # pressure*s on hill-side signals; skill decides depth of fit.
            score = (r["pressure"] * s_use
                     * (0.5 + 0.5 * self.skill_match(r["skill_tag"])))
            # F-2/F-3: quorum-aware scoring from hill state. Your own repeat
            # pass adds no worker-distinctness while quorum still needs other
            # minds -> heavily discounted, go work elsewhere. A region with
            # passes you haven't contributed to gets a confirmation bonus ->
            # cross-recruitment without any assigner. Once >=2 distinct
            # workers have passes, any confirmation closes at full score.
            n_passes, n_workers = hill.quorum_progress(rid)
            own = hill.own_pass_count(rid, self.id)
            quorum = H.get("quorum_size", 3)
            if own > 0 and n_workers < 2:
                score *= 0.4
            elif own == 0 and 0 < n_passes < quorum:
                score += 0.30
            scored.append((score, rid, r, approach, s_attract, freshest_div))
        scored.sort(reverse=True)

        # CLAIM: best above recruitment threshold, else scout, else idle.
        target = None
        for score, rid, r, approach, s_att, div in scored:
            if score >= H["recruitment_threshold"]:
                target = (rid, r, approach, False)
                break
        if target is None and self.explore_budget > 0 and scored:
            _s, rid, r, approach, _a, _d = scored[0]
            target = (rid, r, approach, True)
            self.explore_budget -= 1
        trace = {"reasoning_kind": "rule_trace",
                 "candidates": [(rid, round(sc, 3)) for sc, rid, _r, _a,
                                _sa, _d in scored]}
        if target is None:
            self.idles += 1
            trace.update({"decision": "IDLE", "reason": "no candidate above "
                          "threshold, scout budget spent"})
            self.steps.append(trace)
            return trace

        rid, r, approach, is_scout = target
        if not hill.try_claim(rid, self.id,
                              lease_min=H.get("claim_lease_min", 10)):
            self.claim_conflicts += 1
            # Conflict path: fall to next-best unclaimed region.
            fell_back = False
            for _sc, rid2, r2, app2, _a, _d in scored:
                if rid2 == rid:
                    continue
                if hill.try_claim(rid2, self.id,
                                  lease_min=H.get("claim_lease_min", 10)):
                    rid, r, approach = rid2, r2, app2
                    fell_back = True
                    break
            if not fell_back:
                trace.update({"decision": "IDLE",
                              "reason": "claim_conflict, no fallback"})
                self.steps.append(trace)
                return trace
            trace["claim_conflict_on"] = rid
        trace.update({"decision": "SCOUT" if is_scout else "CLAIM",
                      "region": rid, "approach": approach})

        # ACT: run the region handler (toy stand-in for a tool session).
        self.tool_calls += 1
        passed, note = handlers[rid](approach)
        trace.update({"test": "pass" if passed else "fail", "note": note})

        # EMIT + REINFORCE + RELEASE.
        aid = hill.emit_artifact(rid, self.id,
                                 "%s %s via %s" % (
                                     "fixes" if passed else "fails", rid,
                                     approach),
                                 approach, "pass" if passed else "fail")
        trace["artifact"] = aid
        hill.reinforce(rid, aid, passed, r["pressure"],
                       trail_counter=uuid.uuid4().hex[:6])
        hill.release_claim(rid, self.id)
        done = hill.completion_check(rid,
                                     quorum_size=H.get("quorum_size", 3))
        trace["region_done"] = done
        self.steps.append(trace)
        return trace

    def persist(self, hill, mission_id, outcome):
        tid = "traj-%s-%s" % (self.id, uuid.uuid4().hex[:6])
        hill.db.execute(
            "INSERT INTO trajectories VALUES (?,?,?,?,?,?,?,?,?)",
            (tid, mission_id, self.id, "toy-scripted",
             json.dumps(self.steps), "rule_trace_inline", self.tool_calls,
             round(self.tool_calls * 0.11, 2), outcome),
        )
        hill.db.commit()
        return tid
