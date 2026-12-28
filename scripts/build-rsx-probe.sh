#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="${OPENMW_PS3_RSX_BUILD_DIR:-${root}/build/rsx-probe}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${OPENMW_PS3_CG_LIBRARY_DIR:?OPENMW_PS3_CG_LIBRARY_DIR must contain separately installed libCg.so}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

fixture_args=()
if [[ -n "${OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER:-}" ]]; then
    fixture_header="$(realpath "${OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER}")"
    fixture_args+=("-DOPENMW_PS3_NIF_SCENE_FIXTURE_HEADER=${fixture_header}")
else
    # Do not let a prior local-content build survive in the CMake cache after
    # the caller returns to the redistributable, asset-free baseline.
    fixture_args+=("-DOPENMW_PS3_NIF_SCENE_FIXTURE_HEADER=")
fi

frame_packed_probe=OFF
if [[ "${OPENMW_PS3_FRAME_PACKED_PROBE:-0}" == "1" ]]; then
    frame_packed_probe=ON
fi

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

cmake -S "${root}" -B "${build_dir}" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_RSX_PROBE=ON \
    -DOPENMW_PS3_FRAME_PACKED_PROBE="${frame_packed_probe}" \
    -DOPENMW_PS3_CG_LIBRARY_DIR="${OPENMW_PS3_CG_LIBRARY_DIR}" \
    "${fixture_args[@]}"
cmake --build "${build_dir}" --target openmw_ps3_rsx_probe --parallel

python3 "${root}/tools/verify_shader_outputs.py" \
    --lock "${root}/config/shader-toolchain-lock.json" \
    --build-dir "${build_dir}"

python3 "${root}/tools/build_shader_pack.py" \
    --expected-lock "${root}/config/shader-pack-lock.json" \
    --ps3dev-root "${PS3DEV}" \
    --cg-library-dir "${OPENMW_PS3_CG_LIBRARY_DIR}" \
    --output-dir "${build_dir}/shader-pack-validation" \
    --manifest-out "${build_dir}/shader-pack-manifest.json"

"${PS3DEV}/ppu/bin/ppu-size" \
    "${build_dir}/platform/ps3/rsx/openmw_ps3_rsx_probe.elf" \
    > "${build_dir}/openmw_ps3_rsx_probe.size.txt"
sha256sum \
    "${build_dir}/platform/ps3/rsx/openmw_ps3_rsx_probe.elf" \
    "${build_dir}/platform/ps3/rsx/solid_color.vpo" \
    "${build_dir}/platform/ps3/rsx/solid_color.fpo" \
    "${build_dir}/platform/ps3/rsx/textured_lod.vpo" \
    "${build_dir}/platform/ps3/rsx/textured_lod.fpo"
