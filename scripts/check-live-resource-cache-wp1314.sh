#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source=/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
expected=19d06ae59a0ffc4d24181820c22cae61ff734abb707b57f4321cc4ff6d1fdfbf
[[ "$(sha256sum "${source}/components/resource/objectcache.hpp" | cut -d' ' -f1)" == "${expected}" ]]
work="$(mktemp -d /tmp/openmw-wp1314-cache-test.XXXXXX)"
trap 'rm -rf -- "${work}"' EXIT
mkdir -p "${work}/components/resource"
cp "${source}/components/resource/objectcache.hpp" "${source}/components/resource/cachestats.hpp" "${work}/components/resource/"
git -C "${work}" apply --check --recount "${root}/overlays/openmw-0.51.0/wp1314-retain-live-cache-entries-at-zero-expiry.patch"
git -C "${work}" apply --recount "${root}/overlays/openmw-0.51.0/wp1314-retain-live-cache-entries-at-zero-expiry.patch"
flags=(-std=c++20 -O2 -Wall -Wextra -Werror
    -isystem "${osg}/build-host/include"
    -isystem "${osg}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
libs=("${osg}/build-host/lib/libosg.a" "${osg}/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl)
g++ "${flags[@]}" -I"${source}/components/resource" "${root}/tests/content/test_live_resource_cache_wp1314.cpp" "${libs[@]}" -o "${work}/original"
set +e
"${work}/original" > "${work}/original.log"
original_status=$?
set -e
cat "${work}/original.log"
[[ "${original_status}" == 1 ]]
grep -Fxq 'WP1314_CACHE_RESULT checks=15 failures=3' "${work}/original.log"
g++ "${flags[@]}" -I"${work}/components/resource" "${root}/tests/content/test_live_resource_cache_wp1314.cpp" "${libs[@]}" -o "${work}/candidate"
"${work}/candidate" > "${work}/candidate.log"
cat "${work}/candidate.log"
grep -Fxq 'WP1314_CACHE_RESULT checks=15 failures=0' "${work}/candidate.log"
[[ "$(sha256sum "${source}/components/resource/objectcache.hpp" | cut -d' ' -f1)" == "${expected}" ]]
printf 'WP1314_LIVE_CACHE_CONTRACT_PASS original_failures=3 candidate_checks=15 source_unchanged=1\n'
