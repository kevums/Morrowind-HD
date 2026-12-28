#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source=/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
scratch="$(mktemp -d /tmp/openmw-wp1315-contract.XXXXXX)"
trap 'rm -rf -- "${scratch}"' EXIT
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror
    -I"${root}" -I"${root}/platform/ps3/osg"
    -isystem "${osg}/build-host/include"
    -isystem "${osg}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
bash "${root}/scripts/check-terrain-global-texture-wp1300.sh"
git -C "${root}" show 13daa153:platform/ps3/osg/OsgRenderLeafBridge.cpp > "${scratch}/control.cpp"
g++ "${flags[@]}" "${root}/tests/renderer/test_osg_render_leaf_bridge.cpp" "${scratch}/control.cpp" \
    "${osg}/build-host/lib/libosgUtil.a" "${osg}/build-host/lib/libosg.a" \
    "${osg}/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "${scratch}/control"
if "${scratch}/control" > "${scratch}/control.log" 2>&1; then
    printf 'WP1315 original bridge unexpectedly passed the new contract\n' >&2
    exit 1
fi
grep -F 'FAIL: nested single-traversal bins must count each leaf once' "${scratch}/control.log"
printf 'WP1315_ORIGINAL_BRIDGE_NEGATIVE_CONTROL_PASS\n'
mkdir -p "${scratch}/apps/openmw/mwrender"
cp "${source}/apps/openmw/mwrender/transparentpass."{hpp,cpp} "${scratch}/apps/openmw/mwrender/"
git -C "${scratch}" apply --check --recount "${root}/overlays/openmw-0.51.0/wp1315-ps3-transparent-single-traversal.patch"
git -C "${scratch}" apply --recount "${root}/overlays/openmw-0.51.0/wp1315-ps3-transparent-single-traversal.patch"
cat > "${scratch}/engine-contract.cpp" <<'CPP'
#include "apps/openmw/mwrender/transparentpass.hpp"
#include <type_traits>
#include <platform/ps3/osg/OsgSingleTraversalCallback.hpp>
#if defined(__PSL1GHT__)
static_assert(std::is_base_of_v<OpenMWPS3::OSG::SingleTraversalCallback, MWRender::TransparentDepthBinCallback>);
#else
static_assert(!std::is_base_of_v<OpenMWPS3::OSG::SingleTraversalCallback, MWRender::TransparentDepthBinCallback>);
#endif
static_assert(!std::is_abstract_v<MWRender::TransparentDepthBinCallback>);
CPP
g++ "${flags[@]}" -D__PSL1GHT__ -c "${scratch}/engine-contract.cpp" -o "${scratch}/ps3-contract.o"
g++ "${flags[@]}" -c "${scratch}/engine-contract.cpp" -o "${scratch}/desktop-contract.o"
printf 'WP1315_ENGINE_CALLBACK_CONTRACT_PASS ps3=1 desktop_unchanged=1\n'
bash -n "${root}/scripts/build-openmw-transparent-traversal-wp1315.sh"
bash -n "${root}/scripts/finalize-transparent-traversal-wp1315.sh"
