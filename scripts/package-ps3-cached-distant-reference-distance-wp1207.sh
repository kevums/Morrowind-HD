#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
tested_root="${root}/artifacts/diagnostics/wp1207-cached-distant-reference-distance-hardware-save-safe"
settings="${tested_root}/stage/USRDIR/config/openmw/settings.cfg"
expected_settings_sha256="c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
[[ "$(sha256sum "${settings}" | cut -d' ' -f1)" == "${expected_settings_sha256}" ]]
grep -Fxq 'viewing distance = 16384' "${settings}"
grep -Fxq 'distant terrain = true' "${settings}"
grep -Fxq 'object paging = true' "${settings}"
grep -Fxq 'object paging active grid = false' "${settings}"
grep -Fxq 'water culling = true' "${settings}"
[[ -e "${tested_root}/stage/USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled" ]]
[[ ! -e "${tested_root}/stage/USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled" ]]

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP1207"
export OPENMW_PS3_PHYSICAL_LABEL="wp1207-v2.20-cached-distant-reference-distance-save-safe"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${tested_root}"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="0bac4638f25143ea6a9c14da7deaab655f933a413141059c56d8413236dafe54"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="3039304e5b4d8671b05979c3438fec7d810ef9896d0804b74f0ce7a0682de234"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="3ba51f9f99f668dd0d93b3865d34c67adc649ba445c3fc4bbe22ccfe345f8814"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="1448259e98321df59f7ef0695db174ef8fd2567815d79d41b10fdded74bf0231"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18513024"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29837"
export OPENMW_PS3_PHYSICAL_EXPECTED_FILES="406"
export OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES="63"
export OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS="469"
export OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE="1"
export OPENMW_PS3_PHYSICAL_EXPECTED_CONFIG_LINE="skip-menu=false"
export OPENMW_PS3_PHYSICAL_RUNTIME_ROOT="/dev_hdd0/game/OMWP00010/USRDIR"
export OPENMW_PS3_PHYSICAL_VARIANT_SENTINEL="USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${root}/tools/stage_ps3_cached_distant_reference_distance_wp1207.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${root}/scripts/package-ps3-cached-distant-reference-distance-wp1207.sh"
exec "${root}/scripts/package-physical-video-handoff-wp939.sh"
