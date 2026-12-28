# Longer host proof (WSL): fresh seeds, the crowded path (48-triangle cap), sets without any room for the next steps,
# and broken versions that must fail.   bash test_more.sh [SEGMENTS] [mutants|proof]
S=/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17/source/bullet3-3.17/src
D=/home/kevums/.cache/openmw-ps3/claude-v536/bullet-host
M=/home/kevums/.cache/openmw-ps3/claude-v536/mutants
cd "$(dirname "$0")" && bash bullet_host.sh || exit 1
rm -rf $M; mkdir -p $M
G="g++ -std=c++20 -O2 -w -DBT_USE_DOUBLE_PRECISION -DNDEBUG -isystem $S -I."
$G test_sweep.cpp $D/libbullet.a -o $M/sweep & $G test_scope.cpp $D/libbullet.a -o $M/scope &
$G -DCLAUDE_HULL_TRIANGLES=48 test_sweep.cpp $D/libbullet.a -o $M/crowded & $G -DCLAUDE_HULL_ROOM=0 test_sweep.cpp $D/libbullet.a -o $M/close & wait
mutant() {
  [ -z "$ONLY" ] || case " $ONLY " in *" $1 "*) ;; *) return;; esac
  mkdir -p $M/$1; cp HullScope.hpp scene.hpp test_sweep.cpp $M/$1/
  sed -i "$2" $M/$1/HullScope.hpp
  cmp -s HullScope.hpp $M/$1/HullScope.hpp && { echo "mutant $1 did not change anything"; return; }
  (cd $M/$1 && $G $3 test_sweep.cpp $D/libbullet.a -o t && echo "mutant $1: $(nice ./t 1 ${4:-400000} | tail -1)")
}
if [ "$2" != proof ]; then
mutant side 's/most(0.0, back\[i\]) + turn\[i\]/turn[i]/' &
mutant start 's/most(0.0, -back\[i\]) + turn\[i\]/turn[i]/' &
mutant bend 's/{ lose \* farX + bend \* farY, bend/{ lose * farX, bend/' "" 1200000 &
mutant tail 's/for (unsigned lane = 0; lane < 4; ++lane)$/for (unsigned lane = 0; lane < 3; ++lane)/' &
mutant group 's/ last = first + 4 < mBlockCount ? first + 4 : mBlockCount;/ last = first + 3 < mBlockCount ? first + 3 : mBlockCount;/' &
mutant box 's/lo\[i\] = items\[n\].lo\[i\] < lo\[i\] ? items\[n\].lo\[i\] : lo\[i\];/lo[i] = items[at].lo[i];/' &
mutant turn 's/s \* x + c \* y + ahead/c * y - s * x + ahead/' &
mutant shrunk 's/lo\[i\] = lo\[i\] - slack;/lo[i] = lo[i] + splat(4.f);/' &
mutant near 's/any |= mFixed.mark(/mFixed.mark(/' &
mutant part 's/                first = begin;/                first = 0;/' &
mutant stale 's/if (mSerial == set.serial() \&\& mTo == b/if (mSerial == set.serial()/' &
mutant ahead 's/if (area.box.holds(needed))/if (true)/' -DCLAUDE_HULL_ROOM=0 &
wait
mutant grouped 's/up = hi\[i\] > up ? hi\[i\] : up;/up = up + 0;/' &
mutant groupturn 's/atY = s \* x + c \* y + ahead/atY = c * y - s * x + ahead/' &
mutant groupside 's/sideX = across \* wide + along \* tall/sideX = across * wide/' &
mutant bands 's/bands = (set.count() + 63) \/ 64;/bands = (set.count() + 48) \/ 64;/' &
mutant singles 's/bands = (mCount + 63) \/ 64;/bands = mCount \/ 64;/' &
mutant areaaxes 's/{ mArea.c \* x - mArea.s \* y, /{ mArea.c * x + mArea.s * y, /' &
mutant arealess 's/high\[i\] + slack \* 1.5 < mArea/high[i] - 12 < mArea/' -DCLAUDE_HULL_ROOM=0 1200000 &
mutant localbox 's/ahead \* half.y() + top/ahead * half.x() + top/' &
mutant objects 's/side = ac \* dx + as \* dy, length/side = ac * dx, length/' &
mutant inside 's/own\[i\] >= area.box.lo\[i\] + Margin/own[i] >= area.box.lo[i] - 60/' -DCLAUDE_HULL_ROOM=0 1200000 &
mutant count 's/if (moved - turned > 0.002)/if (moved > 0.0001)/' &
wait
fi
[ "$2" = mutants ] && exit 0
for s in 201 202 203 204 205 206; do nice $M/sweep $s ${1:-6000000} & done
nice $M/crowded 301 ${1:-6000000} & nice $M/crowded 302 ${1:-6000000} & wait
for s in 501 502 503 504; do nice $M/close $s ${1:-6000000} & done; wait
for s in 401 402 403 404 405 406 407 408; do nice $M/scope $s ${1:-6000000} & done; wait
