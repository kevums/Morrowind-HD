# count536a with the measuring allocator (claude/v536/alloc/prof-a): who holds every buffer. Never for a package.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-a renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v536-b renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a"
python3 -B claude/v536/links/link536.py count536p $U --allocator claude/v536/alloc/prof-a > $L/link-count536p.log 2>&1; b=$?
tail -n 2 $L/link-count536p.log | cut -c1-600; echo "count536p rc=$b"; exit $b
