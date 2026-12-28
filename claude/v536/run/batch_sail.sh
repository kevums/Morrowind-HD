# The build with cheaper contacts and the view change that keeps resources: boarding, inventory and ride, all profiled.
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; P="H:/OpenMW PS3/claude/v536/run/prof"
run() {   # name plan
  python -B claude/v536/run/prof/record.py sail536a "$P/$1.samples" 900 $1 > $L/sampler-$1.log 2>&1 &
  python -B claude/v536/run/go.py $1 --link sail536a --plan $2 --limit 700 > $L/run-$1.log 2>&1; echo "$1 $?"
  wait
}
run board-5 boarding
run pack-2 pack
run ride-3 ride
