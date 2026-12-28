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

SOURCE = ART / 'wp1444-traversal-source-v15'
OUT = ART / 'wp1444-traversal-objects-v15'
ENGINE_SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')


def main():
    assert not OUT.exists()
    OUT.mkdir()
    prior = json.loads((ART / 'wp1444-traversal-objects-v14/result.json').read_text())
    base = json.loads((ART / 'wp1436-exterior-heap-nativepack-v1/candidate-identity.json').read_text())
    overrides = base['engine_applied_copies'] | base['retained_root_controls']
    for header in ('platform/ps3/osg/OsgNativeResourceSink.hpp', 'apps/openmw/mwworld/scene.hpp'):
        assert digest(SOURCE / header) == digest(ART / 'wp1444-traversal-source-v2' / header)
    # The private UI buffer implementation does not change any public layout.
    affected = {'components/CMakeFiles/components.dir/home/kevums/.cache/openmw-ps3/repo-link/platform/ps3/osg/OsgNativeResourceSink.cpp.obj'}
    # Read only the dependencies of changed units, avoiding millions of unrelated
    # Path.resolve calls against the retained full build.
    records = {}
    target = None
    for line in subprocess.check_output(['ninja', '-C', str(ENGINE), '-t', 'deps', *sorted(affected)], text=True).splitlines():
        if ': #deps ' in line and not line.startswith('    '):
            target = line.split(': #deps ', 1)[0]
            records[target] = {'valid': '(VALID)' in line, 'paths': set()}
        elif line.startswith('    ') and target is not None:
            p = Path(line.strip())
            records[target]['paths'].add(str((p if p.is_absolute() else ENGINE / p).resolve()))
    assert records.keys() == affected

    units = {u['target']: u for u in prior['units']}
    old_units = {u['target']: u for u in base['units']}
    alias = Path('/home/kevums/.cache/openmw-ps3/repo-link')
    prefixes = [SOURCE] + sorted([p for p in ART.iterdir() if p.name.startswith(
        ('wp1437-ui-qol-source-', 'wp1438-mainmenu-source-', 'wp1439-draw-distance-source-',
         'wp1440-ui-streaming-source-', 'wp1441-ui-refinement-source-', 'wp1442-working-set-source-',
         'wp1443-revisit-source-', 'wp1444-traversal-source-'))]) + [alias, ROOT, ENGINE_SOURCE]
    copied = {}

    def copy_input(path):
        path = Path(os.path.normpath(path))
        if path in copied:
            return copied[path]
        for prefix in prefixes:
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
                copied[path] = destination
                return destination
        copied[path] = None
        return None

    for target in affected:
        if target not in units:
            command = old_units[target]['compile_command'] if target in old_units else rule(ENGINE, target)
            units[target] = dict(target=target, command=command,
                source=command[command.index('-c') + 1])
        for path in records[target]['paths']:
            copy_input(Path(path))
        copy_input(Path(units[target]['source']))
    print('Prepared coherent dependencies:', len(affected), 'rebuilds,', len(units), 'selected units', flush=True)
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
        (OUT / 'partial.json').write_text(json.dumps(dict(complete=False, units=results), indent=2) + '\n')
    report = dict(passed=True, units=results, recompiled_units=len(affected),
        retained_units=len(results)-len(affected), layout_consumers=sorted(affected), rpcs3_run=False)
    (OUT / 'result.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
