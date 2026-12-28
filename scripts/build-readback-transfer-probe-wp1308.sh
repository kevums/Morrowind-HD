#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
work_package="${OPENMW_PS3_TRANSFER_WORK_PACKAGE:-1308}"
case "${work_package}" in
    1308) default_output="${root}/artifacts/diagnostics/wp1308-readback-transfer-probe-v8" ;;
    1309) default_output="${root}/artifacts/diagnostics/wp1309-gpu-transfer-probe-v2" ;;
    *) echo 'Unsupported transfer work package' >&2; exit 2 ;;
esac
output="${OPENMW_PS3_TRANSFER_OUTPUT_ROOT:-${OPENMW_PS3_WP1308_OUTPUT_ROOT:-${default_output}}}"
source="${root}/tests/renderer/readback_transfer_probe_wp${work_package}.c"
compiler_root="/home/kevums/.local/ps3dev-gcc13-wp1064-os"
package_root="/home/kevums/.local/ps3dev-gcc13-da9c7f75"
runtime_root="/home/kevums/.cache/openmw-ps3/wp962-128k-heap-region-runtime-prefix"
export PS3DEV="${compiler_root}" PSL1GHT="${compiler_root}"
[[ "$(sha256sum "${runtime_root}/lv2-crt0.o" | cut -d ' ' -f 1)" == 0335bf2c502da7bba637276d9a38b6951bdf548beff0ab1d3fd84811af93e124 ]]
[[ "$(sha256sum "${runtime_root}/libc.a" | cut -d ' ' -f 1)" == 2633cc09da7dab23409e5471237743ebc9fa8ee1466346e1a7ff4c151fd17e13 ]]
[[ "$(sha256sum "${runtime_root}/librt.a" | cut -d ' ' -f 1)" == 5b8759f213fcbc44e18678c56f4e49c014804fe81bd4998a52cf788341520201 ]]
[[ ! -e "${output}" ]] || { printf 'Probe output must be new\n' >&2; exit 2; }
mkdir -p "${output}/stage/USRDIR"
cp "${source}" "${output}/probe-source.c"
cp "${BASH_SOURCE[0]}" "${output}/build-script.sh"
if [[ "${work_package}" == 1309 ]]; then
    cp "${root}/platform/ps3/rsx/RsxReadbackTransfer.h" "${output}/RsxReadbackTransfer.h"
fi
"${compiler_root}/ppu/bin/ppu-gcc" -std=gnu11 -O2 -Wall -Wextra -Werror \
    -mcpu=cell -mhard-float -mminimal-toc -ffunction-sections -fdata-sections \
    -D__PSL1GHT__=1 -D_GNU_SOURCE=1 -D_POSIX_C_SOURCE=200809L \
    -B"${runtime_root}/" -L"${runtime_root}" \
    -I"${compiler_root}/ppu/include" -L"${compiler_root}/ppu/lib" \
    "${source}" \
    -Wl,--gc-sections,-Map,"${output}/readback-transfer.map" \
    -lrsx -lgcm_sys -lsysutil -lrt -llv2 -lm \
    -o "${output}/readback-transfer-raw.elf"
python3 "${root}/tools/verify_ps3_inline_savres.py" \
    --objdump "${package_root}/ppu/bin/ppu-objdump" "${output}/readback-transfer-raw.elf" \
    | tee "${output}/inline-savres.txt"
cp "${output}/readback-transfer-raw.elf" "${output}/readback-transfer-linked.elf"
"${package_root}/ppu/bin/ppu-strip" "${output}/readback-transfer-linked.elf"
"${package_root}/bin/sprxlinker" "${output}/readback-transfer-linked.elf"
"${package_root}/bin/make_self" "${output}/readback-transfer-linked.elf" "${output}/stage/USRDIR/EBOOT.BIN"
python3 /home/kevums/.local/ps3dev-host-tools-e965e3d8/sfo.py \
    --title "OpenMW PS3 WP${work_package} Transfer Probe" --appid "OMWP0${work_package}" \
    -f "${root}/config/param-readback-transfer-wp${work_package}.xml" "${output}/stage/PARAM.SFO"
sha256sum "${source}" \
    "${runtime_root}/lv2-crt0.o" "${runtime_root}/libc.a" "${runtime_root}/librt.a" \
    "${output}/readback-transfer-raw.elf" "${output}/readback-transfer-linked.elf" \
    "${output}/stage/USRDIR/EBOOT.BIN" "${output}/stage/PARAM.SFO" > "${output}/SHA256SUMS"
cat "${output}/SHA256SUMS"
