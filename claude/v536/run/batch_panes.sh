# The build with the new script-window code: inventory timed and profiled, then everything done both ways.
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; P="H:/OpenMW PS3/claude/v536/run/prof"
python -B claude/v536/run/prof/record.py panes536a "$P/pack-3.samples" 900 pack-3 > $L/sampler-pack-3.log 2>&1 &
python -B claude/v536/run/go.py pack-3 --link panes536a --plan pack --limit 700 > $L/run-pack-3.log 2>&1; echo "pack-3 $?"
wait
python -B claude/v536/run/go.py pack-4 --link panes536a --plan pack --switch lua-ui-verify --limit 890 > $L/run-pack-4.log 2>&1; echo "pack-4 $?"
