# Emulator runs one after the other from a list that may grow at its end while this works.
#   bash queue.sh LIST [FIRST_LINE]     each line: [shots] [prof] NAME --link ... (go.py's arguments); "# ..." is skipped;
#   "until FILE" waits for a file; an empty line or the end stops. Results: logs/queue.log ("line NAME exit").
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; O=claude/v536/run/out; n=$((${2:-1} - 1))
while true; do
  n=$((n + 1)); line=$(sed -n "${n}p" "$1" | tr -d '\r'); [ -z "$line" ] && break
  case "$line" in \#*) continue;; esac
  set -- "$1" "$2" $line; list=$1; shift 2
  if [ "$1" = until ]; then until [ -e "$2" ]; do sleep 3; done; set -- "$list" ""; continue; fi
  shots=; prof=
  while [ "$1" = shots ] || [ "$1" = prof ]; do [ "$1" = shots ] && shots=1 || prof=1; shift; done
  name=$1; link=$(echo "$*" | sed 's/.*--link \([^ ]*\).*/\1/')
  [ -n "$shots" ] && python -B claude/v536/run/shots.py $O/$name/shots 900 > $L/shots-$name.log 2>&1 &
  [ -n "$prof" ] && python -B claude/v536/run/prof/record.py $link "H:/OpenMW PS3/claude/v536/run/prof/$name.samples" 900 $name > $L/sampler-$name.log 2>&1 &
  python -B claude/v536/run/go.py "$@" > $L/run-$name.log 2>&1; echo "$n $name $?" >> $L/queue.log
  wait; set -- "$list" ""
done
echo "queue ended before line $n" >> $L/queue.log
