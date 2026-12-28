# Usage (WSL): bash test.sh STAGE [TEST.lua] [seeds]
# STAGE is a folder made by make537.py. The 5.36 tests (5.35 against the edited scripts), and the ones made for 5.37.
cd "$(dirname "$0")"
ulimit -v 3000000
B=/home/kevums/.cache/openmw-ps3/claude-v536/host-lua-plain
P=USRDIR/userdata/openmw/inventory-redone/content/scripts
T=$(mktemp -d); cp -r "/mnt/h/OpenMW PS3/claude/v536/work/stage535/$P" $T/old; cp -r "$1/$P" $T/new
for t in ${2:-*_test.lua}; do
  for s in $(seq 1 ${3:-6}); do $B/lua $t $T/old $T/new $s > $T/log 2>&1 || { cat $T/log; echo "$t seed $s FAILED"; exit 1; }; done
  echo "$t: $(tail -n 1 $T/log)"
done
