#!/bin/bash
# Host tests of SharedFunctions.hpp (WSL): bash claude/v537/lua/test.sh
set -e
cd "/mnt/h/OpenMW PS3/claude/v537/lua"
C=/home/kevums/.cache/openmw-ps3; B=$C/claude-v536/host-lua-assert; S=$C/claude-v536/host-swizzle; O=$C/claude-v537/host-functions
L=$C/wp485-lua-minimal-toc/source-ppu/lua-5.4.8/src
mkdir -p $O
W="-Wl,--wrap=lua_pushcclosure"
g++ -std=c++20 -O1 -g -Wall -I$B/src -I$L -c wrap.cpp -o $O/wrap.o
g++ -std=c++20 -O1 -g -Wall -I$L direct_test.cpp $O/wrap.o $B/liblua.a $W -lm -ldl -o $O/direct
(ulimit -v 3000000; ORIGINAL=1 $O/direct 6; $O/direct 30)
# The engine's own vector bindings (sol, as in the game): scripts must see exactly the same.
g++ $S/test.o $S/heap.o $S/color.o $S/new.o $O/wrap.o $B/liblua.a $W -lm -ldl -Wl,--unresolved-symbols=ignore-all -o $O/bindings
(ulimit -v 3000000; ORIGINAL=1 $O/bindings > $O/old.txt; $O/bindings > $O/new.txt)
wc -l $O/old.txt; cmp <(grep -v "heap\|bytes\|blocks" $O/old.txt) <(grep -v "heap\|bytes\|blocks" $O/new.txt) && echo "bindings: identical"
tail -n 1 $O/old.txt | cut -c1-200; tail -n 1 $O/new.txt | cut -c1-200
