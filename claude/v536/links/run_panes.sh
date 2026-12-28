# sail536a with the cheaper script windows (lua-ui -a: layout, properties, events). 5.35's allocator, for timing.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-f game:claude-npcanim-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a"
python3 -B claude/v536/links/link536.py panes536a $U > $L/link-panes536a.log 2>&1; b=$?
tail -n 2 $L/link-panes536a.log | cut -c1-600; echo "panes536a rc=$b"; exit $b
