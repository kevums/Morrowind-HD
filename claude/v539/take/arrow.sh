# While run readpad539 holds the book open: the DualShock 3's pointer goes onto "Next" and Cross turns the page (aim.py steers it in the live picture).
cd "/h/OpenMW PS3" || exit 1
until grep -q "go.py readpad539$" claude/rpcs3.lock 2>/dev/null; do grep -q " readpad539 " claude/v536/logs/queue.log && exit 1; sleep 1; done
python -B claude/v536/run/aim.py readpad539 "open:Arrow to:716,594 shot:on-next cross wait:1.2 shot:after-next closed"
