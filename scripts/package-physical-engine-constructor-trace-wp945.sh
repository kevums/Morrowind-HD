#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
export OPENMW_PS3_REPO_ROOT_OVERRIDE="$(realpath "${root}")"
export OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP945"
export OPENMW_PS3_PHYSICAL_LABEL="wp945-v1.78-single-player-engine-constructor-trace"
export OPENMW_PS3_PHYSICAL_TESTED_ROOT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/artifacts/diagnostics/wp945-single-player-engine-constructor-trace-hardware"
export OPENMW_PS3_PHYSICAL_MANIFEST_SHA256="90c904435d5a0472b7ebde7938e66f9fe5fc3a1bff762a76174749d238d436cc"
export OPENMW_PS3_PHYSICAL_SFO_SHA256="5c66eef36cb6ab5fc6dc57c452b8b85fae6765aefa068d898884293a1ff24c68"
export OPENMW_PS3_PHYSICAL_EBOOT_SHA256="8af139c80f1ae181d79ac416ee41d762a60a766bb79f60ed12e83bfda4920d41"
export OPENMW_PS3_PHYSICAL_CONFIG_SHA256="8c7bfc448ddde07f902c02aa9dc435973dcb025a2c408a45d6b33706fabd2a0c"
export OPENMW_PS3_PHYSICAL_EBOOT_BYTES="18626384"
export OPENMW_PS3_PHYSICAL_CONFIG_BYTES="29585"
export OPENMW_PS3_PHYSICAL_STAGE_TOOL="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/tools/stage_physical_engine_constructor_trace_wp945.py"
export OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT="${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-engine-constructor-trace-wp945.sh"

exec "${OPENMW_PS3_REPO_ROOT_OVERRIDE}/scripts/package-physical-video-handoff-wp939.sh"
