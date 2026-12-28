# berth536a plus: an item list of the game whose window a script has switched off keeps no widgets (hidden-list -a and
# windows -a, which belong together).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-h game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v536-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a"
python3 -B claude/v536/links/link536.py cabin536a $U > $L/link-cabin536a.log 2>&1; b=$?
tail -n 2 $L/link-cabin536a.log | cut -c1-600; echo "cabin536a rc=$b"; exit $b
