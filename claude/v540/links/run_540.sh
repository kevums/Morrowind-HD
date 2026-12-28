# 5.40: the units of 5.39 (claude/v539/links/run_take.sh) with claude-cell-parking-v540-a in the place of -v539-b, nothing else.
# script540p is the plain twin of script540q.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-b game:claude-helm-v536-a game:claude-wand-manager-v539-a game:claude-pad-pointer-v539-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-c renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-c renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a device:splitscreen-device-537-map-a move:claude-wand-runtime-v537-a game:claude-cell-parking-v540-a"
date +%T
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py script540p $U > $L/link-script540p.log 2>&1; a=$?
tail -n 2 $L/link-script540p.log | cut -c1-300; echo "script540p rc=$a"; date +%T; [ $a = 0 ] || exit $a
python3 -B claude/v539/opd/link_opd.py script540q script540p $U > $L/link-script540q.log 2>&1; b=$?
tail -n 13 $L/link-script540q.log | cut -c1-300; echo "script540q rc=$b"; date +%T; [ $b = 0 ] || exit $b
touch $L/script540q.ok
