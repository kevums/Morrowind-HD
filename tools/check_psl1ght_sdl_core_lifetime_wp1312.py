#!/usr/bin/env python3
"""Build real SDL input core and both drivers with ioPad mocks and a video tripwire."""
import argparse
import contextlib
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/sdl2-psl1ght-wp1054-source-v2')
REL = Path('src/joystick/psl1ght/SDL_sysjoystick.c')
EXPECTED = '2a76194e18f69d376a303dfe620f29d1b1e1bacd99e45031e10140cba474446f'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--build-root', type=Path, help='Optional persistent, isolated host-test cache')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Report must be new')
    original = SOURCE / REL
    if digest(original) != EXPECTED:
        raise RuntimeError('Authoritative driver changed')
    patch = ROOT / 'overlays/sdl2-psl1ght-2.31.0/wp1312-unique-controller-connection-ids.patch'
    if args.build_root:
        marker = args.build_root / 'WP1312-HOST-TEST'
        if args.build_root.exists() and (not marker.is_file() or marker.read_text() != str(SOURCE)):
            raise RuntimeError('Refusing to reuse an unrelated build directory')
        args.build_root.mkdir(parents=True, exist_ok=True)
        marker.write_text(str(SOURCE))
    context = (contextlib.nullcontext(str(args.build_root)) if args.build_root else
               tempfile.TemporaryDirectory(prefix='openmw-wp1312-full-sdl-'))
    with context as temporary:
        directory = Path(temporary)
        candidate = directory / REL
        candidate.parent.mkdir(parents=True, exist_ok=True)
        candidate.write_bytes(original.read_bytes())
        subprocess.run(['git', 'apply', '--check', '--recount', str(patch)], cwd=directory, check=True)
        subprocess.run(['git', 'apply', '--recount', str(patch)], cwd=directory, check=True)
        # SDL stays unchanged. Its static library resolves the platform driver
        # from each executable, allowing both controls to share the exact core.
        cmake = f'''cmake_minimum_required(VERSION 3.16)
project(Wp1312Core C)
add_subdirectory("{SOURCE}" sdl)
target_compile_definitions(SDL2-static PRIVATE SDL_JOYSTICK_PSL1GHT=1 DECLSPEC=)
# The authoritative source has an autoconf-generated PPU SDL_config.h. Force
# CMake's generated host config first, without rewriting that source header.
set(host_config "${{CMAKE_CURRENT_BINARY_DIR}}/sdl/include-config-release/SDL2/SDL_config.h")
target_compile_options(SDL2-static PRIVATE "-include${{host_config}}")
foreach(variant control candidate)
  add_executable(${{variant}} "{ROOT}/tests/input/psl1ght_sdl_core_lifetime_wp1312.c"
      "{ROOT}/tests/input/wp1312_unused_video.c")
  target_compile_definitions(${{variant}} PRIVATE SDL_JOYSTICK_PSL1GHT=1 DECLSPEC=)
  target_compile_options(${{variant}} PRIVATE "-include${{host_config}}"
      -Werror=implicit-function-declaration -Werror=int-conversion)
  target_include_directories(${{variant}} PRIVATE "{ROOT}/tests/input/wp1312_mock" "{original.parent}" "{SOURCE}/src/video")
  target_link_libraries(${{variant}} PRIVATE SDL2-static)
endforeach()
target_sources(control PRIVATE "{original}")
target_sources(candidate PRIVATE "{candidate}")
# Host dynamic-API renaming must precede public prototypes in the old driver.
# Production PPU disables dynapi; no production source is rewritten here.
set_source_files_properties("{original}" "{candidate}" PROPERTIES
    COMPILE_OPTIONS "-include{SOURCE}/src/SDL_internal.h")
'''
        (directory / 'CMakeLists.txt').write_text(cmake, encoding='utf-8')
        options = ['-DSDL_SHARED=OFF', '-DSDL_STATIC=ON', '-DSDL_TEST=OFF',
                   '-DSDL_AUDIO=OFF', '-DSDL_VIDEO=OFF', '-DSDL_RENDER=OFF',
                   '-DSDL_HAPTIC=OFF', '-DSDL_SENSOR=OFF', '-DSDL_HIDAPI=OFF',
                   '-DSDL_VIRTUAL_JOYSTICK=OFF', '-DCMAKE_BUILD_TYPE=Release']
        subprocess.run(['cmake', '-S', str(directory), '-B', str(directory / 'build'),
                        '-G', 'Ninja', *options], check=True)
        subprocess.run(['cmake', '--build', str(directory / 'build'), '--target',
                        'control', 'candidate', '--parallel', '2'], check=True)
        variants = {}
        for variant in ['control', 'candidate']:
            run = subprocess.run([str(directory / 'build' / variant)], capture_output=True, text=True)
            print(run.stdout, flush=True)
            cases = dict((name, passed == '1') for name, passed in
                         re.findall(r'case=(\S+) passed=([01])', run.stdout))
            if len(cases) != 11 or run.returncode not in (0, 1):
                raise RuntimeError(f'Incomplete test (exit {run.returncode}): ' + run.stdout + run.stderr)
            variants[variant] = {'exit_code': run.returncode, 'cases': cases,
                                 'driver_sha256': digest(original if variant == 'control' else candidate)}
        core_sha = digest(SOURCE / 'src/joystick/SDL_joystick.c')
        gamecontroller_sha = digest(SOURCE / 'src/joystick/SDL_gamecontroller.c')
        library_sha = digest(directory / 'build/sdl/libSDL2.a')
    expected_failures = {'replacement_is_distinct_connection', 'replacement_is_attached',
                         'replacement_button_works', 'replacement_axis_works'}
    passed = ({key for key, value in variants['control']['cases'].items() if not value} == expected_failures
              and all(variants['candidate']['cases'].values()) and digest(original) == EXPECTED)
    report = {'work_package': 'WP-1312', 'variants': variants,
              'sdl_core_compiled': True, 'sdl_joystick_sha256': core_sha,
              'sdl_gamecontroller_sha256': gamecontroller_sha, 'host_library_sha256': library_sha,
              'retained_owner_reconnection_passed': passed, 'authoritative_driver_unchanged': digest(original) == EXPECTED,
              'mocked_boundary': 'ioPad calls; unused video bootstrap aborts if called; host pad fields do not model PS3 ABI',
              'openmw_oics_compiled': False, 'game_linked': False,
              'physical_timeout_recovery_verified': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
