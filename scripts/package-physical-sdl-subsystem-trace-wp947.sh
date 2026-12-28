#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
export OPENMW_PS3_REPO_ROOT_OVERRIDE="$(realpath "${root}")"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP947"
export OPENMW_PS3_PHYSICAL_LABEL="wp947-v1.79-single-player-sdl-subsystem-trace"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/artifacts/diagnostics/wp947-single-player-sdl-subsystem-trace-hardware"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="c251cf60bb08c17e45a82ecfdf0e105d3db6ca7ea7c5b9b88ca0a3fa9e560681"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="52d2029f8c9d35f50c646669c5eb0c7908f39da97ee88c988d37500a12e70849"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="93dfdee6c6aaa1d86fd79c03bfa063dfbac16644f859963b0c7851cd00835604"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="52d3fe98c80a2faacc70cbc9d8bf4f2fdbf9d77c4511b7486e19c9b57e0c003c"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18626528"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29580"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/tools/stage_physical_sdl_subsystem_trace_wp947.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-sdl-subsystem-trace-wp947.sh"

exec "${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-video-handoff-wp939.sh"
