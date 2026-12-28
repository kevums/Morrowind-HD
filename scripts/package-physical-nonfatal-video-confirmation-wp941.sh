#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
export OPENMW_PS3_REPO_ROOT_OVERRIDE="$(realpath "${root}")"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP941"
export OPENMW_PS3_PHYSICAL_LABEL="wp941-v1.76-single-player-video-confirmation"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/artifacts/diagnostics/wp941-single-player-nonfatal-video-confirmation-hardware"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="cb896b90a10c8dd7b7cde21a019902d11abf0cda545532e6c3cd4055e61a6604"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="62cacfa57f95208bcc7e5e1233e4f21e076979f23ab4a8ba97ca3e1a93cef632"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="f86f93753a50e4c86bad57772614d85c3ae38545928d0b1408f66858c63d592b"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="aef7a6a2f4fee067d2ad2a2aa8fd2e857de0f464951c0fce85a67cf721354917"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18625824"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29588"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/tools/stage_physical_nonfatal_video_confirmation_wp941.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-nonfatal-video-confirmation-wp941.sh"

exec "${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-video-handoff-wp939.sh"
