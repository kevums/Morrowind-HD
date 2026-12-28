# Bullet 3.17 for the host tests, double precision, from the port's own source (WSL). Usage: bash bullet_host.sh
set -e
S=/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17/source/bullet3-3.17/src
D=/home/kevums/.cache/openmw-ps3/claude-v536/bullet-host
test -f $D/libbullet.a && exit 0
rm -rf $D && mkdir -p $D && cd $D
find $S/LinearMath $S/BulletCollision -name '*.cpp' | nice xargs -P 8 -I{} sh -c 'o=$(echo {} | md5sum | cut -c1-12).o; g++ -O2 -w -DBT_USE_DOUBLE_PRECISION -DNDEBUG -I'$S' -c {} -o $o'
ar rcs libbullet.a *.o && rm -f *.o && ls -la libbullet.a
