#!/bin/bash
# EXP-011 phase 4 driver — the six remaining pre-registered arms (brief section 7 step 4).
# Order matters: the cold colony arms run first because the attempt-2 colony arms inherit
# their attempt-1 hill; the two solo hot arms need only the A-0-admitted cold solo.
# Zero-write to frozen trees: every arm runs in its own /tmp copy (runner law).
# Usage: bash experiments/EXP-011/run-phase4-arms.sh
set -u
cd "$(dirname "$0")/../.." || exit 9
LOG=${LOG:-/tmp/exp011_arms.log}
: > "$LOG"
run() {
  echo "===== ARM $1 $2 attempt-$3 START $(date +%H:%M:%S) =====" | tee -a "$LOG"
  python3 scripts/run_exp011.py "$1" "$2" "attempt-$3" >> "$LOG" 2>&1
  local rc=$?
  echo "===== ARM $1 $2 attempt-$3 EXIT $rc $(date +%H:%M:%S) =====" | tee -a "$LOG"
  return 0
}
run C_retry  J-01 1
run C_single J-01 1
run A_R1     J-01 2
run A_R2     J-01 2
run C_retry  J-01 2
run C_single J-01 2
echo "===== ALL ARMS DONE $(date +%H:%M:%S) =====" | tee -a "$LOG"
