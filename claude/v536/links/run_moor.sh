# stow536a plus: off switch for the boat's motion look (helm -a, hull -h with the same header), whole-file reads for
# scripts in one block (vfs-read -b), WAV files with a text tag read without FFmpeg (openal -a).
cd "/mnt/h/OpenMW PS3" && L=claude/v536/logs
U="animation:claude-anim-v536-b game:claude-hull-v536-h game:claude-helm-v536-a game:claude-npcanim-v536-a game:claude-registry-v536-a game:claude-vfs-read-v536-b game:claude-openal-v536-a renderer:claude-vector-fields-v536-a renderer:claude-lua-ui-v536-a renderer:claude-ui-buffers-v536-a renderer:claude-ui-bridge-v536-a"
python3 -B claude/v536/links/link536.py moor536a $U > $L/link-moor536a.log 2>&1; b=$?
tail -n 2 $L/link-moor536a.log | cut -c1-600; echo "moor536a rc=$b"; exit $b
