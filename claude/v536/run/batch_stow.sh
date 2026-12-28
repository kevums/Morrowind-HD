# The build with all UI changes: normal use of the inventory timed and profiled, then everything done both ways.
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; P="H:/OpenMW PS3/claude/v536/run/prof"
python -B claude/v536/run/prof/record.py stow536a "$P/browse-1.samples" 900 browse-1 > $L/sampler-browse-1.log 2>&1 &
python -B claude/v536/run/go.py browse-1 --link stow536a --plan browse --limit 700 > $L/run-browse-1.log 2>&1; echo "browse-1 $?"
wait
python -B claude/v536/run/go.py browse-v2 --link stow536a --plan browse --switch lua-ui-verify --limit 700 > $L/run-browse-v2.log 2>&1; echo "browse-v2 $?"
