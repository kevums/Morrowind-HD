# Function runs with a virtual gamepad and pictures (not for frame times).   bash batch_pad.sh "NAME LINK MODS PLAN [MASK]" ...
cd "/h/OpenMW PS3" || exit 1
L=claude/v536/logs; O=claude/v536/run/out
run() {   # name link mods plan mask
  python -B claude/v536/run/shots.py $O/$1/shots 900 > $L/shots-$1.log 2>&1 &
  python -B claude/v536/run/go.py $1 --link $2 --mods $3 --plan $4 --mask ${5:-7} --pad --limit 700 > $L/run-$1.log 2>&1; echo "$1 $?"
  wait
}
for item in "$@"; do run $item; done
