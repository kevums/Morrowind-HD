# DIAGNOSTIC, never for a package: count536a with the draw list of every small-map picture and eight raw pictures in a row.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-a renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v536-b renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a game:claude-local-map-v537-shots-a backend:splitscreen-backend-537-mapdiag-a"
python3 -B claude/v537/links/link537.py mapboth537a $U > $L/link-mapboth537a.log 2>&1; b=$?
tail -n 1 $L/link-mapboth537a.log | cut -c1-200; echo "mapboth537a rc=$b"; exit $b
