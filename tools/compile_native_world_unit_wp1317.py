#!/usr/bin/env python3
"""Reproduce one native bridge object before compiling a census-only change."""
import argparse
import json
import os
import shlex
import subprocess
from pathlib import Path

from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import check_restoration
from verify_restoration_manifest_wp1316 import digest


TARGET = 'components/CMakeFiles/components.dir/home/kevums/.cache/openmw-ps3/repo-link/platform/ps3/osg/OsgNativeWorldBridge.cpp.obj'
CENSUS = 'platform/ps3/osg/OsgNearbyRenderCensus.hpp'


def dependencies(build):
    lines = subprocess.check_output(['ninja', '-C', str(build), '-t', 'deps', TARGET], text=True).splitlines()
    if not lines or not lines[0].startswith(TARGET + ': #deps ') or '(VALID)' not in lines[0]:
        raise RuntimeError('Expected valid recorded native bridge dependencies')
    return {str(Path(line.strip()).resolve()) for line in lines[1:] if line.startswith('    ')}


def consumers(build, header):
    found, target = [], None
    with subprocess.Popen(['ninja', '-C', str(build), '-t', 'deps'], text=True, stdout=subprocess.PIPE) as process:
        for line in process.stdout:
            if ': #deps ' in line and not line.startswith('    '):
                target = line.split(': #deps ', 1)[0]
            elif line.startswith('    ') and line.strip().endswith('/' + CENSUS) \
                    and Path(line.strip()).resolve() == header:
                found.append(target)
        if process.wait() != 0:
            raise RuntimeError('Could not inspect all header consumers')
    return sorted(set(found))


def compiled_dependencies(object_path):
    raw = Path(str(object_path) + '.d').read_text(encoding='utf-8').replace('\\\n', ' ')
    target, separator, values = raw.partition(':')
    if not target or not separator:
        raise RuntimeError('Missing compiler-generated dependency rule')
    return {str(Path(path).resolve()) for path in shlex.split(values)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-root', type=Path, required=True)
    parser.add_argument('--restoration-report', type=Path, required=True)
    parser.add_argument('--expected-census-sha256', required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--control-report', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    header = (root / CENSUS).resolve()
    build, output = args.build_root.resolve(), args.output_root.resolve()
    if output.exists():
        parser.error('Object output directory must be new')
    if digest(header) != args.expected_census_sha256:
        raise RuntimeError('Census header identity changed')
    restoration = json.loads(args.restoration_report.read_text(encoding='utf-8'))
    protected = check_restoration(restoration)
    command = rule(build, TARGET)
    original_command = list(command)
    if command[command.index('-o') + 1] != TARGET:
        raise RuntimeError('Unexpected native bridge compiler output')
    dependency_paths = dependencies(build)
    if str(header) not in dependency_paths:
        raise RuntimeError('Census header absent from recorded dependency closure')
    affected = consumers(build, header)
    if affected != [TARGET]:
        raise RuntimeError('Census header has additional consumers; rebuild all of them')
    dep_hashes = {path: digest(Path(path)) for path in sorted(dependency_paths)}
    original_object = build / TARGET
    object_sha = digest(original_object)
    if args.control_report:
        control = json.loads(args.control_report.read_text(encoding='utf-8'))
        if control.get('mode') != 'unchanged-control' or control.get('object_reproduced_exactly') is not True \
                or control.get('inputs_unchanged') is not True or control['original_object_sha256'] != object_sha \
                or control['original_compile_command'] != command or control['header_consumers'] != affected:
            raise RuntimeError('Expected an exact unchanged object control for these build inputs')
        expected = dict(control['dependency_sha256'])
        expected[str(header)] = args.expected_census_sha256
        if expected != dep_hashes:
            raise RuntimeError('An input besides the explicitly selected census header changed')
        if control['dependency_sha256'][str(header)] == args.expected_census_sha256:
            raise RuntimeError('Candidate census header is unchanged')
    output.mkdir(parents=True)
    object_path = output / 'OsgNativeWorldBridge.cpp.obj'
    command[command.index('-o') + 1] = str(object_path)
    for flag in ('-MF', '-MT'):
        if command.count(flag) != 1:
            raise RuntimeError('Unexpected dependency-output flags')
        command[command.index(flag) + 1] = str(object_path) + ('.d' if flag == '-MF' else '')
    sdk = Path(command[0]).parents[2]
    environment = dict(os.environ)
    environment.update(PS3DEV=str(sdk), PSL1GHT=str(sdk))
    environment['PATH'] = str(sdk / 'bin') + ':' + str(sdk / 'ppu/bin') + ':' + os.environ.get('PATH', '')
    report = {'work_package': 'WP-1317', 'mode': 'candidate' if args.control_report else 'unchanged-control',
        'original_object': str(original_object), 'original_object_sha256': object_sha,
        'object': str(object_path), 'original_compile_command': original_command, 'compile_command': command,
        'dependency_sha256': dep_hashes, 'header_consumers': affected,
        'control_report': str(args.control_report) if args.control_report else None,
        'control_report_sha256': digest(args.control_report) if args.control_report else None,
        'census_sha256': args.expected_census_sha256, 'compilation_passed': False,
        'generated_dependency_closure_matched': False,
        'object_reproduced_exactly': False, 'inputs_unchanged': False}
    watched = {**protected, **dep_hashes, str(original_object): object_sha,
        str(build / '.ninja_deps'): digest(build / '.ninja_deps'),
        str(build / '.ninja_log'): digest(build / '.ninja_log'),
        str(build / 'build.ninja'): digest(build / 'build.ninja')}
    print('WP1317_OBJECT_COMPILE_BEGIN mode=' + report['mode'] + ' dependencies=' + str(len(dep_hashes)), flush=True)
    try:
        subprocess.run(command, cwd=build, env=environment, check=True)
        report['generated_dependency_closure_matched'] = compiled_dependencies(object_path) == dependency_paths
        if not report['generated_dependency_closure_matched']:
            raise RuntimeError('Compilation introduced untracked dependencies; establish their input identities first')
        report['compilation_passed'] = True
        report['object_sha256'] = digest(object_path)
        report['object_reproduced_exactly'] = report['object_sha256'] == object_sha
        if not args.control_report and not report['object_reproduced_exactly']:
            raise RuntimeError('Unchanged source does not reproduce the native bridge object')
        if args.control_report and report['object_reproduced_exactly']:
            raise RuntimeError('Diagnostic change produced an unchanged object')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [path for path, sha in watched.items() if digest(Path(path)) != sha]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'object-identity.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if not report['inputs_unchanged']:
        raise RuntimeError('Compiler changed an authoritative input')
    print('WP1317_OBJECT_COMPILE_PASS mode=' + report['mode'] + ' sha256=' + report['object_sha256'], flush=True)


if __name__ == '__main__':
    main()
