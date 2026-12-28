#!/usr/bin/env python3
"""Prepare configured controller movement names and a supported map log format."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1365-global-map-deferred-nativepack-v1/candidate-identity.json'
BASE_SHA = 'e3c38feed39433ff50509c73d72b47d34539370bc4b2bb33df91dfe5e41a2109'


def replace(text, old, new):
    assert text.count(old) == 1, old[:120]
    return text.replace(old, new)


def bindings(text):
    text = replace(text, '#include "actions.hpp"', '''#include "actions.hpp"
#if defined(__PSL1GHT__)
#include <platform/ps3/input/ControllerMovementBindingName.hpp>
#endif''')
    start = text.index('    std::string BindingsManager::getActionControllerBindingName(int action)')
    end = text.index('    const std::initializer_list<int>& BindingsManager::getActionKeySorting()', start)
    body = text[start:end]
    body = replace(body, '    {\n', '''    {
        const auto unboundName = [&]() -> std::string {
#if defined(__PSL1GHT__)
            int combined;
            bool positive;
            switch (action)
            {
                case A_MoveForward: combined = A_MoveForwardBackward; positive = false; break;
                case A_MoveBackward: combined = A_MoveForwardBackward; positive = true; break;
                case A_MoveLeft: combined = A_MoveLeftRight; positive = false; break;
                case A_MoveRight: combined = A_MoveLeftRight; positive = true; break;
                default: return "#{Interface:None}";
            }
            return OpenMWPS3::Input::controllerMovementBindingName(*mInputBinder, sFakeDeviceId, combined, positive);
#else
            return "#{Interface:None}";
#endif
        };
''')
    # The two original early/terminal fallbacks use the configured combined axis.
    # All explicit axis/button lookups between them are retained byte for byte.
    old = text[start:end]
    assert old.count('return "#{Interface:None}";') == 2
    tail = body.index('        if (mInputBinder->getChannel(action)')
    body = body[:tail] + body[tail:].replace('return "#{Interface:None}";', 'return unboundName();')
    return text[:start] + body + text[end:]


def global_map(text):
    text = replace(text, '"expired=%u stale=%u failed=%u invalid=%u pending=%zu\\n",',
        '"expired=%u stale=%u failed=%u invalid=%u pending=%u\\n",')
    return replace(text, 'result.published, result.expired, result.stale, result.failed, result.invalid, queue.pending());',
        'result.published, result.expired, result.stale, result.failed, result.invalid,\n                        static_cast<unsigned>(queue.pending()));')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    row = base['engine_applied_copies'][str(ENGINE/'apps/openmw/mwrender/globalmap.cpp')]
    global_source = Path(row['path']); assert sha(global_source) == row['sha256']
    out = args.output_root.resolve(); assert not out.exists(); out.mkdir(parents=True)
    files = []
    for relative, original, transform in (
        ('apps/openmw/mwinput/bindingsmanager.cpp', ENGINE/'apps/openmw/mwinput/bindingsmanager.cpp', bindings),
        ('apps/openmw/mwrender/globalmap.cpp', global_source, global_map)):
        control = out/'control'/relative; candidate = out/'candidate'/relative
        for p in (control, candidate): p.parent.mkdir(parents=True, exist_ok=True)
        control.write_bytes(original.read_bytes()); candidate.write_text(transform(control.read_text()), encoding='utf8')
        files.append(dict(relative=relative, original=str(original), original_sha256=sha(original),
            control=str(control), control_sha256=sha(control), candidate=str(candidate), candidate_sha256=sha(candidate)))
    helper = ROOT/'platform/ps3/input/ControllerMovementBindingName.hpp'
    dest = out/'candidate/platform/ps3/input'/helper.name; dest.parent.mkdir(parents=True); dest.write_bytes(helper.read_bytes())
    report = dict(work_package='WP-1366', baseline=str(BASE), baseline_sha256=BASE_SHA, files=files,
        helpers={str(helper): dict(candidate=str(dest), sha256=sha(dest))},
        native_built=False, runtime_tested=False, production_baseline_promoted=False,
        preparer=str(Path(__file__).resolve()), preparer_sha256=sha(Path(__file__)))
    (out/'source-manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    print('WP1366_SOURCE_PREPARED files=2 helpers=1')


if __name__ == '__main__': main()
