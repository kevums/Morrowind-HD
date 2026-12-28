#!/usr/bin/env python3
"""Link cell-load diagnostics while retaining the shipped WP1400 image."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, sdk_environment
from prepare_startup_ref_cache_wp1413 import BASE, BASE_SHA, SOURCE, TARGETS
from prepare_map_save_memory_wp1395 import ROOT, digest
from check_map_save_memory_wp1395 import local_path
from reproduce_native_link_wp1316 import archive_members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler-result', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scratch', type=Path, required=True)
    args = parser.parse_args()
    out, scratch = args.output.resolve(), args.scratch.resolve()
    assert not out.exists() and not scratch.exists() and out != scratch
    checked = {}

    def watch(p, expected=None):
        p = local_path(str(p)).resolve(strict=True)
        h = checked.get(str(p)) or digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h
        return p

    def read(p, expected=None):
        return json.loads(watch(p, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    compiled = read(args.compiler_result)
    assert compiled['work_package'] == 'WP-1413' and compiled['baseline_sha256'] == BASE_SHA
    assert all(compiled[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled',
                                    'source_restored', 'inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    for p, h in compiled['watched_input_sha256'].items(): watch(p, h)
    for p, h in compiled['protected_original_sha256'].items(): watch(p, h)
    current = {u['target']: u for u in compiled['units']}
    previous = {u['target']: u for u in base['units']}
    targets = set(compiled['objects'])
    assert len(targets) == 3 and len(current) == 48 and len(previous) == 46
    assert set(current)-set(previous) == set(TARGETS[1:]) and set(previous) < set(current)
    assert targets == set(TARGETS)
    assert all(current[t] == previous[t] for t in current if t not in targets)
    for u in current.values():
        obj = watch(u['candidate_object'], u['candidate_sha256'])
        watch(str(obj)+'.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
        if u['target'] in targets:
            pair = compiled['objects'][u['target']]
            control_hash = previous[u['target']]['candidate_sha256'] if u['target'] in previous else u['original_sha256']
            watch(pair['control']['object'], control_hash)
            assert pair['candidate']['sha256'] == u['candidate_sha256']
    version_path = ROOT/'artifacts/diagnostics/wp1396-map-restore-png14-host-v4/result.json'
    version = read(version_path)
    assert version['version_compatibility_passed'] and version['asan_ubsan']
    assert version['png_error_copy_bound_fixed'] and version['source_headers_match_ps3']
    for p,h in version['checked_files_sha256'].items(): watch(p,h)
    codec = read(version['native_codec_result'], version['native_codec_result_sha256'])
    assert all(codec[k] for k in ('control_reproduced','candidate_compiled','archive_verified','inputs_unchanged'))
    assert not codec['changed_inputs'] and not codec['source_modified_in_place']
    for p,h in codec['checked_files_sha256'].items(): watch(p,h)
    codec_archive = watch(codec['candidate_archive'], codec['candidate_archive_sha256'])
    watch(codec['original_link_path'], codec['original_archive_sha256'])
    watch(__file__)
    report = copy.deepcopy(compiled)
    report.update(diagnostic_only=True, experimental_candidate=True,
        compiler_result=str(args.compiler_result.resolve()), compiler_result_sha256=digest(args.compiler_result),
        archives=[], shared_clear_context_verified=False, runtime_tested=False)
    for key in ('source_identity', 'source_identity_sha256', 'engine_applied_copies',
                'retained_ui_header_manifest', 'retained_ui_header_manifest_sha256', 'sdl_archive',
                'sdl_archive_sha256', 'sdl_replaced_members', 'sdl_retained_members',
                'controller_reconnect_retained', 'retained_root_controls'):
        report[key] = copy.deepcopy(base[key])
    manifest = read(compiled['source_manifest'], compiled['source_manifest_sha256'])
    for row in manifest['files']:
        source = watch(row['candidate'], row['candidate_sha256'])
        is_engine = row['relative'].startswith(('apps/','components/'))
        destination = str((SOURCE if is_engine else ROOT)/row['relative'])
        report['engine_applied_copies' if is_engine else 'retained_root_controls'][destination] = dict(
            path=str(source), sha256=digest(source))
    helper=watch(manifest['retained_helper'],manifest['helper_sha256'])
    report['retained_root_controls'][manifest['helper']]=dict(path=str(helper),sha256=digest(helper))
    report.update(png14_host_result=str(version_path), png14_host_result_sha256=digest(version_path),
        png_codec_result=version['native_codec_result'], png_codec_result_sha256=version['native_codec_result_sha256'],
        png_archive=str(codec_archive), png_archive_sha256=digest(codec_archive),
        png_original_link_path=codec['original_link_path'], png_error_copy_bound_fixed=True)
    out.mkdir(parents=True)
    scratch.mkdir(parents=True)
    scratch_files = []
    try:
        command = list(base['link_command'])
        assert str(codec_archive) in command and codec['original_link_path'] not in command
        assert base['png_archive_sha256'] == digest(codec_archive)
        for t in targets:
            if current[t]['archive'] is None:
                replace_link_input(command, Path(previous[t]['candidate_object']), Path(current[t]['candidate_object']))
        ar = watch(Path(command[0]).with_name('ppu-ar'))
        for old in base['archives']:
            origin = watch(old['original'])
            members = archive_members(origin)
            prior_units = [u for u in previous.values() if u['archive'] == str(origin)]
            units = [u for u in current.values() if u['archive'] == str(origin)]
            replacements = {Path(u['candidate_object']).name: u for u in units}
            assert len(replacements) == len(units)
            for name, u in replacements.items():
                assert members.count((name,u['original_sha256']))==1
                assert next(h for n,h in members if n==name)==u['original_sha256'], 'Replacement must target the first matching archive member'
            archive = scratch/Path(old['path']).name
            shutil.copyfile(origin, archive)
            scratch_files.append(archive)
            subprocess.run([str(ar), 'rD', str(archive)]+[u['candidate_object'] for u in prior_units], check=True)
            assert digest(archive) == old['sha256']
            changed = [u for u in units if u['target'] in targets]
            if changed:
                subprocess.run([str(ar), 'rD', str(archive)]+[u['candidate_object'] for u in changed], check=True)
            assert archive_members(archive) == [(n, replacements[n]['candidate_sha256'] if n in replacements and h==replacements[n]['original_sha256'] else h)
                                                for n, h in members]
            report['archives'].append(dict(original=str(origin), path=str(archive), sha256=digest(archive),
                member_count=len(members), ordered_members_verified=True, replaced_members=sorted(replacements),
                control_reproduced_exactly=True, control_sha256=old['sha256'], baseline_reproduced_exactly=not changed))
            replace_link_input(command, Path(old['path']), archive)
        raw = out/'openmw-wp1413-v1-raw.elf'
        command[command.index('-o')+1] = str(raw)
        report['link_command'] = command
        watch(command[0])
        for p, h in checked.items(): assert digest(p) == h, p
        print('WP1413_LINK_BEGIN rebuilt=3 retained=45 archive_controls_exact=3', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        nm = watch(Path(command[0]).with_name('ppu-nm'))
        symbols = subprocess.check_output([str(nm), '-C', str(raw)], text=True).splitlines()
        suffix = 'OpenMWPS3::Renderer::mainSceneClearContext()::context'
        found = [s for s in symbols if s.endswith(suffix)]
        assert len(found) == 1 and found[0].split()[1] != 'U', found
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size,
                      shared_clear_context_verified=True, shared_clear_context_symbol=found[0])
        preview = [s for s in symbols if s.endswith('OpenMWPS3::Renderer::nativeSavePreviewBinding()::binding')]
        assert len(preview) == 1 and preview[0].split()[1] != 'U', preview
        report.update(shared_save_preview_binding_verified=True, shared_save_preview_binding_symbol=preview[0])
        startup = [s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::Diagnostic::startupScriptTrace()::trace']
        assert len(startup)==1 and startup[0].split()[1]!='U', startup
        report.update(shared_startup_trace_verified=True, shared_startup_trace_symbol=startup[0])
        cache = [s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::World::startupReferenceCache()::cache']
        assert len(cache)==1 and cache[0].split()[1]!='U', cache
        report.update(shared_reference_cache_verified=True,shared_reference_cache_symbol=cache[0])
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASE.parent/name, out/name)
    finally:
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        (out/'candidate-identity.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    assert report['inputs_unchanged']
    for p in scratch_files:
        assert p.parent == scratch
        p.unlink()
    scratch.rmdir()
    print('WP1413_LINK_PASS sha256='+report['raw_sha256'], flush=True)


if __name__ == '__main__': main()
