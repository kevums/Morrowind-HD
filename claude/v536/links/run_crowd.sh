# davit536a with the people units: reasons why nearby people are not refreshed, and room for 256 meshes a frame. A test build.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v536-why-b renderer:claude-pose-skin-v536-a renderer:claude-pose-sink-v536-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a"
python3 -B claude/v536/links/link536.py crowd536a $U > $L/link-crowd536a.log 2>&1; b=$?
tail -n 2 $L/link-crowd536a.log | cut -c1-600; echo "crowd536a rc=$b"; exit $b
