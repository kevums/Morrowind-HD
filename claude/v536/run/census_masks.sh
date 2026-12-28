# Script heap with no mods, the inventory mod, the boat mod and both: bash census_masks.sh TAG LINK MODS [switch...]
cd "/h/OpenMW PS3" || exit 1
TAG=$1; LINK=$2; MODS=$3; shift 3; SW=""; for s in "$@"; do SW="$SW --switch $s"; done
for m in 0 1 2 7; do
  n=heap-$TAG-m$m
  python -B claude/v536/run/prof/census.py $n $LINK "H:/OpenMW PS3/claude/v536/run/prof/$n.heap" 40 > claude/v536/logs/census-$n.log 2>&1 &
  python -B claude/v536/run/go.py $n --link $LINK --mask $m --mods $MODS --limit 65 $SW > claude/v536/logs/run-$n.log 2>&1
  wait; grep -v "Failed to translate" claude/v536/logs/census-$n.log | tail -2 | cut -c1-250
done
