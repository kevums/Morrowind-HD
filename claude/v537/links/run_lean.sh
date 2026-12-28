# 5.36 (count536a) plus the four memory items of 5.37: the file list, shared type functions, the window packet queue
# and, in the second link, the compact function descriptor table. lean537a is the plain link the proof compares with.
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-functions-v537-a game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a game:claude-hidden-list-v536-a game:claude-windows-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a scene:claude-scene-v537-a renderer:claude-pose-skin-v536-b renderer:claude-pose-sink-v536-b renderer:claude-nif-keys-v536-a renderer:claude-nif-reader-v536-a renderer:claude-file-index-v537-a backend:splitscreen-backend-537-queue-a"
OPENMW_PS3_KEEP_RAW=1 python3 -B claude/v537/links/link537.py lean537a $U > $L/link-lean537a.log 2>&1; a=$?
tail -n 2 $L/link-lean537a.log | cut -c1-700; echo "lean537a rc=$a"; [ $a = 0 ] || exit $a
python3 -B claude/v537/opd/link_opd.py lean537b lean537a $U > $L/link-lean537b.log 2>&1; b=$?
tail -n 13 $L/link-lean537b.log | cut -c1-400; echo "lean537b rc=$b"; exit $b
