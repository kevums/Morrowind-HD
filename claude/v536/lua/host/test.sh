# Usage (WSL): bash test.sh [first seed] [seeds]     host test of the shared script code
set -e
cd "$(dirname "$0")"
S=/home/kevums/.cache/openmw-ps3/wp485-lua-minimal-toc/source-ppu/lua-5.4.8/src
B=/home/kevums/.cache/openmw-ps3/claude-v536/host-lua-assert
if [ ! -f $B/liblua.a ]; then
  rm -rf $B; mkdir -p $B/src; cp $S/*.c $S/*.h $S/*.hpp $B/src/ 2>/dev/null || cp $S/*.c $S/*.h $B/src/
  cd $B/src; rm -f lua.c luac.c
  for f in *.c; do gcc -std=gnu99 -O1 -g -DLUA_COMPAT_5_3 -DLUAI_ASSERT -DLUA_USE_APICHECK '-Dluai_makeseed(L)=(42u)' -c $f & done; wait
  ar rcs $B/liblua.a *.o; cd - > /dev/null
fi
g++ -std=gnu++20 -O1 -g -Wall -DLUAI_ASSERT -DLUA_USE_APICHECK -I$B/src share_test.cpp $B/liblua.a -lm -ldl -Wl,--wrap=luaL_loadbufferx,--wrap=lua_dump -o $B/share_test
M="/mnt/h/OpenMW PS3/claude/v536/work/stage535/USRDIR/userdata/openmw"
$B/share_test ${1:-1} ${2:-3} "$M/watercraft/content" "$M/inventory-redone/content" "/mnt/h/OpenMW PS3/openmw-ps3/upstream/openmw/files/data"
