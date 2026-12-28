#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
bullet=/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror \
    -DBT_THREADSAFE=1 -DBT_USE_DOUBLE_PRECISION -DNO_OPENGL3 \
    -I"$root" -isystem "$bullet/source/bullet3-3.17/src" \
    -MD -MF "$output/collision-pools.o.d" \
    -c "$root/tests/physics/test_collision_pools_wp1346.cpp" -o "$output/collision-pools.o"
g++ "$output/collision-pools.o" \
    "$bullet/build-host/src/BulletCollision/libBulletCollision.a" \
    "$bullet/build-host/src/LinearMath/libLinearMath.a" -pthread -o "$output/collision-pools"
"$output/collision-pools" > "$output/collision-pools.log"
grep -F 'WP1346_' "$output/collision-pools.log"
