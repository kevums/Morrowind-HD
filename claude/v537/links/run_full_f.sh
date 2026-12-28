# Everything of 5.37 in one program: companion sharing, Vivec's cantons, the small map with the second look, and the four
# memory items (file list, shared type functions, window packet queue; in the second link the compact descriptor table).
# As run_full.sh with the third small-map unit (a map with something left out shows after a second) and with shared type
# functions that do not write to the log before main (full537a to full537d stop at the start for that reason). full537e is the plain link the proof of full537f compares with.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-b game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v537-b renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-b renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v537-a renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-shader-sink-v537-a game:claude-local-map-v537-c renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a"
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py full537e $U > $L/link-full537e.log 2>&1; a=$?
tail -n 2 $L/link-full537e.log | cut -c1-700; echo "full537e rc=$a"; [ $a = 0 ] || exit $a
python3 -B claude/v537/opd/link_opd.py full537f full537e $U > $L/link-full537f.log 2>&1; b=$?
tail -n 13 $L/link-full537f.log | cut -c1-400; echo "full537f rc=$b"; [ $b = 0 ] && touch $L/full537f.ok; exit $b
