# Usage (WSL): bash test.sh      the old and the new vector types must show scripts exactly the same
set -e
cd "$(dirname "$0")"
B=/home/kevums/.cache/openmw-ps3/claude-v536/host-lua-assert; O=/home/kevums/.cache/openmw-ps3/claude-v536/host-swizzle
T=/home/kevums/.cache/openmw-ps3/claude-v536/component-utilpackage
mkdir -p $O; cp ../../../../openmw-ps3/upstream/openmw/components/misc/color.cpp $O/color.cpp; sed -i "s,\"color.hpp\",<components/misc/color.hpp>," $O/color.cpp; python3 -B build5.py --source > $O/new.cpp; tr -d '\r' < "../../../../openmw-ps3/upstream/openmw/components/lua/utilpackage.cpp" > $O/old.cpp
F="-std=gnu++20 -O2 -w -DNO_LUAJIT -DMYGUI_STATIC -I$T/components/lua -I$T -idirafter /home/kevums/.cache/openmw-ps3/claude-v514-mwrender-animation -idirafter /mnt/h/OpenMW\ PS3/openmw-ps3/upstream/openmw"
for x in old new; do (eval g++ $F -c $O/$x.cpp -o $O/$x.o) & done
(eval g++ $F -c test.cpp -o $O/test.o) & (eval g++ $F -c heap.cpp -o $O/heap.o) & (eval g++ $F -c $O/color.cpp -o $O/color.o) &
wait
for x in old new; do g++ $O/test.o $O/heap.o $O/color.o $O/$x.o $B/liblua.a -lm -ldl -Wl,--unresolved-symbols=ignore-all -o $O/test-$x; echo "== $x"; $O/test-$x > $O/$x.txt; done
wc -l $O/old.txt $O/new.txt | head -2; cmp $O/old.txt $O/new.txt && echo "PASS: identical"
