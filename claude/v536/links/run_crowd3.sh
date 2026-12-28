# davit536a with the crowd fix: room for 256 refreshed meshes a frame, 512 second buffers, groups that are refused for a passing
# reason are not given up, and creatures of up to 48 skinned pieces (16) are redrawn from storage. Switch config/pose-queue-64 = the old rules.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v536-c renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v536-b renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a"
python3 -B claude/v536/links/link536.py crowd536c $U > $L/link-crowd536c.log 2>&1; b=$?
tail -n 2 $L/link-crowd536c.log | cut -c1-600; echo "crowd536c rc=$b"; exit $b
