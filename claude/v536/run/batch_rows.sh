# The inventory's edited scripts on stow536a, then the boat and boarding on the same build (hull -g), all profiled.
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; P="H:/OpenMW PS3/claude/v536/run/prof"
run() {   # name plan
  python -B claude/v536/run/prof/record.py stow536a "$P/$1.samples" 900 $1 > $L/sampler-$1.log 2>&1 &
  python -B claude/v536/run/go.py $1 --link stow536a --plan $2 --limit 700 > $L/run-$1.log 2>&1; echo "$1 $?"
  wait
}
run browse-3 browse
run ride-4 ride
run board-6 boarding
