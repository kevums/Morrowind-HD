# As run_full_f.sh, with the wand's Square, Triangle and Select in the scripts' windows (claude/v537/input): the third windows
# unit, one more unit for the input manager and one for the Move sampler. full537g is the plain twin of full537h.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-b game:claude-helm-v536-a game:claude-wand-manager-v537-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-c renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-c renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a move:claude-wand-runtime-v537-a"
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py full537g $U > $L/link-full537g.log 2>&1; a=$?
tail -n 2 $L/link-full537g.log | cut -c1-700; echo "full537g rc=$a"; [ $a = 0 ] || exit $a
python3 -B claude/v537/opd/link_opd.py full537h full537g $U > $L/link-full537h.log 2>&1; b=$?
tail -n 13 $L/link-full537h.log | cut -c1-400; echo "full537h rc=$b"; [ $b = 0 ] && touch $L/full537h.ok; exit $b
