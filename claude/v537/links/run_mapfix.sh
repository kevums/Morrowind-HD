# The small-map fix on the units of the 5.36 package (count536a): sinks 438 and 436 and the map code 18 (claude/v537/map/edits.py).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
bash claude/v536/build/load_kinds_all.sh load-kinds-map537 claude-pose-sink-v537-a claude-shader-sink-v537-a claude-local-map-v537-a; tail -n 25 $L/load-kinds-map537.log | cut -c1-220
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-a renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-a"
python3 -B claude/v537/links/link537.py mapfix537a $U > $L/link-mapfix537a.log 2>&1; b=$?
tail -n 1 $L/link-mapfix537a.log | cut -c1-200; echo "mapfix537a rc=$b"; exit $b
