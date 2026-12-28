"""Read retained native units and all recorded save-preview header consumers."""
import json
import subprocess
from pathlib import Path

from control_additive_fog_units_wp1319 import ENGINE, RSX

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1388-scene-clear-nativepack-v1/candidate-identity.json'
BASE_SHA = '4605fbdc59bb834e79f835cf815e5f088e2a3d3b6f5566389de9dec69ea63f28'
HEADER = ROOT/'platform/ps3/rsx/RsxRenderDevice.hpp'
ENGINE_TARGETS = ['apps/openmw/CMakeFiles/openmw-lib.dir/'+name+'.cpp.obj' for name in
    ('mwrender/screenshotmanager','mwgui/savegamedialog','mwstate/statemanagerimp')]


def selected_dependencies(build):
    # Read the full table to find consumers, but resolve only selected closures.
    # Resolving every SDK header in every translation unit is expensive on /mnt.
    records, target = {}, None
    output = subprocess.check_output(['ninja','-C',str(build),'-t','deps'],text=True)
    for line in output.splitlines():
        if ': #deps ' in line and not line.startswith('    '):
            target = line.split(': #deps ',1)[0]
            records[target] = dict(valid='(VALID)' in line,paths=[])
        elif line.startswith('    ') and target is not None:
            records[target]['paths'].append(line.strip())
    selected = {}
    for target,row in records.items():
        possible = [p for p in row['paths'] if p.endswith('/RsxRenderDevice.hpp')]
        consumer = any((Path(p) if Path(p).is_absolute() else build/p).resolve()==HEADER for p in possible)
        if consumer or (build==ENGINE and target in ENGINE_TARGETS):
            selected[target] = dict(valid=row['valid'],paths={
                str((Path(p) if Path(p).is_absolute() else build/p).resolve()) for p in row['paths']})
    return selected


def inspect():
    base = json.loads(BASE.read_bytes())
    records = {str(build):selected_dependencies(build) for build in (ENGINE,RSX)}
    consumers = []
    for build, rows in records.items():
        for target,row in rows.items():
            if str(HEADER) in row['paths']:
                consumers.append(dict(build=build,target=target,valid=row['valid'],
                    retained_unit=any(u['build']==build and u['target']==target for u in base['units'])))
    return base, records, consumers


if __name__ == '__main__':
    base,records,consumers=inspect()
    print(json.dumps(dict(header_consumers=consumers,engine_targets=[
        dict(target=t,valid=records[str(ENGINE)][t]['valid'],
             dependency_count=len(records[str(ENGINE)][t]['paths']),
             retained_unit=any(u['target']==t for u in base['units'])) for t in ENGINE_TARGETS]),indent=2))
