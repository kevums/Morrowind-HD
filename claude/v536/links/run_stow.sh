# panes536a plus: the boat's own chest and lantern left out of the hull checks (hull -g), item numbers survive cell
# parking (registry -a), UI vertices only as many as are drawn (ui-buffers -a), quick UI batch lookup (ui-bridge -a).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-g game:claude-npcanim-v536-a game:claude-registry-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a"
python3 -B claude/v536/links/link536.py stow536a $U > $L/link-stow536a.log 2>&1; b=$?
tail -n 2 $L/link-stow536a.log | cut -c1-600; echo "stow536a rc=$b"; exit $b
