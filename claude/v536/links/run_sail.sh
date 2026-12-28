# lean536a with the cheaper boat contacts (hull -f) and the view change that keeps resources (npcanim -a).
# sail536a: 5.35's allocator, for timing. sail536p: the profiling allocator with memory marks, never for a package.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-f game:claude-npcanim-v536-a renderer:claude-vector-fields-v536-a"
python3 -B claude/v536/links/link536.py sail536a $U > $L/link-sail536a.log 2>&1; b=$?
tail -n 2 $L/link-sail536a.log | cut -c1-600; echo "sail536a rc=$b"; exit $b
