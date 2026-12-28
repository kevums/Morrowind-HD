# davit536a with hull -i: the box of the hull check is turned with the boat, triangles in groups of sixteen, and the
# allowance for a step follows its direction. For a boat beside another one (the canoe has 3150 triangles).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v536-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a"
python3 -B claude/v536/links/link536.py davit536a $U > $L/link-davit536a.log 2>&1; b=$?
tail -n 2 $L/link-davit536a.log | cut -c1-600; echo "davit536a rc=$b"; exit $b
