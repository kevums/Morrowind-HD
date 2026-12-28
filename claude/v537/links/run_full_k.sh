# As run_full_i.sh, with the device that keeps the small map's surface. full537j is the plain twin of full537k.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-b game:claude-helm-v536-a game:claude-wand-manager-v537-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-c renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-c renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a device:splitscreen-device-537-map-a move:claude-wand-runtime-v537-a"
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py full537j $U > $L/link-full537j.log 2>&1; a=$?
tail -n 2 $L/link-full537j.log | cut -c1-700; echo "full537j rc=$a"; [ $a = 0 ] || exit $a
touch $L/full537j.ok
python3 -B claude/v537/opd/link_opd.py full537k full537j $U > $L/link-full537k.log 2>&1; b=$?
tail -n 13 $L/link-full537k.log | cut -c1-400; echo "full537k rc=$b"; [ $b = 0 ] && touch $L/full537k.ok; exit $b
