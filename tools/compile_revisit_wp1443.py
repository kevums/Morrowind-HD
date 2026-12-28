"""Build changed units and every consumer of the native cache's changed layout."""
import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment, recorded_dependencies
from relink_scene_heap_census_wp1313 import rule
from build_working_set_wp1442 import ROOT, ART, digest

SOURCE = ART / 'wp1443-revisit-source-v2'
OUT = ART / 'wp1443-revisit-objects-v2'
ENGINE_SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')


def main():
    assert not OUT.exists()
    OUT.mkdir()
    prior = json.loads((ART / 'wp1442-working-set-objects-v1/result.json').read_text())
    base = json.loads((ART / 'wp1436-exterior-heap-nativepack-v1/candidate-identity.json').read_text())
    overrides = base['engine_applied_copies'] | base['retained_root_controls']
    records = recorded_dependencies(ENGINE)
    affected = {target for target, data in records.items()
        if any(p.endswith('/platform/ps3/osg/OsgNativeResourceSink.hpp') for p in data['paths'])}
    affected |= {'components/CMakeFiles/components.dir/resource/resourcesystem.cpp.obj',
                 'apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/scene.cpp.obj'}
    units = {u['target']: u for u in prior['units']}
    old_units = {u['target']: u for u in base['units']}
    alias = Path('/home/kevums/.cache/openmw-ps3/repo-link')

    def copy_input(path):
        path = Path(os.path.normpath(path))
        for prefix in (SOURCE, ART / 'wp1442-working-set-source-v1', alias, ROOT, ENGINE_SOURCE):
            if path.is_relative_to(prefix):
                relative = path.relative_to(prefix)
                if relative.parts[0] not in ('apps', 'components', 'platform'):
                    return None
                destination = SOURCE / relative
                if not destination.exists():
                    original = (ROOT if relative.parts[0] == 'platform' else ENGINE_SOURCE) / relative
                    row = overrides.get(str(original))
                    src = Path(row['path']) if row else path
                    if row:
                        assert digest(src) == row['sha256']
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, destination)
                return destination
        return None

    for target in affected:
        if target not in units:
            command = old_units[target]['compile_command'] if target in old_units else rule(ENGINE, target)
            units[target] = dict(target=target, command=command,
                source=command[command.index('-c') + 1])
        for path in records[target]['paths']:
            copy_input(Path(path))
        copy_input(Path(units[target]['source']))
    results = []
    for index, (target, unit) in enumerate(units.items()):
        if target not in affected:
            assert digest(unit['source']) == unit['source_sha256']
            assert digest(unit['object']) == unit['object_sha256']
            results.append(unit)
            continue
        source = copy_input(Path(unit['source']))
        assert source is not None
        output = OUT / str(index) / Path(target).name
        output.parent.mkdir()
        command = isolated_compile(unit['command'], output)
        command[command.index('-c') + 1] = str(source)
        command[1:1] = ['-I', str(SOURCE)]
        run = subprocess.run(command, cwd=ENGINE, env=sdk_environment(command),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (output.parent / 'compile.log').write_text(run.stdout)
        print(target, run.returncode, run.stdout[-3000:], flush=True)
        run.check_returncode()
        results.append(dict(target=target, command=command, source=str(source), source_sha256=digest(source),
            object=str(output), object_sha256=digest(output), passed=True))
    report = dict(passed=True, units=results, recompiled_units=len(affected),
        retained_units=len(results)-len(affected), layout_consumers=sorted(affected), rpcs3_run=False)
    (OUT / 'result.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
