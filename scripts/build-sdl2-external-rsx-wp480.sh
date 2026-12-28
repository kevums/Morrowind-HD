#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
cache_home="${XDG_CACHE_HOME:-${HOME}/.cache}"
source_dir="${OPENMW_PS3_SDL2_SOURCE:-${cache_home}/openmw-ps3/sdl2-psl1ght-2.31.0}"
work_root="${OPENMW_PS3_SDL2_WORK_ROOT:-${cache_home}/openmw-ps3/wp480-sdl2-external-rsx}"
build_dir="${work_root}/build-ppu"
prefix="${work_root}/prefix-ppu"
rsx_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp480-external-rsx-owner.patch"
gamepad_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp605-dualshock-gamepad-mapping.patch"
registration_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp605-psl1ght-driver-registration.patch"
pad_init_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp605-psl1ght-pad-init-limit.patch"
pad_info_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp605-psl1ght-pad-info2-detection.patch"
pad_correctness_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp605-psl1ght-port-and-state-correctness.patch"
pad_hotplug_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp605-psl1ght-hotplug-notification.patch"
osk_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp610-xmb-osk-text-input.patch"
video_adoption_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp948-native-display-adoption-and-video-trace.patch"
osk_reservation_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp1053-reserve-osk-container-at-sdl-init.patch"
diagnostic_name_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp1054-diagnostic-osk-name-commit.patch"
post_use_osk_release_overlay="${root}/overlays/sdl2-psl1ght-2.31.0/wp1055-release-osk-container-after-use.patch"
expected_commit="ff728706388b4cfa0bd666e3a8897987e1400681"
expected_license_sha="9b9e1764f06701bcf7ce21e942c682d5921ba0900c6fca760321b1c8837a9662"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PATH}"

if [[ "${root}" == *' '* || "${work_root}" == *' '* || "${source_dir}" == *' '* ]]; then
    printf 'WP-480 repository, source, and work roots must not contain spaces:\n  %s\n  %s\n  %s\n' \
        "${root}" "${source_dir}" "${work_root}" >&2
    exit 2
fi
python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"
if [[ ! -e "${source_dir}/.git" ]]; then
    mkdir -p "$(dirname "${source_dir}")"
    git clone --filter=blob:none --no-checkout \
        https://github.com/humbertodias/sdl2_psl1ght_.git "${source_dir}"
    git -C "${source_dir}" fetch --depth 1 origin "${expected_commit}"
    git -C "${source_dir}" checkout --detach "${expected_commit}"
fi
[[ "$(git -C "${source_dir}" rev-parse HEAD)" == "${expected_commit}" ]]
[[ -x "${source_dir}/configure" ]]
[[ -s "${source_dir}/LICENSE.txt" ]]
printf '%s  %s\n' "${expected_license_sha}" \
    "${source_dir}/LICENSE.txt" | sha256sum --check --status
grep -Fq 'set(SDL_VERSION "${SDL_MAJOR_VERSION}.${SDL_MINOR_VERSION}.${SDL_MICRO_VERSION}")' \
    "${source_dir}/CMakeLists.txt"
grep -Fq 'set(SDL_MINOR_VERSION 31)' "${source_dir}/CMakeLists.txt"

apply_overlay() {
    local label="$1"
    local overlay="$2"
    if git -C "${source_dir}" apply --check "${overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${overlay}" 2>/dev/null; then
        :
    else
        printf '%s SDL2 overlay is neither cleanly applicable nor already applied: %s\n' \
            "${label}" "${overlay}" >&2
        exit 1
    fi
}
apply_overlay 'WP-480' "${rsx_overlay}"
apply_overlay 'WP-605' "${gamepad_overlay}"
apply_overlay 'WP-605 registration' "${registration_overlay}"
apply_overlay 'WP-605 pad-init limit' "${pad_init_overlay}"
apply_overlay 'WP-605 pad-info2 detection' "${pad_info_overlay}"
apply_overlay 'WP-605 pad port/state correctness' "${pad_correctness_overlay}"
apply_overlay 'WP-605 pad hotplug notification' "${pad_hotplug_overlay}"
apply_overlay 'WP-610 XMB OSK text input' "${osk_overlay}"
apply_overlay 'WP-948 native display adoption and video trace' \
    "${video_adoption_overlay}"
apply_overlay 'WP-1053 early reusable OSK container' \
    "${osk_reservation_overlay}"
