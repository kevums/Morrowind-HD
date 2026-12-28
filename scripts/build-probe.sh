#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="${OPENMW_PS3_BUILD_DIR:-${root}/build/wp010-probe}"
evidence_label="${OPENMW_PS3_EVIDENCE_LABEL:-compile_only}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

verify_args=(
  --root "${PS3DEV}"
  --lock "${root}/config/toolchain-lock.json"
)
if [[ -n "${PS3_TOOLCHAIN_ARCHIVE:-}" ]]; then
  verify_args+=(--archive "${PS3_TOOLCHAIN_ARCHIVE}")
fi
python3 "${root}/tools/verify_toolchain.py" "${verify_args[@]}"

cmake -S "${root}" -B "${build_dir}" \
  -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
  -DCMAKE_BUILD_TYPE=Release \
  -DOPENMW_PS3_EVIDENCE_LABEL="${evidence_label}"
cmake --build "${build_dir}" --parallel

"${PS3DEV}/ppu/bin/ppu-size" \
  "${build_dir}/platform/ps3/probe/openmw_ps3_cxx20_probe.elf" \
  > "${build_dir}/openmw_ps3_cxx20_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-g++" -std=c++20 -dM -E -x c++ /dev/null \
  > "${build_dir}/compiler-macros.txt"

python3 "${root}/tools/generate_capability_report.py" \
  --elf "${build_dir}/platform/ps3/probe/openmw_ps3_cxx20_probe.elf" \
  --map "${build_dir}/openmw_ps3_cxx20_probe.map" \
  --size-report "${build_dir}/openmw_ps3_cxx20_probe.size.txt" \
  --compiler "${PS3DEV}/ppu/bin/ppu-g++" \
  --toolchain-lock "${root}/config/toolchain-lock.json" \
  --out-json "${root}/reports/cxx20-capability.json" \
  --out-md "${root}/reports/cxx20-capability.md"

printf 'Probe build complete: %s\n' "${build_dir}"
