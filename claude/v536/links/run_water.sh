# The boat build for timing: hull scope and oar rig, and the bones of replaced skeletons let go. 5.35's allocator.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
python3 -B claude/v536/links/link536.py water536a animation:claude-anim-v536-a game:claude-hull-v536-d > $L/link-water536a.log 2>&1; b=$?
tail -n 2 $L/link-water536a.log | cut -c1-600; echo "water536a rc=$b"; exit $b
