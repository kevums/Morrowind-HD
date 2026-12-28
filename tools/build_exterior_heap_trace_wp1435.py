"""Link the placement diagnostic after reproducing the complete retained control ELF."""
import copy
import json
from pathlib import Path
import shutil
import subprocess

from prepare_exterior_heap_wp1435 import ROOT, BASE, BASE_SHA, BULLET, HEADER, OUT as SOURCE, digest
from control_additive_fog_units_wp1319 import ENGINE, sdk_environment
from reproduce_native_link_wp1316 import archive_members

OUT = ROOT/'artifacts/diagnostics/wp1435-exterior-heap-nativepack-v1'
SCRATCH = Path('/home/kevums/.cache/openmw-ps3/wp1435-exterior-heap-link-v1')
COMPILED = ROOT/'artifacts/diagnostics/wp1435-exterior-heap-native-objects-v1/compiler-result.json'


def main():
    assert not OUT.exists() and not SCRATCH.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = checked.get(str(path)) or digest(path)
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    audit_path = ROOT/'reports/renderer/wp1435-exterior-heap-object-audit-v1.json'
    audit = read(audit_path)
    assert audit['native_object_verification_passed'] and audit['original_control_reproduced_exactly']
    for path, value in audit['checked_files_sha256'].items(): watch(path, value)
    compiled = read(COMPILED, audit['compiler_result_sha256'])
    assert compiled['baseline_sha256'] == BASE_SHA
    assert all(compiled[key] for key in ('original_consumers_reproduced', 'all_consumers_compiled',
        'source_restored', 'inputs_unchanged')) and not compiled['changed_inputs']
    previous = {row['target']: row for row in base['units']}
    current = {row['target']: row for row in compiled['units']}
    targets = set(compiled['objects'])
    assert len(targets) == 4 and len(current) == 60 and current.keys() == previous.keys() | targets
    assert all(current[t] == previous[t] for t in current if t not in targets)
    assert all(current[t]['archive'] is not None for t in targets)
    for row in current.values(): watch(row['candidate_object'], row['candidate_sha256'])
    command = list(base['link_command'])
    compiler = watch(command[0]); ar = watch(compiler.with_name('ppu-ar'))
    # Hash direct input files too; reconstructed archives are checked separately.
    archive_paths = {row['path'] for row in base['archives']}
    for argument in command:
        if argument.endswith(('.a', '.obj')) and argument not in archive_paths:
            watch(Path(argument) if Path(argument).is_absolute() else ENGINE/argument)
    manifest = read(compiled['source_manifest'], compiled['source_manifest_sha256'])
    report = copy.deepcopy(base)
    report.update(compiled)
    report.update(parent_identity=str(BASE), parent_identity_sha256=BASE_SHA,
        compiler_result=str(COMPILED), compiler_result_sha256=digest(COMPILED),
        object_audit=str(audit_path), object_audit_sha256=digest(audit_path),
        archives=[], rebuilt_game_objects=4, retained_game_objects=56,
        full_control_relink_performed=False, control_reproduced_exactly=False,
        control_objects_reproduced_exactly=True, runtime_tested=False,
        engine_sources_changed=True, experimental_candidate=True, link_passed=False)
    report.update(probe_allocations=False, heap_credit_divisor=2,
        heap_credit_maximum=4194304, kernel_only_fallback_minimum=4194304,
        discounted_combined_budget_minimum=8388608, pressure_batch=4, update_seconds=0.05, batch_microseconds=3000)
    for key in ('control_result', 'control_result_sha256', 'restored_dependency_sources'):
        report.pop(key, None)
    for row in manifest['files']:
        source = watch(row['candidate'], row['candidate_sha256'])
        group = 'retained_root_controls' if row['group']=='root' else 'engine_applied_copies'
        report[group][row['destination']] = dict(path=str(source), sha256=digest(source))
    helper=watch(manifest['helper'],manifest['helper_sha256'])
    assert digest(ROOT/HEADER)==digest(helper)
    report['retained_root_controls'][str(ROOT/HEADER)]=dict(path=str(helper),sha256=digest(helper))
    bullet_archive=BULLET/'build-ppu/src/BulletCollision/libBulletCollision.a'
    original_archives=list(base['archives'])
    OUT.mkdir(parents=True); SCRATCH.mkdir(parents=True)
    scratch_files = []
    try:
        for old in original_archives:
            origin = watch(old['original'])
            members = archive_members(origin)
            prior = [row for row in previous.values() if row['archive'] == str(origin)]
            selected = [row for row in current.values() if row['archive'] == str(origin)]
            replacements = {Path(row['candidate_object']).name: row for row in selected}
            assert len(replacements) == len(selected)
            for name, row in replacements.items():
                assert members.count((name, row['original_sha256'])) == 1
            archive = SCRATCH/Path(old['path']).name
            assert archive not in scratch_files
            shutil.copyfile(origin, archive); scratch_files.append(archive)
            if prior: subprocess.run([str(ar), 'rD', str(archive)]+[row['candidate_object'] for row in prior], check=True)
            assert digest(archive) == old['sha256'], 'Retained archive did not reproduce'
            assert command.count(old['path']) == 1
            command[command.index(old['path'])] = str(archive)
            report['archives'].append(dict(original=str(origin), path=str(archive),
                member_count=len(members), replaced_members=sorted(replacements),
                baseline_control_reproduced_exactly=True, baseline_control_sha256=old['sha256']))
        control = SCRATCH/'control-raw.elf'; scratch_files.append(control)
        command[command.index('-o')+1] = str(control)
        report['control_link_command'] = list(command)
        print('WP1435_CONTROL_LINK_BEGIN archives_exact=5 parent_units=60 candidate_units=60', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        report['control_sha256'] = digest(control)
        assert report['control_sha256'] == base['raw_sha256'], 'Full retained ELF did not reproduce'
        report.update(full_control_relink_performed=True, control_reproduced_exactly=True)
        for row in report['archives']:
            archive = Path(row['path'])
            changes = [current[t] for t in targets if current[t]['archive'] == row['original']]
            if changes:
                subprocess.run([str(ar), 'rD', str(archive)]+[u['candidate_object'] for u in changes], check=True)
            selected = [u for u in current.values() if u['archive'] == row['original']]
            replacements = {Path(u['candidate_object']).name: u for u in selected}
            assert archive_members(archive) == [(n, replacements[n]['candidate_sha256']
                if n in replacements and h == replacements[n]['original_sha256'] else h)
                for n, h in archive_members(Path(row['original']))]
            row.update(sha256=digest(archive), ordered_members_verified=True,
                changed_members=[Path(u['candidate_object']).name for u in changes])
        raw = OUT/'openmw-wp1435-v1-raw.elf'
        temporary = SCRATCH/raw.name; scratch_files.append(temporary)
        command[command.index('-o')+1] = str(temporary)
        report['executed_link_command'] = list(command)
        print('WP1435_CANDIDATE_LINK_BEGIN rebuilt=4 retained=56 full_control_exact=1', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        shutil.copyfile(temporary, raw); assert digest(raw) == digest(temporary)
        command[command.index('-o')+1] = str(raw); report['link_command'] = command
        nm = watch(compiler.with_name('ppu-nm'))
        symbols = subprocess.check_output([str(nm), '-C', str(raw)], text=True).splitlines()
        for key in ('clear_context', 'save_preview_binding', 'startup_trace', 'reference_cache'):
            suffix = base['shared_'+key+'_symbol'].split(maxsplit=2)[-1]
            found = [s for s in symbols if s.split(maxsplit=2)[-1] == suffix]
            assert len(found) == 1 and found[0].split()[1] != 'U'
            report['shared_'+key+'_symbol'] = found[0]; report['shared_'+key+'_verified'] = True
        assert any(s.endswith(' ff_binkaudio_rdft_decoder') for s in symbols)
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(watch(BASE.parent/name), OUT/name)
        watch(__file__)
    finally:
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        (OUT/'candidate-identity.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    assert report['inputs_unchanged'] and report['link_passed']
    # Keep the candidate and receipts; discard only this verified scratch set.
    for path in scratch_files:
        assert path.resolve().parent == SCRATCH.resolve(); path.unlink()
    SCRATCH.rmdir()
    print('WP1435_LINK_PASS sha256='+report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()
