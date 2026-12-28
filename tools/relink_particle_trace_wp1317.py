#!/usr/bin/env python3
"""Link the isolated, dependency-checked particle census diagnostic object."""
import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from compile_native_world_unit_wp1317 import TARGET, CENSUS, compiled_dependencies, dependencies, consumers
from reproduce_native_link_wp1316 import archive_members, check_restoration
from verify_restoration_manifest_wp1316 import digest


BASELINE_RAW_SHA = '793049fd9ef1c3e88de4652d79d95248561af7b99f2125d68983dc362b9168dd'
ARCHIVE = 'components/libcomponents.a'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-root', type=Path, required=True)
    parser.add_argument('--native-control', type=Path, required=True)
    parser.add_argument('--link-control', type=Path, required=True)
    parser.add_argument('--candidate-object-report', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--work-package', default='WP-1317')
    parser.add_argument('--raw-name')
    args = parser.parse_args()
    if not re.fullmatch(r'WP-[0-9]+', args.work_package):
        parser.error('Expected a numbered work package')
    raw_name = args.raw_name or ('openmw-' + args.work_package.lower().replace('-', '') + '-v1-raw.elf')
    if not re.fullmatch(r'openmw-wp[0-9]+-v[0-9]+-raw\.elf', raw_name):
        parser.error('Expected a local versioned raw ELF basename')
    build, output = args.build_root.resolve(), args.output_root.resolve()
    if output.exists():
        parser.error('Native output directory must be new')
    control = json.loads(args.link_control.read_text(encoding='utf-8'))
    candidate = json.loads(args.candidate_object_report.read_text(encoding='utf-8'))
    restoration = json.loads((args.native_control / 'FULL-RESTORATION-RECHECK.json').read_text(encoding='utf-8'))
    protected = check_restoration(restoration)
    if control.get('baseline_reproduced_exactly') is not True or control.get('authoritative_inputs_unchanged') is not True \
            or control.get('actual_raw_sha256') != BASELINE_RAW_SHA:
        raise RuntimeError('Expected the exact WP1316 raw link control')
    if candidate.get('mode') != 'candidate' or candidate.get('compilation_passed') is not True \
            or candidate.get('inputs_unchanged') is not True or candidate['original_object'] != str(build / TARGET):
        raise RuntimeError('Expected the successfully compiled isolated diagnostic object')
    object_control_path = Path(candidate['control_report'])
    object_control = json.loads(object_control_path.read_text(encoding='utf-8'))
    if digest(object_control_path) != candidate['control_report_sha256'] \
            or object_control.get('object_reproduced_exactly') is not True \
            or object_control.get('inputs_unchanged') is not True:
        raise RuntimeError('Unchanged object control identity changed')
    header = (Path(__file__).resolve().parents[1] / CENSUS).resolve()
    if consumers(build, header) != [TARGET] or dependencies(build) != set(candidate['dependency_sha256']):
        raise RuntimeError('Diagnostic header dependency closure changed')
    object_path = Path(candidate['object'])
    if compiled_dependencies(object_path) != set(candidate['dependency_sha256']):
        raise RuntimeError('Candidate compilation introduced unchecked dependencies')
    if digest(object_path) != candidate['object_sha256'] \
            or digest(build / TARGET) != candidate['original_object_sha256']:
        raise RuntimeError('Candidate or authoritative object identity changed')
    watched = {**control['explicit_input_hashes'], **protected, **candidate['dependency_sha256'],
        str(object_path): candidate['object_sha256'], str(object_control_path): digest(object_control_path),
        str(args.link_control): digest(args.link_control),
        str(args.candidate_object_report): digest(args.candidate_object_report)}
    for row in control['archives']:
        if row.get('ordered_member_payloads_match_expected') is not True:
            raise RuntimeError('Expected verified reconstructed OSG archives')
        watched[row['path']] = row['sha256']
    for path, sha in watched.items():
        if digest(Path(path)) != sha:
            raise RuntimeError('Input changed since the exact control: ' + path)
    command = list(control['control_link_command'])
    if command.count(ARCHIVE) != 1 or command.count('-o') != 1:
        raise RuntimeError('Unexpected component archive selection')
    archive_source = build / ARCHIVE
    original_members = archive_members(archive_source)
    member = object_path.name
    if [sha for name, sha in original_members if name == member] != [candidate['original_object_sha256']]:
        raise RuntimeError('Expected the unique original native bridge member')
    output.mkdir(parents=True)
    archive = output / 'libcomponents.a'
    raw = output / raw_name
    report = {'work_package': args.work_package, 'baseline_raw_sha256': BASELINE_RAW_SHA,
        'baseline_link_control': str(args.link_control), 'baseline_link_control_sha256': digest(args.link_control),
        'candidate_object_report': str(args.candidate_object_report), 'candidate_object_sha256': candidate['object_sha256'],
        'changed_archive_member': member, 'link_passed': False, 'inputs_unchanged': False,
        'source_compilation_scope': candidate['header_consumers'], 'hardware_package_promoted': False}
    try:
        shutil.copyfile(archive_source, archive)
        ar = Path(command[0]).with_name('ppu-ar')
        subprocess.run([str(ar), 'rD', str(archive), str(object_path)], check=True)
        expected_members = [(name, candidate['object_sha256'] if name == member else sha)
                            for name, sha in original_members]
        if archive_members(archive) != expected_members:
            raise RuntimeError('Unexpected component archive member change')
        report['candidate_archive_sha256'] = digest(archive)
        report['unchanged_other_member_count'] = len(original_members) - 1
        command[command.index(ARCHIVE)] = str(archive)
        command[command.index('-o') + 1] = str(raw)
        environment = dict(os.environ)
        environment.update(control['sdk_environment'])
        sdk = Path(environment['PS3DEV'])
        environment['PATH'] = str(sdk / 'bin') + ':' + str(sdk / 'ppu/bin') + ':' + os.environ.get('PATH', '')
        report['link_command'] = command
        print('WP1317_CANDIDATE_LINK_BEGIN changed_archive_members=1', flush=True)
        subprocess.run(command, cwd=build, env=environment, check=True)
        report['raw_sha256'] = digest(raw)
        report['raw_bytes'] = raw.stat().st_size
        if report['raw_sha256'] == BASELINE_RAW_SHA:
            raise RuntimeError('Diagnostic executable unexpectedly matches baseline')
        # These contain original-source hashes, which were checked above and
        # again below. They let the existing 39-input finalizer verify this link.
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(args.native_control / name, output / name)
        report['link_passed'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [path for path, sha in watched.items() if digest(Path(path)) != sha]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'relink-identity.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if not report['inputs_unchanged']:
        raise RuntimeError('An authoritative input changed during linking')
    # All original members remain in the original archive and the sole changed
    # member is retained with its report. Do not retain another full archive.
    archive.unlink()
    print('WP1317_CANDIDATE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()
