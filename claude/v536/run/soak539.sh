#!/bin/bash
# The long run with 5.39's files, otherwise as soak538.sh's soak-long (console settings, 1080p frame packing). After the test list has ended it waits until the other
# project's emulator has been off for ten minutes: an hour beside each other would disturb both.
#   bash claude/v536/run/soak539.sh NAME [LOOPS] [HOURS]
cd "/h/OpenMW PS3" || exit 1
until tail -1 claude/v536/logs/queue.log | grep -q "queue ended"; do sleep 5; done
quiet=0
while [ "$quiet" -lt 40 ]; do
  if python -B -c "import sys; sys.path.insert(0, 'claude/v536/run'); import mine; sys.exit(1 if mine.emulators() else 0)"; then quiet=$((quiet + 1)); else quiet=0; fi
  sleep 15
done
python -B claude/v536/run/soak.py "$1" --link take539q --mods 539 --loops "${2:-20}" --hours "${3:-1.4}" --display packed --quality Quality --resolution On \
  --switch ground-overlap-off --switch no-reduced-zcull --switch ordinary-census --switch spu-skin --switch spu-replay --switch spu-async --switch spu-pack \
  --switch performance-exterior-range=2048 > "claude/v536/logs/run-$1.log" 2>&1
echo "$1 $?" >> claude/v536/logs/queue.log
