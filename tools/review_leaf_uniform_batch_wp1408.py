"""Seal actual-body host checks and prepare the one-unit native build manifest."""
import hashlib
import json
from pathlib import Path
import re
import statistics

from compile_native_world_unit_wp1317 import compiled_dependencies

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def local(path):
        text = str(path)
        if re.match(r'^[A-Za-z]:[\\/]', text):
            text = '/mnt/'+text[0].lower()+'/'+text[3:].replace('\\', '/')
        return Path(text)

    def read(path, expected=None):
        path = local(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or expected == value, str(path)
        checked[str(path)] = value
        return raw

    def digest(path):
        return hashlib.sha256(read(path)).hexdigest()

    source_root = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-source-v3'
    source = json.loads(read(source_root/'source-manifest.json'))
    for path, value in source['checked_files_sha256'].items(): read(path, value)
    name = source['source_file']
    before = read(source_root/'control'/name).decode()
    after = read(source_root/'candidate'/name).decode()
    derived = before
    for row in source['changes']:
        assert derived.count(row['old']) == row['count']
        derived = derived.replace(row['old'], row['new'])
    assert derived == after
    start = before.index('        const osg::Uniform* resolvedUniform(')
    end = before.index('\n        void copyMatrix(', start)
    legacy = before[start:end].replace('resolvedUniform', 'controlResolvedUniform', 1)
    start = after.index('        // A snapshot of uniform selection')
    end = after.index('\n        void copyMatrix(', start)
    header = '#include <array>\n#include <string>\n#include <osg/State>\n#include <osg/StateSet>\n#include <osg/Uniform>\nnamespace ActualBridge {\n'+legacy+after[start:end]+'}\n'
    assert read(source_root/'ActualUniformBatch.hpp') == header.encode()
    assert after.count('const LeafUniformBatch uniformBatch(mState);') == 1
    assert after.count('&uniformBatch)') == 7
    assert after.index('const LeafUniformBatch uniformBatch(mState);') > after.index('particle->prepareParticleGeometry(')
    host = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-host-v3'
    logs = {}
    for stem in ('sanitized', 'benchmark'):
        log = read(host/(stem+'.out')).decode()
        for marker in ('WP1408_HOST_PASS', 'WP1408_DENSE_FALLBACK_PASS known_and_missing=18',
            'WP1408_SEMANTICS cases=73728 mixed_cases=1152 names=18',
            'WP1408_ALLOCATION tables=1000 queries=18000 allocations=0'):
            assert marker in log, marker
        assert log.count('Cannot assign between Uniform types float and int') == 18
        assert not any(s in log for s in ('AddressSanitizer:', 'runtime error:', 'LeakSanitizer:'))
        read(host/stem); read(host/(stem+'.d'))
        for path in compiled_dependencies(host/stem): read(path)
        logs[stem] = log
    timings = []
    for line in logs['benchmark'].splitlines():
        if line.startswith('WP1408_HOST_TIMING '):
            timings.append({k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', line)})
    assert len(timings) == 27
    summary = []
    for depth in (1, 8, 32):
        for extras in (0, 16, 64):
            rows = [r for r in timings if (r['depth'], r['extra_names_per_set']) == (depth, extras)]
            assert sorted(r['repetition'] for r in rows) == [0, 1, 2]
            assert all(r['leaves'] == 2000 for r in rows)
            control = statistics.median(r['control_ns'] for r in rows)
            candidate = statistics.median(r['candidate_ns'] for r in rows)
            summary.append(dict(depth=depth, extra_names_per_set=extras, control_ns=control,
                candidate_ns=candidate, change_percent=(candidate/control-1)*100))
    for name in ('libosgUtil.a', 'libosg.a', 'libOpenThreads.a'):
        read(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib')/name)
    for path in (ROOT/'scripts/check-leaf-uniform-batch-v3-wp1408.sh',
                 ROOT/'tests/renderer/test_leaf_uniform_batch_v3_wp1408.cpp',
                 ROOT/'tools/prepare_leaf_uniform_batch_v3_wp1408.py', Path(__file__)):
        read(path)
    base = ROOT/'artifacts/diagnostics/wp1406-ui-reuse-current-nativepack-v1/candidate-identity.json'
    base_sha = digest(base)
    assert base_sha == 'a7851f442701c94d0b25399cbfc9a4aa470179b291c13a8aee61eeb071742e90'
    plan = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-native-plan-v1'
    assert not plan.exists()
    plan.mkdir()
    manifest = dict(work_package='WP-1408', baseline=str(base), baseline_sha256=base_sha,
        preparer=str(ROOT/'tools/prepare_leaf_uniform_batch_v3_wp1408.py'),
        preparer_sha256=digest(ROOT/'tools/prepare_leaf_uniform_batch_v3_wp1408.py'),
        prepared_source_manifest=str(source_root/'source-manifest.json'),
        prepared_source_manifest_sha256=digest(source_root/'source-manifest.json'),
        files=[dict(relative=source['source_file'], control=str(source_root/'control'/source['source_file']),
            control_sha256=digest(source_root/'control'/source['source_file']),
            candidate=str(source_root/'candidate'/source['source_file']),
            candidate_sha256=digest(source_root/'candidate'/source['source_file']))])
    (plan/'source-manifest.json').write_bytes((json.dumps(manifest, indent=2)+'\n').encode())
    manifest_sha = digest(plan/'source-manifest.json')
    report = ROOT/'reports/renderer/wp1408-uniform-batch-host-review-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1408', actual_resolver_and_batch=True,
        exhaustive_semantics_passed=True, allocation_free=True, asan_ubsan_passed=True,
        leak_detection_enabled=False, wrong_type_messages_expected=18, source_scope_verified=True,
        source_manifest_sha256=manifest_sha, benchmark_rows=timings, benchmark_summary=summary,
        benchmark_scope='Host synthetic lookup stacks; not PS3 timing or an in-game speedup.',
        checked_files_sha256=checked), indent=2)+'\n').encode())
    print('WP1408_HOST_REVIEW_PASS semantic_cases=74880 files='+str(len(checked)))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
