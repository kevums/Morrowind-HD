#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash.patch"
fixture="${repo_root}/tests/content/fixtures/wp1255_hash_equivalence.cpp"
temp_root="$(mktemp -d /tmp/openmw-wp1255-hash-equivalence.XXXXXX)"
candidate_applied=0

cleanup() {
    if [[ "${candidate_applied}" == "1" ]]; then
        git -C "${source_root}" apply --recount --unidiff-zero -R "${patch_file}"
    fi
    rm -rf "${temp_root}"
}
trap cleanup EXIT

if grep -Fq 'getHashBytes(std::string_view value)' "${source_root}/components/files/hash.cpp"; then
    printf 'WP1255 direct-byte hash is already active in source\n' >&2
    exit 1
fi
git -C "${source_root}" apply --check --recount --unidiff-zero "${patch_file}"
git -C "${source_root}" apply --recount --unidiff-zero "${patch_file}"
candidate_applied=1

"${CXX:-g++}" -std=c++20 -D__PSL1GHT__ \
    -I"${source_root}" \
    -I"${source_root}/extern/smhasher/include" \
    -I"${source_root}/extern/smhasher/include/smhasher" \
    "${fixture}" \
    "${source_root}/components/files/hash.cpp" \
    "${source_root}/extern/smhasher/MurmurHash3.cpp" \
    -o "${temp_root}/wp1255-hash-equivalence"
"${temp_root}/wp1255-hash-equivalence"
