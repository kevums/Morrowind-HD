# Census, boarding and inventory runs of the lean build; the inventory run also on the build before it.
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; go() { python -B claude/v536/run/go.py "$@"; }
for m in 7 0; do
  n=heap-b-m$m
  python -B claude/v536/run/prof/census.py $n lean536a "H:/OpenMW PS3/claude/v536/run/prof/$n.heap" 40 > $L/census-$n.log 2>&1 &
  go $n --link lean536a --mask $m --limit 65 > $L/run-$n.log 2>&1; wait
  grep -v "Failed to translate" $L/census-$n.log | tail -2 | cut -c1-200
done
go board-4 --link lean536a --plan boarding --limit 600 > $L/run-board-4.log 2>&1; echo "board-4 $?"
go pack-1 --link lean536a --plan pack --limit 600 > $L/run-pack-1.log 2>&1; echo "pack-1 $?"
go pack-0 --link water536a --plan pack --limit 600 > $L/run-pack-0.log 2>&1; echo "pack-0 $?"
