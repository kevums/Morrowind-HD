#!/bin/bash
# The two-hour soak with 5.38's files and the console's settings. Start it after the package has been handed over; it waits for the queue's end.
#   bash claude/v536/run/soak538.sh NAME [LOOPS] [HOURS]
cd "/h/OpenMW PS3" || exit 1
until tail -1 claude/v536/logs/queue.log | grep -q "queue ended"; do sleep 5; done
python -B claude/v536/run/soak.py "$1" --link full537q --mods 538 --loops "${2:-40}" --hours "${3:-2.2}" --display packed --quality Quality --resolution On \
  --switch ground-overlap-off --switch no-reduced-zcull --switch ordinary-census --switch spu-skin --switch spu-replay --switch spu-async --switch spu-pack \
  --switch performance-exterior-range=2048 > "claude/v536/logs/run-$1.log" 2>&1
echo "$1 $?" >> claude/v536/logs/queue.log