apply_overlay 'WP-1054 diagnostic OSK name commit' \
    "${diagnostic_name_overlay}"
apply_overlay 'WP-1055 post-use OSK container release' \
    "${post_use_osk_release_overlay}"
grep -Fq 'OPENMW_PS3_EXTERNAL_RSX' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTvideo.c"
grep -Fq 'OPENMW_PS3_EXTERNAL_RSX' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTmodes.c"
grep -Fq '.a = { EMappingKind_Button, 9 }' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq '.b = { EMappingKind_Button, 10 }' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'return SDL_TRUE;' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq '.GetGamepadMapping = SDL_SYS_JoystickGetGamepadMapping' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq '&SDL_PSL1GHT_JoystickDriver' \
    "${source_dir}/src/joystick/SDL_joystick.c"
grep -Fq 'ioPadInit( MAX_PORT_NUM)' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
if grep -Fq 'ioPadInit( MAX_PADS)' \
        "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"; then
    printf 'WP-605 SDL2 passes the 127-entry storage limit to cellPadInit\n' >&2
    exit 1
fi
grep -Fq 'ioPadGetInfo2(&padinfo)' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'padinfo.port_status[i] & 1U' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'for(i = 0; i < MAX_PORT_NUM; i++)' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'joy_data[numberOfJoysticks].port = (int)i' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'SDL_calloc(1, sizeof(struct joystick_hwdata))' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'ioPadGetData(joystick->hwdata->port, &new_pad_data)' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq '(Sint16)(((int)new_pad_data.btn * 257) - 32768)' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'SDL_PrivateJoystickAdded((SDL_JoystickID)i)' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'SDL_PrivateJoystickRemoved((SDL_JoystickID)i)' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'return (SDL_JoystickID)joy_data[device_index].port;' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq 'SDL_SYS_JoystickGetDeviceSteamVirtualGamepadSlot' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
grep -Fq '.GetDevicePath = SDL_SYS_JoystickGetDevicePath' \
    "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"
if grep -Fq 'Got info2 rc=' \
        "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"; then
    printf 'WP-605 SDL2 still logs pad topology on every event poll\n' >&2
    exit 1
fi
if grep -Fq 'ioPadGetInfo(&padinfo)' \
        "${source_dir}/src/joystick/psl1ght/SDL_sysjoystick.c"; then
    printf 'WP-605 SDL2 still uses the legacy pad-info layout\n' >&2
    exit 1
fi
grep -Fq 'PSL1GHT_HasPhysicalKeyboard(_this)' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'sysMemContainerCreate(&oskState.container' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'oskLoadAsync(oskState.container' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'SDL_SendKeyboardText(text)' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'SYSUTIL_OSK_UNLOADED' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'WP610_OSK_SKIPPED physical_keyboard=1' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'oskState.commit = SDL_FALSE;' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'PSL1GHT_BeginOsk(_this)' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTvideo.c"
grep -Fq 'OPENMW_PS3_WP1053_OSK_CONTAINER schema=1' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq '#define PSL1GHT_OSK_CONTAINER_BYTES (2 * 1024 * 1024)' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'PSL1GHT_ReserveOskContainer()' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'PSL1GHT_DestroyOskContainer();' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'OPENMW_PS3_WP1054_OSK_AUTOCOMMIT schema=1' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'wp1054-canonical-name-commit.enabled' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'OPENMW_PS3_WP1055_OSK_CONTAINER_RELEASE schema=1' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTevents.c"
grep -Fq 'openmw_ps3_sdl_native_display_mode' \
    "${source_dir}/src/video/psl1ght/SDL_PSL1GHTmodes.c"
grep -Fq 'openmw_ps3_wp948_sdl_video_trace.txt' \
    "${source_dir}/src/video/SDL_video.c"

if [[ -e "${build_dir}/config.status" ]]; then
    printf 'WP-480 SDL2 build must be fresh: %s\n' "${build_dir}" >&2
    exit 2
fi
mkdir -p "${build_dir}" "${prefix}"

