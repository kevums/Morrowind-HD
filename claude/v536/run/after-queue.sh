#!/bin/bash
# When the queue has ended: one loop of the soak on the delivered build, with the console's settings (as in full-twin).
#   bash claude/v536/run/after-queue.sh NAME [LOOPS] [HOURS]
cd "/h/OpenMW PS3" || exit 1
until tail -1 claude/v536/logs/queue.log | grep -q "queue ended"; do sleep 5; done
python -B claude/v536/run/soak.py "$1" --link full537q --mods 537 --loops "${2:-1}" --hours "${3:-0.5}" --display packed --quality Quality --resolution On \
  --switch ground-overlap-off --switch no-reduced-zcull --switch ordinary-census --switch spu-skin --switch spu-replay --switch spu-async --switch spu-pack \
  --switch performance-exterior-range=2048 > "claude/v536/logs/run-$1.log" 2>&1
echo "$1 $?" >> claude/v536/logs/queue.log
