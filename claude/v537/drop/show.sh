#!/bin/bash
# Waits for one run of the queue and prints what the trace says around the item that is put down.
#   bash claude/v537/drop/show.sh NAME
cd "/h/OpenMW PS3" || exit 1
until grep -q " $1 [0-9]*$" claude/v536/logs/queue.log; do sleep 2; done
R="openmw-ps3/$(python -B -c "import json,sys;print(json.load(open('claude/v536/run/out/'+sys.argv[1]+'/run.json'))['run'].replace(chr(92),'/'))" "$1")"
tr -d '\0\r' < "$R/TTY.log" | grep -a -o '\[P536\] .*' | cut -c8-190 | grep -a "PAD\|DRAG\|GROUND\|DUMP [a-z0-9-]* player\|DONE\|FAIL" | sed 's/ worn=.*//'
date +%T
