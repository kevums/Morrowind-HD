#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
osg_root=/home/kevums/.cache/openmw-ps3/wp430-final/osg
source_root=/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source
host_build=/home/kevums/.cache/openmw-ps3/wp1301-host-tests
git -C "${source_root}" apply --check --recount \
    "${root}/overlays/openmw-0.51.0/wp1301-ps3-weighted-terrain-base.patch"
bash "${root}/scripts/check-terrain-global-texture-wp1300.sh"
cmake -S "${root}" -B "${host_build}" -G Ninja \
    -DOPENMW_PS3_ENABLE_OSG_BRIDGE_TESTS=ON \
    -DOPENMW_PS3_OSG_SOURCE_DIR="${osg_root}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db" \
    -DOPENMW_PS3_OSG_BUILD_DIR="${osg_root}/build-host"
cmake --build "${host_build}" --target osg_resource_lowering_test --parallel 4
ctest --test-dir "${host_build}" --output-on-failure -R '^osg_resource_lowering$'
for unit in OsgRenderLeafBridge OsgNativeResourceSink OsgNativeWorldBridge; do
    python3 "${root}/tools/check_nearby_census_ppu_wp1299.py" \
        --build /home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build --unit "${unit}"
done
python3 "${root}/tools/check_nearby_census_ppu_wp1299.py" \
    --build /home/kevums/.cache/openmw-ps3/wp932-rsx --unit RsxNativeWorldBackend
