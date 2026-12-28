# Vivec's cantons in time (scene v537-b), companion sharing and the small-map fix, on the units of the 5.36 package.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
bash claude/v536/build/load_kinds_all.sh load-kinds-large537 claude-scene-v537-b claude-scene-v537-a; tail -n 40 $L/load-kinds-large537.log | cut -c1-220
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-b renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-a"
python3 -B claude/v537/links/link537.py large537a $U > $L/link-large537a.log 2>&1; b=$?
tail -n 1 $L/link-large537a.log | cut -c1-200; echo "large537a rc=$b"; exit $b
