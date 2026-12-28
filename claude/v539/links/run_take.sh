# 5.39 with Cross in scrolls and books: the units of run_full_539.sh, the two input units of claude/v539/take in the place of 5.38's.
# take539p is the plain twin of take539q. Waits for the emulator run that is still going (WAIT = its name in queue.log).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-b game:claude-helm-v536-a game:claude-wand-manager-v539-a game:claude-pad-pointer-v539-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-c renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-c renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a device:splitscreen-device-537-map-a move:claude-wand-runtime-v537-a game:claude-cell-parking-v539-b"
[ -z "$WAIT" ] || until grep -q " $WAIT " $L/queue.log; do sleep 2; done
date +%T
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py take539p $U > $L/link-take539p.log 2>&1; a=$?
tail -n 2 $L/link-take539p.log | cut -c1-300; echo "take539p rc=$a"; date +%T; [ $a = 0 ] || exit $a
python3 -B claude/v539/opd/link_opd.py take539q take539p $U > $L/link-take539q.log 2>&1; b=$?
tail -n 13 $L/link-take539q.log | cut -c1-300; echo "take539q rc=$b"; date +%T; [ $b = 0 ] || exit $b
touch $L/take539q.ok
