#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:?usage: apply-openmw-ps3-rsx-software-cursor-wp1216.sh SOURCE_ROOT}")"
window_manager="${source_root}/apps/openmw/mwgui/windowmanagerimp.cpp"
render_manager="${source_root}/components/myguiplatform/myguirendermanager.cpp"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1216-ps3-rsx-software-cursor.patch"

if grep -Fq 'OPENMW_PS3_SOFTWARE_CURSOR schema=2' "${window_manager}" \
    && grep -Fq 'submitSoftwareCursor(viewport)' "${render_manager}"; then
    printf 'WP1216 RSX software cursor already applied: %s\n' "${source_root}"
    exit 0
fi

if ! grep -Fq 'OPENMW_PS3_SOFTWARE_CURSOR schema=1' "${window_manager}"; then
    bash "${repo_root}/scripts/apply-openmw-ps3-software-cursor-wp1214.sh" \
        "${source_root}"
fi

grep -Fq 'mNativeUiBridge.submit(vertices' "${render_manager}"
patch --directory="${source_root}" --strip=1 --forward < "${patch_file}"
grep -Fq 'OPENMW_PS3_SOFTWARE_CURSOR schema=2' "${window_manager}"
grep -Fq 'submitSoftwareCursor(viewport)' "${render_manager}"
printf 'WP1216 RSX software cursor applied: %s\n' "${source_root}"
