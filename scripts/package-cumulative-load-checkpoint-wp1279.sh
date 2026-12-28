#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
tested_root="${root}/artifacts/diagnostics/wp1279-cumulative-load-hardware-save-safe"
settings="${tested_root}/stage/USRDIR/config/openmw/settings.cfg"
layout="${tested_root}/stage/USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout"
expected_settings_sha256="c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
expected_layout_sha256="8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"

[[ "$(sha256sum "${settings}" | cut -d' ' -f1)" == "${expected_settings_sha256}" ]]
[[ "$(sha256sum "${layout}" | cut -d' ' -f1)" == "${expected_layout_sha256}" ]]
grep -Fxq 'viewing distance = 16384' "${settings}"
grep -Fxq 'distant terrain = true' "${settings}"
grep -Fxq 'object paging = true' "${settings}"
grep -Fxq 'object paging active grid = false' "${settings}"
grep -Fxq 'water culling = true' "${settings}"
grep -Fq 'name="Ps3DisplayTab"' "${layout}"
grep -Fq '720p / 30 Frame Packed 3D' "${layout}"
grep -Fq 'name="Ps3StereoDepth"' "${layout}"
[[ -e "${tested_root}/stage/USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled" ]]
[[ ! -e "${tested_root}/stage/USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled" ]]
[[ ! -e "${tested_root}/stage/USRDIR/openmw/wp1211-world-phase-timing.enabled" ]]
if find "${tested_root}/stage" -type f \( -name '*.omwsave' -o -name '*.esm' \
    -o -name '*.esp' -o -name '*.omwaddon' -o -name '*.omwgame' \
    -o -name '*.bsa' -o -name '*.ba2' \) -print -quit | grep -q .; then
    printf 'WP1279 tested stage contains a save fixture or game data\n' >&2
    exit 1
fi

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP1279"
export OPENMW_PS3_PHYSICAL_LABEL="wp1279-v2.29-cumulative-load-checkpoint-save-safe"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${tested_root}"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="17b08bb90438c3583e9ee8f71498b87a328c6967663ef72bae76b6963231c395"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="1b0d93ee6c149484a74b701b107c1483aab3ff26fcd38bf61e7d8c1ded2f37fb"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="798651f54104c1b2df687f3c186aa67a7da18c81409e33b819d4f58f8ee63871"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="1448259e98321df59f7ef0695db174ef8fd2567815d79d41b10fdded74bf0231"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18539056"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29837"
export OPENMW_PS3_PHYSICAL_EXPECTED_FILES="406"
export OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES="63"
export OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS="469"
export OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE="1"
export OPENMW_PS3_PHYSICAL_EXPECTED_CONFIG_LINE="skip-menu=false"
export OPENMW_PS3_PHYSICAL_RUNTIME_ROOT="/dev_hdd0/game/OMWP00010/USRDIR"
export OPENMW_PS3_PHYSICAL_VARIANT_SENTINEL="USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${root}/tools/stage_cumulative_load_checkpoint_wp1279.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${root}/scripts/package-cumulative-load-checkpoint-wp1279.sh"
exec "${root}/scripts/package-physical-video-handoff-wp939.sh"
