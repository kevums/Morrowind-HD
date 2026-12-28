# As claude/v537/links/run_full_q.sh (5.37 and 5.38) with one unit more: claude-cell-parking-v539-b. full539p is the plain twin of full539q.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-b game:claude-helm-v536-a game:claude-wand-manager-v537-e game:claude-pad-pointer-v537-c game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-c renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-c renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a device:splitscreen-device-537-map-a move:claude-wand-runtime-v537-a game:claude-cell-parking-v539-b"
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py full539p $U > $L/link-full539p.log 2>&1; a=$?
tail -n 2 $L/link-full539p.log | cut -c1-700; echo "full539p rc=$a"; [ $a = 0 ] || exit $a
touch $L/full539p.ok
python3 -B claude/v537/opd/link_opd.py full539q full539p $U > $L/link-full539q.log 2>&1; b=$?
tail -n 13 $L/link-full539q.log | cut -c1-400; echo "full539q rc=$b"; [ $b = 0 ] && touch $L/full539q.ok; exit $b
