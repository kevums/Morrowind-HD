#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
tested_root="${root}/artifacts/diagnostics/wp1193-ps3-controller-ui-hardware-save-safe-v2"
layout="${tested_root}/stage/USRDIR/openmw/resources/vfs/mygui/openmw_controllerbuttons.layout"
expected_layout_sha256="d4f0cdedff1c01c0705cc1be5f793dbbcfc214777a7fec21b88413a481a974bc"
[[ "$(sha256sum "${layout}" | cut -d' ' -f1)" == "${expected_layout_sha256}" ]]
for path in omw_psx_button_x.dds omw_psx_button_circle.dds \
  omw_psx_button_square.dds omw_psx_button_triangle.dds \
  omw_psx_button_dpad.dds; do
  grep -Fq "${path}" "${layout}"
done
! grep -Eq 'omw_steam_button_(a|b|x|y|dpad)\.dds' "${layout}"

export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP1193"
export OPENMW_PS3_PHYSICAL_LABEL="wp1193-v2.07-ps3-controller-ui-save-safe"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${tested_root}"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="5ac98d059ae63a4a4098ae68a1e65d513f42881a21a973afe9b9b74377efcad5"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="9d14ac80d5640d8d83eab98927f7efb51a153e4638d6da32548bf66f6c4a9032"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="5a127413ad140dbceec5bf2f11a6a1b90fcc4ef21fce85f08af6777a1dd67b82"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="1448259e98321df59f7ef0695db174ef8fd2567815d79d41b10fdded74bf0231"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18486912"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29837"
export OPENMW_PS3_PHYSICAL_EXPECTED_FILES="396"
export OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES="63"
export OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS="459"
export OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE="1"
export OPENMW_PS3_PHYSICAL_EXPECTED_CONFIG_LINE="skip-menu=false"
export OPENMW_PS3_PHYSICAL_RUNTIME_ROOT="/dev_hdd0/game/OMWP00010/USRDIR"
export OPENMW_PS3_PHYSICAL_VARIANT_SENTINEL="USRDIR/openmw/wp1193-ps3-controller-ui.enabled"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${root}/tools/stage_ps3_controller_ui_hardware_wp1193.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${root}/scripts/package-ps3-controller-ui-hardware-wp1193.sh"
exec "${root}/scripts/package-physical-video-handoff-wp939.sh"
