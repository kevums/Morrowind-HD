#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
tested_root="${root}/artifacts/diagnostics/wp1291-main-menu-log-isolation-save-safe"
settings="${tested_root}/stage/USRDIR/config/openmw/settings.cfg"
layout="${tested_root}/stage/USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout"
config="${tested_root}/stage/USRDIR/openmw/openmw.cfg"
expected_settings_sha256="c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
expected_layout_sha256="8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
expected_manifest_sha256="ad1f2cdaff63df424c20f9b39b25a03bc18e2254c9b47e4e2c32fccbc45cf24e"
expected_sfo_sha256="1ec3b4c34c6642ca01eb1e7c4184ac8fd2740099f3b917d93d3f6414beafa446"
passive_sentinel="USRDIR/openmw/wp1291-main-menu-log-isolation.enabled"
forbidden_sentinels=(
  USRDIR/openmw/wp1054-canonical-name-commit.enabled
  USRDIR/openmw/wp1055-canonical-race-traversal.enabled
  USRDIR/openmw/wp1059-canonical-race-selection.enabled
  USRDIR/openmw/wp1061-canonical-class-choice.enabled
  USRDIR/openmw/wp1181-canonical-chargen-completion.enabled
  USRDIR/openmw/wp1182-post-chargen-visible-ui.enabled
  USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled
  USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled
)

[[ "$(sha256sum "${settings}" | cut -d' ' -f1)" == "${expected_settings_sha256}" ]]
[[ "$(sha256sum "${layout}" | cut -d' ' -f1)" == "${expected_layout_sha256}" ]]
grep -Fxq 'viewing distance = 16384' "${settings}"
grep -Fxq 'distant terrain = true' "${settings}"
grep -Fxq 'object paging = true' "${settings}"
grep -Fxq 'object paging active grid = false' "${settings}"
grep -Fxq 'water culling = true' "${settings}"
grep -Fq 'name="Ps3DisplayTab"' "${layout}"
grep -Fq '720p / 60' "${layout}"
grep -Fq 'name="Ps3StereoDepth"' "${layout}"
grep -Fxq 'skip-menu=false' "${config}"
! grep -Fxq 'new-game=true' "${config}"
! grep -Eq '^start=' "${config}"
[[ -s "${tested_root}/stage/${passive_sentinel}" ]]
for forbidden in "${forbidden_sentinels[@]}"; do
  [[ ! -e "${tested_root}/stage/${forbidden}" ]] || {
    printf 'WP1291 tested stage retains forbidden automation: %s\n' \
      "${forbidden}" >&2
    exit 1
  }
done
if find "${tested_root}/stage" -type f \( -name '*.omwsave' -o -name '*.esm' \
    -o -name '*.esp' -o -name '*.omwaddon' -o -name '*.omwgame' \
    -o -name '*.bsa' -o -name '*.ba2' \) -print -quit | grep -q .; then
  printf 'WP1291 tested stage contains a save fixture or game data\n' >&2
  exit 1
fi

forbid_paths="$(IFS=:; printf '%s' "${forbidden_sentinels[*]}")"
export OPENMW_PS3_REPO_ROOT_OVERRIDE="${root}"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP1291"
export OPENMW_PS3_PHYSICAL_LABEL="wp1291-v2.34-main-menu-log-isolation-save-safe"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${tested_root}"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="${expected_manifest_sha256}"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="${expected_sfo_sha256}"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="ddd2b17b416a74a1ef47ac7db05db430e20e05589e8f957ef72cfd4456f573d6"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="1448259e98321df59f7ef0695db174ef8fd2567815d79d41b10fdded74bf0231"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18520256"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29837"
export OPENMW_PS3_PHYSICAL_EXPECTED_FILES="400"
export OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES="63"
export OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS="463"
export OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE="1"
export OPENMW_PS3_PHYSICAL_EXPECTED_CONFIG_LINE="skip-menu=false"
export OPENMW_PS3_PHYSICAL_RUNTIME_ROOT="/dev_hdd0/game/OMWP00010/USRDIR"
export OPENMW_PS3_PHYSICAL_VARIANT_SENTINEL="${passive_sentinel}"
export OPENMW_PS3_PHYSICAL_FORBID_PATHS="${forbid_paths}"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${root}/tools/stage_main_menu_log_isolation_wp1291.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${root}/scripts/package-main-menu-log-isolation-wp1291.sh"
exec "${root}/scripts/package-physical-video-handoff-wp939.sh"
