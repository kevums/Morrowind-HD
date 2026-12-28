# While run edges539 holds its windows open: the DualShock 3's pointer goes onto Close of the scroll, Close of the book, and the scroll bar of a long scroll,
# each time with Cross; in the end onto the page beside the bar (aim.py steers it in the live picture).
cd "/h/OpenMW PS3" || exit 1
until grep -q "go.py edges539$" claude/rpcs3.lock 2>/dev/null; do grep -q " edges539 " claude/v536/logs/queue.log && exit 1; sleep 2; done
until python -B -c "import sys; sys.path.insert(0, 'claude/v536/run'); import mine; sys.exit(0 if any(p and p.is_relative_to(mine.WORK) for p in mine.emulators().values()) else 1)"; do grep -q " edges539 " claude/v536/logs/queue.log && exit 1; sleep 3; done
python -B claude/v536/run/aim.py edges539 "open:CloseScroll to:895,144 shot:on-close cross closed open:CloseBook to:940,593 shot:on-close-book cross closed open:Bar shot:bar to:925,470 shot:on-bar cross wait:1.2 shot:after-bar to:600,360 shot:on-page cross closed"
