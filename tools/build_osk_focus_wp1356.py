#!/usr/bin/env python3
"""Reproduce the shipped SDL events object, replace only it, and relink WP1350."""
import argparse
import copy
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from control_additive_fog_units_wp1319 import ROOT, ENGINE, sdk_environment
from prepare_global_map_image_wp1355 import BASELINE, BASELINE_SHA
from prepare_osk_focus_wp1356 import SDL, REL, SOURCE_SHA, candidate
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

SDL_BUILD = Path('/home/kevums/.cache/openmw-ps3/wp1054-sdl2-canonical-name-v2/build-ppu')
SDL_ARCHIVE = ROOT / 'artifacts/diagnostics/wp1312-connection-id-ppu-v1/libSDL2.a'
SDL_SHA = '7f5b0d1b9a72ff75d7f7c61b03c49390c7d0f0f1170863c81089d8cf1016a6a4'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--host-result', type=Path, required=True)
    parser.add_argument('--baseline-audit', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    watched = {}
    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = digest(path)
        assert expected is None or h == expected, str(path)
        watched[str(path)] = h
        return path
    def read(path, expected=None): return json.loads(watch(path, expected).read_bytes())
    baseline = read(BASELINE, BASELINE_SHA)
    audit = read(args.baseline_audit)
    assert audit['verification_passed'] and audit['work_package'] == 'WP-1350'
    assert audit['native_evidence'] == str(BASELINE)
    for p, h in audit['checked_files_sha256'].items(): watch(p, h)
    manifest = read(args.source_manifest)
    original = watch(SDL / REL, SOURCE_SHA)
    source = watch(manifest['candidate_source'], manifest['candidate_sha256'])
    assert candidate(original.read_text()) == source.read_text()
    watch(manifest['patch'], manifest['patch_sha256'])
    host = read(args.host_result)
    assert host['passed'] and host['asan_ubsan'] and not host['ordinary_chargen_accepted']
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    watch(SDL_ARCHIVE, SDL_SHA)
    makefile = watch(SDL_BUILD / 'Makefile')
    compiler = Path(baseline['link_command'][0]).with_name('ppu-gcc')
    ar = compiler.with_name('ppu-ar')
    for p in (compiler, ar, Path(__file__)): watch(p)
    flags = []
    for name in ('CFLAGS', 'EXTRA_CFLAGS'):
        match = re.findall(r'^' + name + r'\s*=\s*(.*)$', makefile.read_text(), re.M)
        assert len(match) == 1
        flags += shlex.split(match[0])
    flags += ['-I' + str(original.parent)]
    original_members = archive_members(SDL_ARCHIVE)
    member_name = 'SDL_PSL1GHTevents.o'
    original_object_sha = [h for n, h in original_members if n == member_name]
    assert len(original_object_sha) == 1 and len(original_members) == 148
    output.mkdir(parents=True)
    commands, dependency_hashes, objects = {}, {}, {}
    for label, path in [('control', original), ('candidate', source)]:
        obj = output / label / member_name
        obj.parent.mkdir()
        command = [str(compiler), *flags, '-MD', '-MF', str(obj) + '.d', '-c', str(path), '-o', str(obj)]
        subprocess.run(command, cwd=SDL_BUILD, env=sdk_environment(command), check=True)
        # The SDL Makefile uses relative include paths; resolve dependencies
        # against its build directory, including SDK/system headers from -MD.
        raw = Path(str(obj) + '.d').read_text().replace('\\\n', ' ')
        deps = shlex.split(raw.partition(':')[2])
        hashes = {}
        for name in deps:
            p = Path(name); p = p if p.is_absolute() else SDL_BUILD / p
            p = watch(p); hashes[str(p)] = watched[str(p)]
        dependency_hashes[label] = hashes
        commands[label] = command
        objects[label] = dict(path=str(obj), sha256=digest(obj), dependency_file_sha256=digest(Path(str(obj) + '.d')))
        if label == 'control':
            assert digest(obj) == original_object_sha[0], 'Shipped SDL events object did not reproduce'
            print('WP1356_SDL_CONTROL_PASS sha256=' + digest(obj), flush=True)
    assert {p: h for p, h in dependency_hashes['control'].items() if p != str(original)} == {
        p: h for p, h in dependency_hashes['candidate'].items() if p != str(source)}
    archive = output / 'libSDL2.a'
    shutil.copyfile(SDL_ARCHIVE, archive)
    subprocess.run([str(ar), 'rD', str(archive), objects['candidate']['path']], check=True)
    expected_members = [(n, objects['candidate']['sha256'] if n == member_name else h) for n, h in original_members]
    assert archive_members(archive) == expected_members
    watch(archive)
    print('WP1356_SDL_ARCHIVE_PASS replaced=1 retained=147', flush=True)
    command = list(baseline['link_command'])
    replace_link_input(command, SDL_ARCHIVE, archive)
    report = dict(work_package='WP-1356', baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(args.source_manifest.resolve()), source_manifest_sha256=digest(args.source_manifest),
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result),
        sdl_compile_commands=commands, sdl_objects=objects, sdl_dependency_sha256=dependency_hashes,
        sdl_archive=str(archive), sdl_archive_sha256=digest(archive), sdl_control_reproduced=True,
        sdl_replaced_members=[member_name], sdl_retained_members=147, controller_reconnect_retained=True,
        units=copy.deepcopy(baseline['units']), engine_applied_copies=copy.deepcopy(baseline['engine_applied_copies']),
        protected_original_sha256=copy.deepcopy(baseline['protected_original_sha256']), archives=[],
        production_baseline_promoted=False, hardware_package_promoted=False, ordinary_chargen_accepted=False,
        link_passed=False, inputs_unchanged=False)
    scratch = []
    try:
        for old in baseline['archives']:
            origin = Path(old['original'])
            units = [u for u in baseline['units'] if u['archive'] == str(origin)]
            changed = {Path(u['candidate_object']).name: u for u in units}
            members = archive_members(origin)
            assert len(changed) == len(units)
            for n, u in changed.items():
                assert [h for name, h in members if name == n] == [u['original_sha256']]
                watch(u['candidate_object'], u['candidate_sha256'])
            rebuilt = output / Path(old['path']).name
            shutil.copyfile(origin, rebuilt); scratch.append(rebuilt)
            subprocess.run([str(ar), 'rD', str(rebuilt)] + [u['candidate_object'] for u in units], check=True)
            assert archive_members(rebuilt) == [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in members]
            assert digest(rebuilt) == old['sha256'], 'Unchanged WP1350 archive failed exact reproduction'
            report['archives'].append(dict(original=str(origin), path=str(rebuilt), sha256=old['sha256'],
                baseline_reproduced_exactly=True, ordered_members_verified=True))
            replace_link_input(command, Path(old['path']), rebuilt)
        raw = output / 'openmw-wp1356-v1-raw.elf'
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        verify(watched)
        print('WP1356_NATIVE_LINK_BEGIN game_objects_retained=34 sdl_members_replaced=1', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent / name, output / name)
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = watched
        (output / 'candidate-identity.json').write_text(json.dumps(report, indent=2) + '\n')
    assert report['inputs_unchanged']
    for p in scratch:
        assert p.parent == output
        p.unlink()
    print('WP1356_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__': main()
