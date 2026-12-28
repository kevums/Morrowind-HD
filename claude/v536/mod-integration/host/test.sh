# Usage (WSL): bash test.sh [seeds]     the inventory's script edits against 5.35 on the host
cd "$(dirname "$0")"
S=/home/kevums/.cache/openmw-ps3/wp485-lua-minimal-toc/source-ppu/lua-5.4.8/src
B=/home/kevums/.cache/openmw-ps3/claude-v536/host-lua-plain
if [ ! -x $B/lua ]; then rm -rf $B; mkdir -p $B; (cd $S && gcc -std=gnu99 -O2 -DLUA_COMPAT_5_3 -DLUA_USE_POSIX -o $B/lua $(ls *.c | grep -v luac.c) -lm) || exit 1; fi
M="/mnt/h/OpenMW PS3/claude/v536"; P=USRDIR/userdata/openmw/inventory-redone/content/scripts
T=$(mktemp -d); cp -r "$M/work/stage535/$P" $T/old; cp -r $T/old $T/new; chmod -R u+w $T; cp -r "${FILES:-$M/mods/files}/$P/." $T/new/
for s in $(seq 1 ${1:-12}); do $B/lua ${TEST:-inventory_test.lua} $T/old $T/new $s || { echo "seed $s failed"; rm -rf $T; exit 1; }; done; rm -rf $T
