#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source=/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
scratch="$(mktemp -d /tmp/openmw-wp1316-particles.XXXXXX)"
trap 'rm -rf -- "${scratch}"' EXIT
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror
    -I"${root}" -I"${root}/platform/ps3/osg"
    -isystem "${osg}/build-host/include"
    -isystem "${osg}/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
g++ "${flags[@]}" "${root}/tests/renderer/test_osg_native_particle_system.cpp" \
    "${osg}/build-host/lib/libosgParticle.a" "${osg}/build-host/lib/libosgDB.a" \
    "${osg}/build-host/lib/libosgUtil.a" "${osg}/build-host/lib/libosg.a" \
    "${osg}/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "${scratch}/particles"
"${scratch}/particles"
g++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -pthread -I"${root}" \
    "${root}/tests/renderer/test_nearby_render_diagnostic.cpp" -o "${scratch}/diagnostic"
"${scratch}/diagnostic"
/home/kevums/.local/ps3dev-gcc13-da9c7f75/ppu/bin/ppu-g++ \
    -D__PSL1GHT__=1 -mcpu=cell -mhard-float -std=gnu++20 -Wall -Wextra -Wpedantic -Werror \
    -I"${root}" -c "${root}/tests/renderer/test_nearby_render_diagnostic.cpp" -o "${scratch}/diagnostic-ppu.o"
printf 'WP1316_STANDALONE_RSX_DIAGNOSTIC_COMPILE_PASS\n'
bash "${root}/scripts/check-terrain-global-texture-wp1300.sh"
git -C "${root}" show 49b09249:platform/ps3/osg/OsgRenderLeafBridge.cpp > "${scratch}/control.cpp"
g++ "${flags[@]}" "${root}/tests/renderer/test_osg_render_leaf_bridge.cpp" "${scratch}/control.cpp" \
    "${osg}/build-host/lib/libosgUtil.a" "${osg}/build-host/lib/libosg.a" \
    "${osg}/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "${scratch}/control"
if "${scratch}/control" > "${scratch}/control.log" 2>&1; then
    printf 'WP1316 original bridge unexpectedly passed particle routing\n' >&2
    exit 1
fi
grep -F 'FAIL: particle provider is reached once with the real OSG frame number' "${scratch}/control.log"
printf 'WP1316_ORIGINAL_BRIDGE_NEGATIVE_CONTROL_PASS\n'
mkdir -p "${scratch}/components/nifosg"
cp "${source}/components/nifosg/particle."{hpp,cpp} "${scratch}/components/nifosg/"
git -C "${scratch}" apply --check --recount "${root}/overlays/openmw-0.51.0/wp1316-ps3-native-particle-provider.patch"
git -C "${scratch}" apply --recount "${root}/overlays/openmw-0.51.0/wp1316-ps3-native-particle-provider.patch"
cat > "${scratch}/engine-contract.cpp" <<'CPP'
#include "components/nifosg/particle.hpp"
#include <type_traits>
#include <platform/ps3/osg/OsgParticleGeometryProvider.hpp>
#if defined(__PSL1GHT__)
static_assert(std::is_base_of_v<OpenMWPS3::OSG::ParticleGeometryProvider, NifOsg::ParticleSystem>);
#else
static_assert(!std::is_base_of_v<OpenMWPS3::OSG::ParticleGeometryProvider, NifOsg::ParticleSystem>);
#endif
static_assert(!std::is_abstract_v<NifOsg::ParticleSystem>);
CPP
# The engine's PS3 NIF headers include SDK intrinsics. Use the actual PPU
# component rule for the PS3 check. Compile the desktop branch with the host
# compiler, without injecting any of the PS3-only compatibility headers.
python3 - "${scratch}" "${source}" <<'PY'
import shlex, subprocess, sys
from pathlib import Path
scratch, source = map(Path, sys.argv[1:])
build = Path('/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build')
target = 'components/CMakeFiles/components.dir/nifosg/particle.cpp.obj'
raw = subprocess.check_output(['ninja', '-C', str(build), '-t', 'commands', target], text=True).splitlines()[-1]
base = shlex.split(raw)
assert Path(base[0]).name == 'ppu-g++' and base.count('-o') == 1
assert not any(x in base for x in ('&&', '||', ';', '|', '>', '<'))
original = str(source / 'components/nifosg/particle.cpp')
assert base.count(original) == 1 and any(x.startswith('-D__PSL1GHT__') for x in base)
base[base.index(original)] = str(scratch / 'engine-contract.cpp')
base[1:1] = ['-I' + str(scratch), '-I' + str(source / 'components/nifosg')]
for variant in ('ps3',):
    command = base.copy()
    output = str(scratch / (variant + '-contract.o'))
    for flag, value in (('-o', output), ('-MF', output + '.d'), ('-MT', output)):
        assert command.count(flag) == 1
        command[command.index(flag) + 1] = value
    subprocess.run(command, cwd=build, check=True)
PY
g++ "${flags[@]}" -Wno-unused-parameter -I"${scratch}" -I"${source}/components/nifosg" -I"${source}" \
    -c "${scratch}/engine-contract.cpp" -o "${scratch}/desktop-contract.o"
printf 'WP1316_ENGINE_PARTICLE_CONTRACT_PASS ps3=1 desktop_unchanged=1\n'
