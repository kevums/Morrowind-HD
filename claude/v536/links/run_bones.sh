# The boarding census build with the bones of replaced skeletons let go. Never for a package (allocator prof-a).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
python3 -B claude/v536/links/link536.py bones536p animation:claude-anim-v536-a game:claude-hull-v536-c --allocator claude/v536/alloc/prof-a > $L/link-bones536p.log 2>&1; b=$?
tail -n 2 $L/link-bones536p.log | cut -c1-600; echo "bones536p rc=$b"; exit $b
