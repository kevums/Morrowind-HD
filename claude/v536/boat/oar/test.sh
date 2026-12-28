# Host test of the native oar rig (WSL): test.sh [frames per rower] [seeds]; builds a host Lua 5.4.8 once.
cd "/mnt/h/OpenMW PS3/claude/v536/boat/oar" || exit 1
C=/home/kevums/.cache/openmw-ps3; LUA=$C/claude-v536/host-lua; SRC=$C/wp485-lua-minimal-toc/source-ppu/lua-5.4.8/src
if [ ! -f $LUA/liblua.a ]; then
  mkdir -p $LUA && cp $SRC/*.[ch] $LUA/ && (cd $LUA && rm -f lua.c luac.c && gcc -O2 -DLUA_USE_LINUX -c *.c && ar rcs liblua.a *.o) || exit 2
fi
T=$(mktemp -d) && trap 'rm -rf "$T"' EXIT
g++ -std=c++20 -Wall -Wextra -Werror -ffp-contract=off -O2 -I $LUA -isystem $C/claude-v514-mwrender-animation host.cpp $LUA/liblua.a -ldl -lm -o $T/oars || exit 3
W="/mnt/h/OpenMW PS3/claude/v536"; S=USRDIR/userdata/openmw/watercraft/content
n=${1:-3000}; seeds=${2:-6}; pids=()
for s in $(seq 1 $seeds); do $T/oars test.lua "$W/work/stage535/$S/scripts/Watercraft" "$W/mods/files/$S/scripts/Watercraft" "$W/work/stage535/$S" $s $n & pids+=($!); done
bad=0; for p in "${pids[@]}"; do wait $p || bad=1; done
[ $bad = 0 ] && echo "PASS" || { echo FAIL; exit 4; }
