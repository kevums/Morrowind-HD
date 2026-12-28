# Both boat test links; stops the second when the first fails.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
[ -d openmw-ps3/artifacts/diagnostics/claude-hull-v536-c ] || python3 -B claude/v536/boat/build183.py claude-hull-v536-c || exit 9
python3 -B claude/v536/links/link536.py hull536a game:claude-hull-v536-c > $L/link-hull536a.log 2>&1; a=$?
tail -n 1 $L/link-hull536a.log | cut -c1-500; echo "hull536a rc=$a"
[ $a = 0 ] || exit $a
python3 -B claude/v536/links/link536.py hull536p game:claude-hull-v536-c --allocator claude/v536/alloc/prof-a > $L/link-hull536p.log 2>&1; b=$?
tail -n 1 $L/link-hull536p.log | cut -c1-500; echo "hull536p rc=$b"; exit $b
