# Profile runs (sampler beside the game; its frame times do not count).   bash batch_prof.sh "NAME LINK MODS PLAN [MASK]" ...
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs
for item in "$@"; do
  set -- $item
  python -B claude/v536/run/prof/record.py $2 "H:/OpenMW PS3/claude/v536/run/prof/$1.samples" 900 $1 > $L/sampler-$1.log 2>&1 &
  python -B claude/v536/run/go.py $1 --link $2 --mods $3 --plan $4 --mask ${5:-7} --limit 700 > $L/run-$1.log 2>&1; echo "$1 $?"
  wait
done
