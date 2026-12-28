# Waits until the test list has done the runs named (or one of them went wrong) and prints what each showed.   bash claude/v536/run/tell.sh NAME...
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs/queue.log
from=$(wc -l < "$L"); from=$((from > 14 ? from - 14 : 1))
while true; do
  left=0; bad=0
  for n in "$@"; do line=$(tail -n +"$from" "$L" | grep " $n [0-9]*$" | tail -1); [ -z "$line" ] && left=1; case "$line" in "") ;; *" 0") ;; *) bad=1;; esac; done
  [ "$left" = 0 ] || [ "$bad" = 1 ] && break
  sleep 5
done
date +%T; tail -n +"$from" "$L"
for n in "$@"; do
  [ -f "claude/v536/run/out/$n/run.json" ] || { echo "=== $n: not there"; continue; }
  echo "=== $n"; python -B claude/v536/run/rides.py "$n" 2>&1 | grep -v "no skeleton" | grep -A9 "DONE\|FAIL\|problems" | cut -c1-200; python -B claude/v536/run/hostload.py "$n"
  [ -d "claude/v536/run/out/$n/shots" ] && python -B claude/v536/run/sheet.py "$n" 5 384
done
tail -4 claude/v536/logs/other-emulator.log
