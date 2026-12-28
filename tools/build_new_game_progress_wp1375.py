#!/usr/bin/env python3
"""Link four audited New Game units into the retained v2.44 image."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from control_additive_fog_units_wp1319 import ENGINE, sdk_environment
from control_new_game_units_wp1375 import BASE, BASE_SHA, ROOT, SOURCE, digest
from reproduce_native_link_wp1316 import archive_members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler-result', type=Path, required=True)
    parser.add_argument('--object-audit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scratch', type=Path, required=True)
    args = parser.parse_args()
    out, scratch = args.output.resolve(), args.scratch.resolve()
    assert not out.exists() and not scratch.exists() and out != scratch
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = checked.get(str(path)) or digest(path)
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    baseline = read(BASE, BASE_SHA)
    prior_audit = read(ROOT/'reports/renderer/wp1374-first-frame-native-audit-v1.json')
    assert prior_audit['verification_passed'] and prior_audit['native_identity_sha256'] == BASE_SHA
    for p, h in prior_audit['checked_files_sha256'].items(): watch(p, h)
    compiled = read(args.compiler_result)
    audit = read(args.object_audit)
    assert audit['verification_passed'] and audit['compiler_result_sha256'] == digest(args.compiler_result)
    for p, h in audit['checked_files_sha256'].items(): watch(p, h)
    assert compiled['work_package'] == 'WP-1375' and compiled['baseline_sha256'] == BASE_SHA
    assert all(compiled[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled', 'source_restored', 'inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    current = {u['target']: u for u in compiled['units']}
    previous = {u['target']: u for u in baseline['units']}
    changed = set(compiled['objects'])
    assert len(changed) == 4 and len(current) == 41 and len(set(current)-changed) == 37
    assert all(current[t] == previous[t] for t in set(current)-changed)
    assert all(current[t]['archive'] == str(ENGINE/'apps/openmw/libopenmw-lib.a') for t in changed)
    for unit in current.values():
        watch(unit['candidate_object'], unit['candidate_sha256'])
        watch(unit['candidate_object']+'.d', unit['generated_dependencies_sha256'])
    manifest = read(compiled['source_manifest'], compiled['source_manifest_sha256'])
    previous_manifest = read(baseline['source_manifest'], baseline['source_manifest_sha256'])
    report = copy.deepcopy(compiled)
    report.update(diagnostic_only=True, compiler_result=str(args.compiler_result.resolve()),
        compiler_result_sha256=digest(args.compiler_result), object_audit=str(args.object_audit.resolve()),
        object_audit_sha256=digest(args.object_audit), archives=[], production_baseline_promoted=False)
    for key in ('source_identity','source_identity_sha256','engine_applied_copies',
        'retained_ui_header_manifest','retained_ui_header_manifest_sha256','sdl_archive',
        'sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained',
        'retained_root_controls'):
        report[key] = copy.deepcopy(baseline[key])
    for row in previous_manifest['files']:
        assert row['relative'].startswith('platform/')
        watch(row['candidate'], row['candidate_sha256'])
        report['retained_root_controls'][str((ROOT/row['relative']).resolve())] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    for row in manifest['files']:
        assert row['relative'].startswith('apps/openmw/')
        watch(row['candidate'], row['candidate_sha256'])
        report['engine_applied_copies'][str(SOURCE/row['relative'])] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    watch(__file__)
    out.mkdir(parents=True); scratch.mkdir(parents=True)
    scratch_files = []
    try:
        command = list(baseline['link_command'])
        ar = watch(Path(command[0]).with_name('ppu-ar'))
        for old in baseline['archives']:
            origin = watch(old['original'])
            members = archive_members(origin)
            base_units = [u for u in previous.values() if u['archive'] == str(origin)]
            units = [u for u in current.values() if u['archive'] == str(origin)]
            replacements = {Path(u['candidate_object']).name: u for u in units}
            assert len(replacements) == len(units)
            for name, unit in replacements.items():
                assert [h for n, h in members if n == name] == [unit['original_sha256']]
            archive = scratch/Path(old['path']).name
            shutil.copyfile(origin, archive); scratch_files.append(archive)
            subprocess.run([str(ar), 'rD', str(archive)]+[u['candidate_object'] for u in base_units], check=True)
            assert digest(archive) == old['sha256']
            selected = [u for u in units if u['target'] in changed]
            if selected:
                subprocess.run([str(ar), 'rD', str(archive)]+[u['candidate_object'] for u in selected], check=True)
            assert archive_members(archive) == [(n, replacements[n]['candidate_sha256'] if n in replacements else h) for n, h in members]
            report['archives'].append(dict(original=str(origin), path=str(archive), sha256=digest(archive),
                member_count=len(members), ordered_members_verified=True, replaced_members=sorted(replacements),
                control_reproduced_exactly=True, control_sha256=old['sha256'], baseline_reproduced_exactly=not selected))
            replace_link_input(command, Path(old['path']), archive)
        raw = out/'openmw-wp1375-v1-raw.elf'
        command[command.index('-o')+1] = str(raw)
        watch(command[0])
        report['link_command'] = command
        for p, h in checked.items(): assert digest(p) == h, p
        print('WP1375_LINK_BEGIN rebuilt=4 retained=37 archives_control_exact=3', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        nm = watch(Path(command[0]).with_name('ppu-nm'))
        symbols = subprocess.check_output([str(nm), '-C', str(raw)], text=True).splitlines()
        shared = {}
        for name in ('records', 'traceOpened'):
            suffix = 'OpenMWPS3::Diagnostic::newGameProgress(char const*)::'+name
            matches = [line for line in symbols if line.endswith(suffix)]
            assert len(matches) == 1 and matches[0].split()[1] != 'U', matches
            shared[name] = matches[0]
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size, shared_trace_symbols=shared)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASE.parent/name, out/name)
    finally:
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        (out/'candidate-identity.json').write_text(json.dumps(report, indent=2)+'\n')
    assert report['inputs_unchanged']
    for path in scratch_files:
        assert path.parent == scratch
        path.unlink()
    scratch.rmdir()
    print('WP1375_LINK_PASS sha256='+report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()
