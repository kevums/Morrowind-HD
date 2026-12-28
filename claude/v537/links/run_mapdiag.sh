# DIAGNOSTIC, never for a package: count536a whose renderer lists every draw of each small-map picture (claude/v537/map/diag.py).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
N=splitscreen-backend-537-mapdiag-a
[ -d openmw-ps3/artifacts/diagnostics/$N ] || python3 -B claude/v537/map/build_diag.py $N > $L/build-$N.log 2>&1 || { tail -n 20 $L/build-$N.log; exit 1; }
tail -n 1 $L/build-$N.log
U="animation:claude-anim-v536-b game:claude-hull-v536-i game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-a renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v536-b renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a backend:$N"
python3 -B claude/v537/links/link537.py mapdiag537a $U > $L/link-mapdiag537a.log 2>&1; b=$?
tail -n 2 $L/link-mapdiag537a.log | cut -c1-600; echo "mapdiag537a rc=$b"; exit $b
