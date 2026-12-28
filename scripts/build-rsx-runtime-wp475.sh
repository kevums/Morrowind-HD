#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
build_dir="${OPENMW_PS3_RSX_BUILD_DIR:-${XDG_CACHE_HOME:-${HOME}/.cache}/openmw-ps3/wp475-rsx-runtime}"

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_RSX_BUILD_DIR="${build_dir}"
bash "${root}/scripts/build-rsx-probe.sh"

archive="${build_dir}/platform/ps3/rsx/libopenmw_ps3_rsx_runtime.a"
[[ -s "${archive}" ]]
"${PS3DEV}/ppu/bin/ppu-nm" -C "${archive}" \
    | grep -F 'LegacyGlRsxCommandSink::install()' >/dev/null
"${PS3DEV}/ppu/bin/ppu-nm" -C "${archive}" \
    | grep -F 'RsxRenderDevice::initialize()' >/dev/null
sha256sum "${archive}"
printf 'WP-475 native RSX runtime archive: %s\n' "${archive}"
