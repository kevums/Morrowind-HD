#!/usr/bin/env python3
"""Discover every native consumer before rebuilding the first-person callback overlay."""
import argparse
import copy
import json
import subprocess
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, PROBES
from verify_restoration_manifest_wp1316 import digest

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASELINE = ROOT / 'artifacts/diagnostics/wp1325-color-mask-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '91214214f807b18837d0f7ccb7cba8e5b9fc0d59df67d1ed5e1b4f8378504fd8'
ENGINE_FILES = tuple('apps/openmw/mwrender/' + x for x in ('transparentpass.hpp', 'transparentpass.cpp', 'npcanimation.cpp'))
CHANGED = {
    'platform/ps3/osg/' + n for n in ('OsgRenderLeafBridge.hpp', 'OsgRenderLeafBridge.cpp',
        'OsgNativeWorldBridge.cpp', 'OsgLiveCullCapture.cpp')
} | {'platform/ps3/rsx/' + n for n in ('RsxRenderDevice.cpp', 'RsxRenderDevice.hpp',
                                      'RsxNativeWorldBackend.cpp', 'RsxNativeWorldBackend.hpp')}
ADDED = {'platform/ps3/renderer/NativeFirstPersonTargets.hpp',
         'platform/ps3/osg/OsgFirstPersonCallback.hpp', 'platform/ps3/osg/OsgFirstPersonStage.hpp'}
PATCHES = ['wp1315-ps3-transparent-single-traversal.patch', 'wp1329-ps3-first-person-callbacks.patch']


def baseline_and_link():
    if digest(BASELINE) != BASELINE_SHA:
        raise RuntimeError('WP1325 baseline identity changed')
    baseline = json.loads(BASELINE.read_bytes())
    if digest(BASELINE.parent / 'openmw-wp1325-v1-raw.elf') != baseline['raw_sha256']:
        raise RuntimeError('WP1325 raw executable changed')
    watched = {str(BASELINE): BASELINE_SHA, str(BASELINE.parent / 'openmw-wp1325-v1-raw.elf'): baseline['raw_sha256']}
    current = baseline
    while 'control' not in current:
        p = Path(current['baseline'])
        watched[str(p)] = current['baseline_sha256']
        if digest(p) != watched[str(p)]: raise RuntimeError('Baseline chain changed')
        current = json.loads(p.read_bytes())
    p = Path(current['control'])
    watched[str(p)] = current['control_sha256']
    if digest(p) != watched[str(p)]: raise RuntimeError('Original object control changed')
    control = json.loads(p.read_bytes())
    p = Path(control['link_control'])
    watched[str(p)] = control['link_control_sha256']
    if digest(p) != watched[str(p)]: raise RuntimeError('Original link control changed')
    link = json.loads(p.read_bytes())
    watched.update(control['watched_input_sha256'])
    return baseline, link, watched


def recorded_dependencies(build):
    # Ninja repeats the same headers across hundreds of engine objects. Resolve
    # each distinct spelling once; DrvFS symlink resolution is relatively slow.
    result, resolved, target = {}, {}, None
    with subprocess.Popen(['ninja', '-C', str(build), '-t', 'deps'], text=True, stdout=subprocess.PIPE) as process:
        for line in process.stdout:
            if ': #deps ' in line and not line.startswith('    '):
                target = line.split(': #deps ', 1)[0]
                result[target] = {'valid': '(VALID)' in line, 'paths': set()}
            elif line.startswith('    ') and target is not None:
                name = line.strip()
                if name not in resolved:
                    p = Path(name)
                    resolved[name] = str((p if p.is_absolute() else build / p).resolve())
                result[target]['paths'].add(resolved[name])
        if process.wait() != 0: raise RuntimeError('Could not inspect original native dependencies')
    return result


def select_units(baseline):
    units = {(u['build'], u['target']): copy.deepcopy(u) for u in baseline['units']}
    changed = {str((ROOT / p).resolve()) for p in CHANGED}
    changed.update(str(SOURCE / p) for p in ENGINE_FILES)
    selected, excluded = set(), []
    for build in (ENGINE, RSX):
        for target, data in recorded_dependencies(build).items():
            if not changed.intersection(data['paths']): continue
            if not data['valid']: raise RuntimeError('Stale recorded native dependencies: ' + target)
            if build == RSX and target in PROBES:
                excluded.append(target)
                continue
            if build == RSX and target.startswith('platform/ps3/rsx/CMakeFiles/openmw_ps3_rsx_runtime.dir/'):
                archive = build / 'platform/ps3/rsx/libopenmw_ps3_rsx_runtime.a'
            elif build == ENGINE and target.startswith('components/CMakeFiles/components.dir/'):
                archive = build / 'components/libcomponents.a'
            elif build == ENGINE and target.startswith('apps/openmw/CMakeFiles/openmw.dir/'):
                archive = None
            elif build == ENGINE and target.startswith('apps/openmw/CMakeFiles/openmw-lib.dir/'):
                archive = build / 'apps/openmw/libopenmw-lib.a'
            else:
                raise RuntimeError('Review unexpected consumer: ' + str(build / target))
            key = (str(build), target)
            selected.add(key)
            if key not in units:
                obj = build / target
                units[key] = dict(build=str(build), target=target, archive=str(archive) if archive else None,
                    original_object=str(obj), original_sha256=digest(obj),
                    dependency_paths=sorted(data['paths']))
    for key, u in units.items():
        if changed.intersection(u['dependency_paths']): selected.add(key)
    return list(units.values()), selected, excluded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    baseline, link, watched = baseline_and_link()
    units, selected, excluded = select_units(baseline)
    output = args.output_root.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = dict(work_package='WP-1329', baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        units=units, selected_consumers=sorted(':'.join(k) for k in selected), excluded_probe_targets=excluded,
        all_consumers_compiled=False, link_passed=False, hardware_package_promoted=False,
        prerequisite='Reconstruct retained production engine source overlays and reproduce original selected engine objects before candidate compilation.')
    (output / 'native-build-plan.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1329_NATIVE_PLAN selected=' + str(len(selected)) + ' total=' + str(len(units)), flush=True)


if __name__ == '__main__':
    main()
