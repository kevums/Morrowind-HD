"""Host sanitizer regressions and an extracted stationary distance-change gate."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    scene = (args.candidate / 'apps/openmw/mwworld/scene.cpp').read_text()
    start = scene.index('        const float requestedRetirementRadius =')
    gate = scene[start:scene.index('        mPs3ExteriorResidencyElapsed += duration;', start)]
    extracted = args.output / 'stationary-distance-change.cpp'
    extracted.write_text('''#include <platform/ps3/world/ExteriorDrawDistance.hpp>
#include <cassert>
namespace Settings {
struct Camera { float mViewingDistance = 4096.f; };
Camera& camera() { static Camera value; return value; }
}
struct Scene {
float mPs3DistantObjectActivationRadius = 4096.f;
float mPs3DistantObjectRetirementRadius = 4608.f;
bool mPs3ExteriorResidencyPositionInitialized = true;
float mPs3ExteriorResidencyElapsed = -0.45f;
static constexpr float ps3ExteriorResidencyUpdateSeconds = 0.05f;
void update() {
''' + gate + '''}
};
int main() {
Scene scene;
scene.update();
assert(scene.mPs3ExteriorResidencyPositionInitialized);
for (int i = 0; i < 20; ++i) {
    Settings::camera().mViewingDistance = i % 2 ? 4096.f : 2048.f;
    scene.update();
    assert(!scene.mPs3ExteriorResidencyPositionInitialized);
    assert(scene.mPs3ExteriorResidencyElapsed == 0.05f);
    assert(scene.mPs3DistantObjectRetirementRadius == (i % 2 ? 4608.f : 2560.f));
    scene.mPs3ExteriorResidencyPositionInitialized = true;
    scene.mPs3ExteriorResidencyElapsed = -0.45f;
    scene.update();
    assert(scene.mPs3ExteriorResidencyPositionInitialized);
    assert(scene.mPs3ExteriorResidencyElapsed == -0.45f);
}
}
''')
    sources = [ROOT / 'tests/world' / name for name in (
        'test_exterior_draw_distance_wp1439.cpp', 'test_exterior_transition_recovery_wp1430.cpp',
        'test_exterior_heap_budget_wp1433.cpp', 'test_exterior_streaming_wp1434.cpp',
        'test_exterior_streaming_work_wp1435.cpp')] + [extracted]
    results = []
    for source in sources:
        binary = args.output / source.stem
        command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
                   '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I' + str(ROOT),
                   str(source), '-o', str(binary)]
        subprocess.run(command, check=True)
        run = subprocess.run([str(binary)], capture_output=True, text=True)
        (args.output / (source.stem + '.log')).write_text(run.stdout + run.stderr)
        results.append(dict(test=source.name, passed=run.returncode == 0, command=command,
                            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
        print(source.name, 'PASS' if run.returncode == 0 else run.stderr, flush=True)
    passed = all(row['passed'] for row in results)
    (args.output / 'result.json').write_text(json.dumps(dict(passed=passed, tests=results,
        asan_ubsan=True, exact_stationary_distance_gate=True, rpcs3_run=False), indent=2) + '\n')
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
