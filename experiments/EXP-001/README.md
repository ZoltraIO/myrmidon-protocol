# EXP-001 Scaffold

This experiment is pending execution.

Run (from myrmidon-protocol):
  python hills/hill-v0/run.py --seed 1 --task multi-failure-debug

Compare:
  for hill in hill-v0 hill-v07 hill-v09; do
    echo "=== $hill ==="
    python hills/$hill/run.py --seed all --bench stigmergy
  done

Results: results.md + results.json
Metrics: success %, cost, tool_calls, duplicated_claims, recovery_after_failure, hallucination_rate, diversity
Branch: hill/v09-local-evaporation
