"""Bracket the hardware gap after first-interior completion, using the retained writer."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-nativepack-v2/candidate-identity.json'
BASE_SHA = '28d9094ad395ed3279220377922ef98a6e9923bc420c24e9ba0434d48e0274aa'
AUDIT = ROOT/'reports/renderer/wp1422-save-preview-budget-link-audit-v2.json'
AUDIT_SHA = '8c862f4d44faa818feedda01607115b2ffc4722fc136e362c14ba46002290d7d'
OUT = ROOT/'artifacts/diagnostics/wp1425-player-placement-source-v1'
RELATIVE = 'apps/openmw/mwworld/worldimp.cpp'

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

PREFIX = '''#if defined(__PSL1GHT__)
#include <optional>
#define PS3_PLACEMENT_SPAN(variable, phase, enabled) \\
    std::optional<OpenMWPS3::Diagnostic::StartupScriptTrace::Span> variable; \\
    if (OpenMWPS3::Diagnostic::startupScriptTrace().active() && (enabled)) \\
        variable.emplace(OpenMWPS3::Diagnostic::startupScriptTrace(), phase, "player_placement");
#define PS3_PLACEMENT_DONE(variable) if (variable) variable->finish();
#else
#define PS3_PLACEMENT_SPAN(variable, phase, enabled)
#define PS3_PLACEMENT_DONE(variable)
#endif

'''

def transform(text):
    changes = []
    def function(signature, edit):
        nonlocal text
        start = text.index(signature)
        end = text.index('\n    }\n', start) + len('\n    }')
        before = text[start:end]
        after = edit(before)
        # Every original operation and control-flow line must survive in order.
        restored = '\n'.join(line for line in after.split('\n')
            if not line.lstrip().startswith(('PS3_PLACEMENT_SPAN(', 'PS3_PLACEMENT_DONE(')))
        assert restored == before, signature
        changes.append(signature.strip())
        text = text[:start] + after + text[end:]
    def replace(s, a, b):
        assert s.count(a) == 1, (a, s.count(a))
        return s.replace(a, b)
    def bracket(s, operation, name, phase, enabled='ptr == getPlayerPtr()'):
        indent = operation[:len(operation)-len(operation.lstrip())]
        return replace(s, operation, indent+f'PS3_PLACEMENT_SPAN({name}, "{phase}", {enabled})\n'
            + operation+'\n'+indent+f'PS3_PLACEMENT_DONE({name})')
    def scope(s, name, phase, enabled):
        s = replace(s, '\n    {\n', '\n    {\n'+f'        PS3_PLACEMENT_SPAN({name}, "{phase}", {enabled})\n')
        return s
    def interior(s):
        s = scope(s, 'ps3Interior', 'world_interior', 'true')
        s = bracket(s, '        mWorldScene->changeToInteriorCell(cellName, position, adjustPlayerPos, changeEvent);',
            'ps3Scene', 'scene_interior', 'true')
        s = bracket(s, '        addContainerScripts(getPlayerPtr(), getPlayerPtr().getCell());',
            'ps3Container', 'interior_container_scripts', 'true')
        return s[:-6] + '\n        PS3_PLACEMENT_DONE(ps3Interior)' + s[-6:]
    function('    void World::changeToInteriorCell(', interior)
    def move(s):
        s = scope(s, 'ps3Move', 'world_move', 'ptr == getPlayerPtr()')
        for operation,name,phase in [
            ('                addContainerScripts(getPlayerPtr(), newCell);','ps3MoveScripts','move_container_scripts'),
            ('            MWBase::Environment::get().getWindowManager()->updateConsoleObjectPtr(ptr, newPtr);','ps3Console','move_console_ptr'),
            ('            MWBase::Environment::get().getScriptManager()->getGlobalScripts().updatePtrs(ptr, newPtr);','ps3Globals','move_global_ptrs'),
            ('            mRendering->moveObject(newPtr, position);','ps3Render','move_rendering'),
            ('                mPhysics->updatePosition(newPtr);','ps3Physics','move_physics')]:
            s = bracket(s,operation,name,phase)
        # Bracket the complete if/else; no insertion between an unbraced if and its body.
        s = replace(s, '        if (isPlayer)\n            mWorldScene->playerMoved(position);',
            '        PS3_PLACEMENT_SPAN(ps3Moved, "player_moved", isPlayer)\n        if (isPlayer)\n            mWorldScene->playerMoved(position);')
        s = replace(s, '        return newPtr;', '        PS3_PLACEMENT_DONE(ps3Moved)\n        PS3_PLACEMENT_DONE(ps3Move)\n        return newPtr;')
        return s
    function('    MWWorld::Ptr World::moveObject(\n        const Ptr& ptr, CellStore* newCell,', move)
    def rotation(s):
        s = scope(s, 'ps3Rotate', 'world_rotate', 'ptr == getPlayerPtr()')
        s = bracket(s,'            mWorldScene->updateObjectRotation(ptr, order);','ps3Rotation','rotation_scene')
        return s[:-6] + '\n        PS3_PLACEMENT_DONE(ps3Rotate)' + s[-6:]
    function('    void World::rotateObject(const Ptr& ptr,', rotation)
    def adjust(s):
        s = scope(s, 'ps3Adjust', 'world_adjust', '!ptr.isEmpty() && ptr == getPlayerPtr()')
        s = replace(s, '        bool swims =', '        PS3_PLACEMENT_SPAN(ps3Conditions, "adjust_conditions", ptr == getPlayerPtr())\n        bool swims =')
        s = replace(s, '        float traceHeight =', '        PS3_PLACEMENT_DONE(ps3Conditions)\n        float traceHeight =')
        s = bracket(s, '            traced = mPhysics->traceDown(ptr, pos, traceHeight);','ps3Trace','adjust_trace_down')
        s = bracket(s, '        moveObject(ptr, ptr.getCell(), pos);','ps3AdjustMove','adjust_move')
        return s[:-6] + '\n        PS3_PLACEMENT_DONE(ps3Adjust)' + s[-6:]
    function('    void World::adjustPosition(const Ptr& ptr, bool force)', adjust)
    def weather(s):
        s = scope(s, 'ps3Weather', 'chargen_weather', 'true')
        return s[:-6] + '\n        PS3_PLACEMENT_DONE(ps3Weather)' + s[-6:]
    function('    void World::changeWeather(const ESM::RefId& region, const unsigned int id)', weather)
    return PREFIX+text, changes

def main():
    assert not OUT.exists()
    assert digest(BASE) == BASE_SHA and digest(AUDIT) == AUDIT_SHA
    base=json.loads(BASE.read_bytes())
    destination=str(ENGINE/RELATIVE)
    row=base['engine_applied_copies'][destination]
    original=Path(row['path']); assert digest(original)==row['sha256']
    before=original.read_text(); after,functions=transform(before)
    files=[]
    record=dict(relative=RELATIVE,destination=destination,original=str(original),original_sha256=digest(original))
    for role,value in [('control',before),('candidate',after)]:
        p=OUT/role/RELATIVE; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(value.encode())
        record[role]=str(p); record[role+'_sha256']=digest(p)
    files.append(record)
    patch=ROOT/'overlays/openmw-0.51.0/wp1425-ps3-player-placement-trace.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+RELATIVE,tofile='b/'+RELATIVE)).encode())
    manifest=dict(work_package='WP-1425',baseline=str(BASE),baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT),baseline_audit_sha256=AUDIT_SHA,files=files,
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        patch=str(patch),patch_sha256=digest(patch),instrumented_functions=functions,
        gameplay_operations_retained=True,existing_bounded_startup_writer=True,
        ordinary_gameplay_trace_disabled=True,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('WP1425_SOURCE_PREPARED functions=5 gameplay_operations_retained=1')

if __name__=='__main__': main()
