#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
tested_root="${root}/artifacts/diagnostics/wp1285-pre-rsx-cursor-freeze-isolation-save-safe"
settings="${tested_root}/stage/USRDIR/config/openmw/settings.cfg"
layout="${tested_root}/stage/USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout"
expected_settings_sha256="c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
expected_layout_sha256="8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
expected_manifest_sha256="0239c6e4ae83a2463f4b280ccf3146a9442da59e2ca2414e472548b7998a8e14"
expected_sfo_sha256="1891a12d5529047d4e751d47a41b6679cfdcb6d1472b94b8fc305fdd31cc5879"

[[ "$(sha256sum "${settings}" | cut -d' ' -f1)" == "${expected_settings_sha256}" ]]
[[ "$(sha256sum "${layout}" | cut -d' ' -f1)" == "${expected_layout_sha256}" ]]
grep -Fxq 'viewing distance = 16384' "${settings}"
grep -Fxq 'distant terrain = true' "${settings}"
grep -Fxq 'object paging = true' "${settings}"
grep -Fxq 'object paging active grid = false' "${settings}"
grep -Fxq 'water culling = true' "${settings}"
grep -Fq 'name="Ps3DisplayTab"' "${layout}"
grep -Fq '1080p / 30 Side-by-Side 3D' "${layout}"
grep -Fq 'name="Ps3StereoDepth"' "${layout}"
[[ -s "${tested_root}/stage/USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled" ]]
[[ -s "${tested_root}/stage/USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled" ]]
[[ ! -e "${tested_root}/stage/USRDIR/openmw/wp1211-world-phase-timing.enabled" ]]
if find "${tested_root}/stage" -type f \( -name '*.omwsave' -o -name '*.esm' \
    -o -name '*.esp' -o -name '*.omwaddon' -o -name '*.omwgame' \
    -o -name '*.bsa' -o -name '*.ba2' \) -print -quit | grep -q .; then
    printf 'WP1285 tested stage contains a save fixture or game data\n' >&2
    exit 1
fi

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP1285"
export OPENMW_PS3_PHYSICAL_LABEL="wp1285-v2.31-pre-rsx-cursor-freeze-isolation-save-safe"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${tested_root}"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="${expected_manifest_sha256}"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="${expected_sfo_sha256}"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="7deaabc54a8f124248a237a079bc6c69bb8a53c1dce3746debe05d0c1fe6e3f8"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="1448259e98321df59f7ef0695db174ef8fd2567815d79d41b10fdded74bf0231"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18519936"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29837"
export OPENMW_PS3_PHYSICAL_EXPECTED_FILES="407"
export OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES="63"
export OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS="470"
export OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE="1"
export OPENMW_PS3_PHYSICAL_EXPECTED_CONFIG_LINE="skip-menu=false"
export OPENMW_PS3_PHYSICAL_RUNTIME_ROOT="/dev_hdd0/game/OMWP00010/USRDIR"
export OPENMW_PS3_PHYSICAL_VARIANT_SENTINEL="USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${root}/tools/stage_pre_rsx_cursor_freeze_isolation_wp1285.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${root}/scripts/package-pre-rsx-cursor-freeze-isolation-wp1285.sh"
exec "${root}/scripts/package-physical-video-handoff-wp939.sh"
