# As run_full_k.sh, with the left stick's pointer in every window (claude/v537/pointer). full537l is the plain twin of full537m.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-b game:claude-helm-v536-a game:claude-wand-manager-v537-c game:claude-pad-pointer-v537-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-c renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-c renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a device:splitscreen-device-537-map-a move:claude-wand-runtime-v537-a"
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py full537l $U > $L/link-full537l.log 2>&1; a=$?
tail -n 2 $L/link-full537l.log | cut -c1-700; echo "full537l rc=$a"; [ $a = 0 ] || exit $a
touch $L/full537l.ok
python3 -B claude/v537/opd/link_opd.py full537m full537l $U > $L/link-full537m.log 2>&1; b=$?
tail -n 13 $L/link-full537m.log | cut -c1-400; echo "full537m rc=$b"; [ $b = 0 ] && touch $L/full537m.ok; exit $b
