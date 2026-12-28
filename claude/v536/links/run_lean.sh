# Boat build plus kept view files, shared script code and on-demand vector fields. 5.35's allocator.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
python3 -B claude/v536/links/link536.py lean536a animation:claude-anim-v536-b game:claude-hull-v536-e renderer:claude-vector-fields-v536-a > $L/link-lean536a.log 2>&1; b=$?
tail -n 2 $L/link-lean536a.log | cut -c1-600; echo "lean536a rc=$b"; exit $b
