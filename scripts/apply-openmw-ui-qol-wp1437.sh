#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source_root="${1:?Pass the applied OpenMW source tree}"
overlay="${repo_root}/overlays/openmw-0.51.0/wp1437-ps3-ui-qol.patch"
if git -C "${source_root}" apply --reverse --check "${overlay}" >/dev/null 2>&1; then
    echo 'WP1437 UI overlay already applied'
    exit 0
fi
git -C "${source_root}" apply --check "${overlay}"
git -C "${source_root}" apply "${overlay}"
