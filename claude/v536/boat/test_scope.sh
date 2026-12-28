# Host proof of HullScope.hpp (WSL): bash test_scope.sh [scope|sweep] [segments per seed] [first seed]
S=/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17/source/bullet3-3.17/src
D=/home/kevums/.cache/openmw-ps3/claude-v536/bullet-host
T=${1:-sweep}
O=/home/kevums/.cache/openmw-ps3/claude-v536/test_$T
cd "$(dirname "$0")" && bash bullet_host.sh || exit 1
rm -f $O
g++ -std=c++20 -O2 -g -Wall -Wextra -Wshadow -Wno-unused-parameter -DBT_USE_DOUBLE_PRECISION -DNDEBUG -isystem $S -I. test_$T.cpp $D/libbullet.a -o $O 2>&1 | grep -E "error|warning" | head -20
test -x $O || exit 1
first=${3:-1}
for s in $(seq $first $((first + 7))); do nice $O $s ${2:-600000} & done; wait
