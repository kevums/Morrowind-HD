# Pictures of the inventory window: 5.35 exactly as released, then the new engine with the edited scripts.
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; O=claude/v536/run/out
run() {   # name link mods
  python -B claude/v536/run/shots.py $O/$1/shots 700 > $L/shots-$1.log 2>&1 &
  python -B claude/v536/run/go.py $1 --link $2 --mods $3 --plan look --limit 700 > $L/run-$1.log 2>&1; echo "$1 $?"
  wait
}
for item in "$@"; do run $item; done     # each "name link mods"
