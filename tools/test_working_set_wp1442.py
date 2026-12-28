"""Sanitizer checks, including the actual engine's stationary retirement gate."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1442-working-set-host-v1'


def main():
    OUT.mkdir(exist_ok=False)
    old = (ART / 'wp1441-ui-refinement-source-v1/apps/openmw/mwworld/scene.cpp').read_text()
    new = (ART / 'wp1442-working-set-source-v1/apps/openmw/mwworld/scene.cpp').read_text()
    def gate(text):
        a = text.index('                if (!wideSeydaNeenSettling && !stationaryLocalSettling')
        b = text.index('\n                {', a)
        return text[a:b] + ' return true;\nreturn false;\n'
    extracted = OUT / 'stationary-retirement.cpp'
    extracted.write_text('''#include <cassert>
bool legacy(bool retirementPending) {
 (void)retirementPending;
 bool wideSeydaNeenSettling=false, stationaryLocalSettling=false;
 bool cameraViewRebalance=false, stationaryNearOnly=false, stationaryLocalCandidate=false;
''' + gate(old) + '''}
bool corrected(bool retirementPending) {
 bool wideSeydaNeenSettling=false, stationaryLocalSettling=false;
 bool cameraViewRebalance=false, stationaryNearOnly=false, stationaryLocalCandidate=false;
''' + gate(new) + '''}
int main() {
 assert(legacy(true)); // Previously skips retirement when there is nothing to load.
 assert(!corrected(true));
 assert(corrected(false)); // Still idle when neither removal nor loading is needed.
}
''')
    sources = [ROOT / 'tests/world' / n for n in (
        'test_exterior_working_set_wp1442.cpp', 'test_exterior_draw_distance_wp1439.cpp',
        'test_exterior_heap_budget_wp1433.cpp', 'test_exterior_streaming_wp1434.cpp',
        'test_exterior_streaming_work_wp1435.cpp', 'test_exterior_transition_recovery_wp1430.cpp')]
    sources.append(extracted)
    results = []
    for source in sources:
        exe = OUT / source.stem
        command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I' + str(ROOT),
            str(source), '-o', str(exe)]
        subprocess.run(command, check=True)
        run = subprocess.run([str(exe)], capture_output=True, text=True)
        (OUT / (source.stem + '.log')).write_text(run.stdout + run.stderr)
        results.append(dict(test=source.name, passed=run.returncode == 0,
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), command=command))
        print(source.name, run.returncode, run.stderr, flush=True)
    header = ROOT / 'platform/ps3/world/ExteriorWorkingSet.hpp'
    report = dict(passed=all(r['passed'] for r in results), asan_ubsan=True,
        header_sha256=hashlib.sha256(header.read_bytes()).hexdigest(), tests=results,
        extracted_engine_gate=True, hardware_tested=False, rpcs3_tested=False)
    (OUT / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    assert report['passed']


if __name__ == '__main__':
    main()
