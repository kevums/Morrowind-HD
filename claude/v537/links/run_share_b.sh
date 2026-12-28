# Companion sharing (member 56) with the small-map fix, on the units of the 5.36 package.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
bash claude/v536/build/load_kinds_all.sh load-kinds-share537 claude-windows-v537-b claude-windows-v536-a; tail -n 25 $L/load-kinds-share537.log | cut -c1-220
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-b renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-a renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-a"
python3 -B claude/v537/links/link537.py share537b $U > $L/link-share537b.log 2>&1; b=$?
tail -n 1 $L/link-share537b.log | cut -c1-200; echo "share537b rc=$b"; exit $b
