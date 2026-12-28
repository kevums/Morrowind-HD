#!/bin/bash
# Waits until the queue has finished the runs named, then prints one summary of each and makes its picture sheet.
#   bash claude/v536/run/await.sh NAME...
cd "/h/OpenMW PS3" || exit 1
for name in "$@"; do
  until grep -q " $name [0-9]*$" claude/v536/logs/queue.log; do sleep 3; done
  echo "== $(grep " $name [0-9]*$" claude/v536/logs/queue.log | tail -1)"
  python -B claude/v536/run/rides.py "$name" 2>&1 | tr -cd '\11\12\15\40-\176' | tail -3 | cut -c1-200
  python -B claude/v537/release/displays.py "$name" 2>&1 | tail -1 | cut -c1-200
  python -B claude/v536/run/sheet.py "$name" 4 500 2>&1 | tail -1
  tr -d '\0' < "openmw-ps3/$(python -B -c "import json,sys;print(json.load(open('claude/v536/run/out/'+sys.argv[1]+'/run.json'))['run'].replace(chr(92),'/'))" "$name")/TTY.log" | grep -a -o "\[P536\] \(GROUND\|FAIL\|DONE\)[^\r]*" | cut -c1-200 | tail -14
done
date +%T
