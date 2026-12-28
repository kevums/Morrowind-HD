#!/usr/bin/env bash
set -euo pipefail

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

output="${1:?Usage: make-ps3-libstdcxx-globals-object.sh OUTPUT_OBJECT}"
archive="${PS3DEV}/ppu/powerpc64-ps3-elf/lib/libstdc++.a"
ar="${PS3DEV}/ppu/bin/ppu-ar"
objcopy="${PS3DEV}/ppu/bin/ppu-objcopy"
readelf="${PS3DEV}/ppu/bin/ppu-readelf"
expected_archive_sha="fef14bffb43b3c5a46a4471abd0d871b4e702511b5c34a5203aad44336158f50"
expected_member_sha="c574d13746cc8e209a06b68a3479a9ed503c3f581a9266efc06b95d20b7d2ef0"
expected_output_sha="63ed5c5d98b14b82dcaa1bb5b3cded07bfb93a890a18e8774cbb20890987e536"

for required in "${archive}" "${ar}" "${objcopy}" "${readelf}"; do
    [[ -f "${required}" ]] || {
        printf 'Missing pinned toolchain input: %s\n' "${required}" >&2
        exit 1
    }
done
printf '%s  %s\n' "${expected_archive_sha}" "${archive}" | \
    sha256sum --check --status

temp_dir="$(mktemp -d "${TMPDIR:-/tmp}/openmw-ps3-libstdcxx.XXXXXX")"
cleanup() {
    rm -rf -- "${temp_dir}"
}
trap cleanup EXIT

(cd "${temp_dir}" && "${ar}" x "${archive}" globals_io.o)
printf '%s  %s\n' "${expected_member_sha}" "${temp_dir}/globals_io.o" | \
    sha256sum --check --status

# GCC 13.2 gives the standard-stream initializer priority 90. PSL1GHT's
# newlib runtime constructors use priority 105, so the legacy reverse .ctors
# walker otherwise starts iostreams before the heap, syscalls, and locks.
# Priority 110 retains early standard-stream initialization while placing the
# platform runtime first. Renaming 65535-90 to 65535-110 makes that exact ELF
# ordering change without modifying any executable code or data.
"${objcopy}" \
    --rename-section .ctors.65445=.ctors.65425,alloc,load,data,contents \
    "${temp_dir}/globals_io.o" "${temp_dir}/globals_io_ps3.o"

section_table="$("${readelf}" -SW "${temp_dir}/globals_io_ps3.o")"
grep -Fq '.ctors.65425' <<< "${section_table}"
if grep -Fq '.ctors.65445' <<< "${section_table}"; then
    printf 'Original iostream constructor priority survived objcopy\n' >&2
    exit 1
fi
printf '%s  %s\n' "${expected_output_sha}" \
    "${temp_dir}/globals_io_ps3.o" | sha256sum --check --status

mkdir -p "$(dirname "${output}")"
install -m 0644 "${temp_dir}/globals_io_ps3.o" "${output}"
printf 'PPU libstdc++ startup compatibility object: %s\n' "${output}"
sha256sum "${output}"
