#!/bin/bash
# Links 5.39 as soon as the two-hour soak has ended (the PC's memory does not carry both).
cd "/h/OpenMW PS3" || exit 1
until grep -q "^soak-long [0-9]" claude/v536/logs/queue.log; do sleep 5; done
echo "soak ended $(date +%T)"
claude/v536/tools/w.sh <<'END'
bash claude/v539/links/run_full_539.sh
END
echo "link ended $(date +%T) with $?"
