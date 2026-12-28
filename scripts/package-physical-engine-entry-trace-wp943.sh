#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
export OPENMW_PS3_REPO_ROOT_OVERRIDE="$(realpath "${root}")"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP943"
export OPENMW_PS3_PHYSICAL_LABEL="wp943-v1.77-single-player-engine-entry-trace"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/artifacts/diagnostics/wp943-single-player-engine-entry-trace-hardware"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="0b5f4d3169ca606d62ed5321208ba281d08d8131db231d57702d503e520258ee"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="c4d2fcd1c8d52582c895addfe21cf47b1b7b01e0dfb535d013bb52f76609f9c5"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="401426ffe943a369b120ce32bf80713fb1cf723335f42ffca71dea66f39d3cdd"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="e298f2bebf4183a3f79025f0aed180a4b7bdb7d4bc7972c2daeb016147fffb3f"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18626528"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29579"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/tools/stage_physical_engine_entry_trace_wp943.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-engine-entry-trace-wp943.sh"

exec "${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-video-handoff-wp939.sh"
