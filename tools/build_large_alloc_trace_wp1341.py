#!/usr/bin/env python3
"""Add a bounded allocation tracer to the unchanged WP1339 game objects."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from plan_first_person_native_build_wp1329 import baseline_and_link
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1339-uniform-query-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '0b9eec6b109db4a8cf815f68cd31ca9681e306e345721a2a273142623b89357a'
WRAPS = ('malloc', '_Znwm', '_Znam', 'calloc', 'realloc', 'memalign')
TRACE = ROOT / 'tests/renderer/native_large_alloc_trace_wp1341.cpp'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-audit', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    if digest(BASELINE) != BASELINE_SHA: raise RuntimeError('WP1339 baseline identity changed')
    baseline = json.loads(BASELINE.read_bytes())
    audit_path = args.baseline_audit.resolve(strict=True)
    audit = json.loads(audit_path.read_bytes())
    if audit['work_package'] != 'WP-1339' or not audit['verification_passed'] \
            or audit['native_evidence'] != str(BASELINE) or audit['protected_originals_unchanged'] != 40:
        raise RuntimeError('Expected a completed WP1339 audit')
    if len(baseline['units']) != 32: raise RuntimeError('Expected 32 controlled game objects')
    host = args.host_root.resolve(strict=True)
    log = (host / 'trace-test.log').read_text()
    if 'WP1341_FORWARDING_AND_TRACE_BOUND_PASS' not in log \
            or log.count('event=begin') != 64 or log.count('event=end') != 63:
        raise RuntimeError('Missing bounded forwarding host evidence')
    _, link, watched = baseline_and_link()
    watched.update(audit['checked_files_sha256'])
    watched.update({str(BASELINE): BASELINE_SHA, str(audit_path): digest(audit_path)})
    for p in (TRACE, Path(__file__).resolve(), ROOT / 'tests/renderer/test_large_alloc_trace_wp1341.cpp',
              ROOT / 'scripts/check-large-alloc-trace-wp1341.sh'):
        watched[str(p)] = digest(p)
    for p in host.iterdir():
        if p.is_file(): watched[str(p)] = digest(p)
    runtime = Path('/home/kevums/.cache/openmw-ps3/wp962-128k-heap-region-runtime-prefix/librt.a')
    watched[str(runtime)] = '5b8759f213fcbc44e18678c56f4e49c014804fe81bd4998a52cf788341520201'
    for a in link['archives']:
        if not a['ordered_member_payloads_match_expected']: raise RuntimeError('Unverified OSG archive')
        watched[a['path']] = a['sha256']
    for u in baseline['units']:
        obj = Path(u['candidate_object'])
        watched[u['original_object']] = u['original_sha256']
        if compiled_dependencies(obj) != set(u['dependency_paths']) \
                or isolated_compile(rule(Path(u['build']), u['target']), obj) != u['compile_command']:
            raise RuntimeError('Retained object dependencies or rule changed')
    verify(watched)
    output.mkdir(parents=True)
    report = dict(work_package='WP-1341', diagnostic_only=True, baseline=str(BASELINE),
        baseline_sha256=BASELINE_SHA, baseline_audit=str(audit_path), baseline_audit_sha256=digest(audit_path),
        trace_source=str(TRACE), trace_source_sha256=digest(TRACE), wrapper_symbols=list(WRAPS),
        reused_baseline_units=32, rebuilt_production_units=0, production_sources_changed=False,
        protected_original_sha256=baseline['protected_original_sha256'],
        archives=[], compile_passed=False, link_passed=False, inputs_unchanged=False,
        source_restored=False, hardware_package_promoted=False)
    scratch = []
    try:
        u = next(u for u in baseline['units'] if u['target'].endswith('/OsgNativeWorldBridge.cpp.obj'))
        build = Path(u['build'])
        obj = output / 'native_large_alloc_trace_wp1341.cpp.obj'
        command = isolated_compile(rule(build, u['target']), obj)
        if command.count('-c') != 1: raise RuntimeError('Unexpected compile rule')
        command[command.index('-c') + 1] = str(TRACE)
        preflight_obj = output / 'dependency-trace.o'
        preflight = isolated_compile(command, preflight_obj)
        preflight[preflight.index('-MD')] = '-M'
        subprocess.run(preflight, cwd=build, env=sdk_environment(preflight), check=True)
        deps = compiled_dependencies(preflight_obj)
        sdk = Path(command[0]).resolve().parents[2]
        for p in deps:
            if p not in watched and not Path(p).is_relative_to(sdk):
                raise RuntimeError('Unexpected diagnostic dependency: ' + p)
            if p not in watched: watched[p] = digest(Path(p))
        verify(watched)
        print('WP1341_NATIVE_COMPILE_BEGIN diagnostic_objects=1 production_rebuilt=0', flush=True)
        subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
        if compiled_dependencies(obj) != deps: raise RuntimeError('Diagnostic dependency closure changed')
        report.update(compile_passed=True, diagnostic_object=str(obj), diagnostic_object_sha256=digest(obj),
            compile_command=command, dependency_paths=sorted(deps),
            generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
        command = list(baseline['link_command'])
        for old in baseline['archives']:
            original = Path(old['original'])
            replacements = [v for v in baseline['units'] if v['archive'] == str(original)]
            members = archive_members(original)
            changed = {Path(v['candidate_object']).name: v for v in replacements}
            if len(changed) != len(replacements): raise RuntimeError('Duplicate archive member')
            for name, v in changed.items():
                if [h for n, h in members if n == name] != [v['original_sha256']]:
                    raise RuntimeError('Original archive member changed')
            archive = output / Path(old['path']).name
            shutil.copyfile(original, archive)
            scratch.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [v['candidate_object'] for v in replacements], check=True)
            if archive_members(archive) != [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in members] \
                    or digest(archive) != old['sha256']:
                raise RuntimeError('Archive did not reproduce WP1339 exactly')
            watched[str(archive)] = old['sha256']
            report['archives'].append(dict(original=str(original), path=str(archive), sha256=old['sha256'],
                ordered_member_payloads_verified=True, unchanged_archive_reproduced_exactly=True))
            replace_link_input(command, Path(old['path']), archive)
        raw = output / 'openmw-wp1341-v1-raw.elf'
        if command.count('-o') != 1: raise RuntimeError('Unexpected link output')
        command[command.index('-o') + 1] = str(raw)
        command[1:1] = [str(obj)] + ['-Wl,--wrap=' + name for name in WRAPS]
        report['link_command'] = command
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        print('WP1341_NATIVE_LINK_BEGIN diagnostic=1 retained=32', flush=True)
        subprocess.run(command, cwd=ENGINE, env=environment, check=True)
        report.update(raw_sha256=digest(raw), raw_bytes=raw.stat().st_size, link_passed=True)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent / name, output / name)
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['source_restored'] = all(digest(Path(p)) == h for p, h in baseline['protected_original_sha256'].items())
        report['watched_input_sha256'] = {p: h for p, h in watched.items() if Path(p) not in scratch}
        (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged'] or not report['source_restored']: raise RuntimeError('Authoritative input changed')
    for archive in scratch:
        if archive.parent != output: raise RuntimeError('Scratch archive escaped output')
        archive.unlink()
    print('WP1341_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()
