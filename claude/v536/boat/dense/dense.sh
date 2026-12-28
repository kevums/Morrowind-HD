# bash dense.sh [HEADER] [-DOLD]   (WSL): the benchmark over some pairs of boats
cd "$(dirname "$0")"
S=/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17/source/bullet3-3.17/src
D=/home/kevums/.cache/openmw-ps3/claude-v536/bullet-host
O=/home/kevums/.cache/openmw-ps3/claude-v536/dense
g++ -std=c++20 -O2 -g -DBT_USE_DOUBLE_PRECISION -DNDEBUG -DHEADER="\"${1:-../HullScope.hpp}\"" $2 -isystem $S dense.cpp $D/libbullet.a -o $O 2>&1 | grep -E "error" | head -20
for hull in dunmer_gondola canoe; do for mesh in canoe gondola; do for gap in -6 1 8 30; do
  echo -n "$hull gap $gap: "; $O hulls/$hull.txt meshes/$mesh.txt $gap 0.6 10 | sed "s/ *step:/ /"; done; done; done