ppu_flags="-O2 -mcpu=cell -mhard-float -mminimal-toc"
ppu_flags+=" -ffunction-sections -fdata-sections"
ppu_flags+=" -DOPENMW_PS3_EXTERNAL_RSX=1 -D__PSL1GHT__=1"
ppu_flags+=" -I${PSL1GHT}/ppu/include"
(
    cd "${build_dir}"
    OPENMW_PS3_EXTERNAL_RSX=1 \
    CFLAGS="${ppu_flags}" \
    LDFLAGS="-L${PSL1GHT}/ppu/lib -Wl,--gc-sections -lrt -llv2" \
        "${source_dir}/configure" \
            --prefix="${prefix}" \
            --host=powerpc64-ps3-elf \
            --disable-shared \
            --enable-static \
            --enable-atomic=yes \
            --enable-video-psl1ght=yes \
            --enable-joystick=yes \
            --enable-audio=yes
    make -j"${jobs}"
    make install
)

library="${prefix}/lib/libSDL2.a"
[[ -s "${library}" ]]
[[ -s "${prefix}/include/SDL2/SDL.h" ]]
[[ -s "${prefix}/lib/cmake/SDL2/sdl2-config.cmake" ]]
nm_output="$(${PS3DEV}/ppu/bin/ppu-nm -C "${library}")"
grep -F 'PSL1GHT_VideoInit' <<< "${nm_output}" >/dev/null
grep -F 'SDL_SYS_JoystickGetGamepadMapping' <<< "${nm_output}" >/dev/null
grep -F 'PSL1GHT_BeginOsk' <<< "${nm_output}" >/dev/null
if ! "${PS3DEV}/ppu/bin/ppu-nm" -u "${library}" \
        | grep -F 'SDL_PSL1GHT_JoystickDriver' >/dev/null; then
    printf 'WP-605 SDL2 central joystick registry does not reference PSL1GHT\n' >&2
    exit 1
fi
if ! "${PS3DEV}/ppu/bin/ppu-nm" -u "${library}" \
        | grep -F 'oskLoadAsync' >/dev/null; then
    printf 'WP-610 SDL2 archive does not import the PSL1GHT OSK service\n' >&2
    exit 1
fi
if grep -F 'initializeGPU' <<< "${nm_output}" >/dev/null; then
    printf 'WP-480 SDL2 still contains the forbidden private RSX initializer\n' >&2
    exit 1
fi
if "${PS3DEV}/ppu/bin/ppu-nm" -u "${library}" \
        | grep -E ' (rsxInit|videoConfigure|gcmSetDisplayBuffer|gcmSetFlip|gcmSetFlipMode|gcmSetWaitFlip|gcmGetFlipStatus|gcmResetFlipStatus|rsxFlushBuffer)$' \
        >/dev/null; then
    printf 'WP-480 SDL2 still imports an RSX/video ownership function\n' >&2
    exit 1
fi
if ! "${PS3DEV}/ppu/bin/ppu-nm" -u "${library}" \
        | grep -F 'openmw_ps3_sdl_native_display_mode' >/dev/null; then
    printf 'WP-948 SDL2 does not import the native display-mode owner hook\n' >&2
    exit 1
fi
if "${PS3DEV}/ppu/bin/ppu-nm" -u "${library}" \
        | grep -E ' (videoGetState|videoGetResolution)$' >/dev/null; then
    printf 'WP-948 external-RSX SDL2 still queries stale native video state\n' >&2
    exit 1
fi

sha256sum "${library}" "${rsx_overlay}" "${gamepad_overlay}" \
    "${registration_overlay}" "${pad_init_overlay}" "${pad_info_overlay}" \
    "${pad_correctness_overlay}" "${pad_hotplug_overlay}" "${osk_overlay}" \
    "${video_adoption_overlay}" "${osk_reservation_overlay}" \
    "${diagnostic_name_overlay}" "${post_use_osk_release_overlay}" \
    | tee "${work_root}/wp480-wp605-sha256.txt"
printf '%s\n' \
    'WP-480 SDL2 external-RSX contract passed:' \
    "  source commit: ${expected_commit}" \
    '  SDL preserves PS3 event, input, window-metadata, and audio link surfaces' \
    '  SDL exposes the native PS3 pad through the GameController API' \
    '  SDL opens the XMB OSK for text input when USB keyboard 0 is absent' \
    '  SDL reserves a bounded 2 MiB OSK container before content consumes the default memory pool and releases it after OSK unload' \
    '  SDL can inject a marked diagnostic name only after a real no-input OSK lifecycle' \
    '  SDL display metadata adopts the authoritative OpenMW native frame surface' \
    '  SDL emits a durable internal video-initialization trace' \
    '  input and audio behavior remain covered by their separate runtime gates' \
    '  SDL does not initialize RSX, configure video, or submit flips' \
    "  Cell prefix: ${prefix}"
