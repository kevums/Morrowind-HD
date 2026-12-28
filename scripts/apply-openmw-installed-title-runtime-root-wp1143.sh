#!/usr/bin/env bash
set -euo pipefail

: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
installed_root="/dev_hdd0/game/OMWP00010/USRDIR"
expected_files=14
expected_occurrences=54

mapfile -t files < <(
    grep -R -l '/app_home' "${source_root}" \
        --include='*.cpp' --include='*.hpp' --include='CMakeLists.txt' \
        | sort
)
occurrences="$({ grep -R -h -o '/app_home' "${source_root}" \
    --include='*.cpp' --include='*.hpp' --include='CMakeLists.txt' \
    || true; } | wc -l)"

if [[ "${#files[@]}" -eq 0 && "${occurrences}" -eq 0 ]]; then
    existing="$({ grep -R -h -o "${installed_root}" "${source_root}" \
        --include='*.cpp' --include='*.hpp' --include='CMakeLists.txt' \
        || true; } | wc -l)"
    [[ "${existing}" -eq "${expected_occurrences}" ]] || {
        printf 'WP1143 installed-root state drift: expected %u replacements, found %u\n' \
            "${expected_occurrences}" "${existing}" >&2
        exit 1
    }
    printf 'WP1143_OPENMW_INSTALLED_ROOT_ALREADY_APPLIED root=%s occurrences=%u\n' \
        "${installed_root}" "${existing}"
    exit 0
fi

[[ "${#files[@]}" -eq "${expected_files}" ]] || {
    printf 'WP1143 source-file drift: expected %u, found %u\n' \
        "${expected_files}" "${#files[@]}" >&2
    exit 1
}
[[ "${occurrences}" -eq "${expected_occurrences}" ]] || {
    printf 'WP1143 occurrence drift: expected %u, found %u\n' \
        "${expected_occurrences}" "${occurrences}" >&2
    exit 1
}

for file in "${files[@]}"; do
    perl -pi -e "s#/app_home#${installed_root}#g" "${file}"
done

remaining="$({ grep -R -h -o '/app_home' "${source_root}" \
    --include='*.cpp' --include='*.hpp' --include='CMakeLists.txt' \
    || true; } | wc -l)"
installed="$({ grep -R -h -o "${installed_root}" "${source_root}" \
    --include='*.cpp' --include='*.hpp' --include='CMakeLists.txt' \
    || true; } | wc -l)"
[[ "${remaining}" -eq 0 && "${installed}" -eq "${expected_occurrences}" ]]

printf 'WP1143_OPENMW_INSTALLED_ROOT_APPLIED root=%s files=%u occurrences=%u\n' \
    "${installed_root}" "${#files[@]}" "${installed}"
