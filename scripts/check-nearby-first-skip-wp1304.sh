#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -I"${root}" \
    "${root}/tests/renderer/test_nearby_render_diagnostic.cpp" -o /tmp/openmw-wp1304-capture-policy
/tmp/openmw-wp1304-capture-policy
for unit in OsgNativeResourceSink OsgNativeWorldBridge; do
    python3 "${root}/tools/check_nearby_census_ppu_wp1299.py" \
        --build /home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build --unit "${unit}"
done
python3 "${root}/tools/check_nearby_census_ppu_wp1299.py" \
    --build /home/kevums/.cache/openmw-ps3/wp932-rsx --unit RsxNativeWorldBackend
host_build=/home/kevums/.cache/openmw-ps3/wp1301-host-tests
cmake --build "${host_build}" --target osg_resource_lowering_test --parallel 4
ctest --test-dir "${host_build}" --output-on-failure -R '^osg_resource_lowering$'
