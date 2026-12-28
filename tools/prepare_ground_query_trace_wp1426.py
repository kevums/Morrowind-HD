"""Instrument the ground-query boundary observed in the WP1425 hardware freeze."""
import difflib
import json
from pathlib import Path
from prepare_player_placement_trace_wp1425 import digest, ROOT, ENGINE, PREFIX as OLD_PREFIX

BASE=ROOT/'artifacts/diagnostics/wp1425-player-placement-nativepack-v1/candidate-identity.json'
BASE_SHA='8f6e0bbeb9ec0b08d71bc26bdce17e1fe9334eeea4b155a5cfe27868fcfe00c2'
AUDIT=ROOT/'reports/renderer/wp1425-player-placement-link-audit-v1.json'
AUDIT_SHA='1a0e625c53b83361ef3ecaa627cd376526da9f878097a602601782afbccf6c58'
OUT=ROOT/'artifacts/diagnostics/wp1426-ground-query-source-v1'
PREFIX=OLD_PREFIX.replace('PS3_PLACEMENT','PS3_FLOOR').replace('"player_placement"','"ground_query"')
INCLUDE='#if defined(__PSL1GHT__)\n#include <platform/ps3/diagnostics/StartupScriptTrace.hpp>\n#endif\n'
ORIGINALS={
    'movementsolver.cpp':('5c0cb9b243f324eb14e28099ada20900c2d3f0d70027c543b3abe063f17f73ce','0ca5f0c80992aaa0a1b1f4786d6e9032b679c72785e01e75c18fc3cb711c498e'),
    'trace.cpp':('abe46a41a14ede205fa4eac4a0f80651ce1f57fd7b3de22bc4888a28b4bb0d14','12eaf5cf10c93ab4cc9865249044b22108d35410dc9c0fcda3236b8436ca54db')}

def transform(name,text):
    functions=[]
    def replace(s,a,b):
        assert s.count(a)==1,(name,a,s.count(a))
        return s.replace(a,b)
    def bracket(s,operation,variable,phase):
        indent=operation[:len(operation)-len(operation.lstrip())]
        return replace(s,operation,indent+f'PS3_FLOOR_SPAN({variable}, "{phase}", true)\n'+operation+'\n'+indent+f'PS3_FLOOR_DONE({variable})')
    def edit(signature,fn):
        nonlocal text
        start=text.index(signature); end=text.index('\n    }\n',start)+len('\n    }')
        before=text[start:end]; after=fn(before)
        assert '\n'.join(line for line in after.split('\n') if not line.lstrip().startswith(('PS3_FLOOR_SPAN(','PS3_FLOOR_DONE(')))==before
        text=text[:start]+after+text[end:]; functions.append(signature.strip())
    if name=='physicssystem.cpp':
        def physics(s):
            s=bracket(s,'        ActorMap::iterator found = mActors.find(ptr.mRef);','ps3Lookup','physics_actor_lookup')
            s=replace(s,'        static unsigned int ps3ProbeGeneration = 0;','        PS3_FLOOR_SPAN(ps3ProbeFlags, "physics_probe_flags", true)\n        static unsigned int ps3ProbeGeneration = 0;')
            s=replace(s,'        if (exteriorTarget)\n','        PS3_FLOOR_DONE(ps3ProbeFlags)\n        if (exteriorTarget)\n') if s.count('        if (exteriorTarget)\n')==1 else s.replace('        if (exteriorTarget)\n','        PS3_FLOOR_DONE(ps3ProbeFlags)\n        if (exteriorTarget)\n',1)
            return bracket(s,'        const osg::Vec3f result\n            = MovementSolver::traceDown(ptr, position, found->second.get(), mCollisionWorld.get(), maxHeight);','ps3Solver','physics_movement_solver')
        edit('    osg::Vec3f PhysicsSystem::traceDown(',physics)
    elif name=='movementsolver.cpp':
        def solver(s):
            for op,var,phase in [
                ('        osg::Vec3f offset = actor->getCollisionObjectPosition() - ptr.getRefData().getPosition().asVec3();','ps3Offset','solver_actor_offset'),
                ('        tracer.findGround(actor, position + offset, position + offset - osg::Vec3f(0, 0, maxHeight), collisionWorld);','ps3Ground','solver_find_ground'),
                ('        actor->setOnGround(true);','ps3GroundFlag','solver_ground_flag'),
                ('        collisionWorld->rayTest(from, to, resultCallback1);','ps3Ray','solver_floor_ray')]:
                s=bracket(s,op,var,phase)
            return s
        edit('    osg::Vec3f MovementSolver::traceDown(',solver)
    elif name=='trace.cpp':
        def sweep(s):
            s=replace(s,'        const btTransform& trans =','        PS3_FLOOR_SPAN(ps3Setup, "sweep_setup", true)\n        const btTransform& trans =')
            s=replace(s,'        world->convexSweepTest(','        PS3_FLOOR_DONE(ps3Setup)\n        world->convexSweepTest(')
            return bracket(s,'        world->convexSweepTest(static_cast<const btConvexShape*>(shape), transFrom, transTo, traceCallback);','ps3Sweep','bullet_convex_sweep')
        edit('    ActorConvexCallback sweepHelper(',sweep)
        def find(s):
            return bracket(s,'        const auto traceCallback = sweepHelper(\n            actor->getCollisionObject(), Misc::Convert::toBullet(start), Misc::Convert::toBullet(end), world, true);','ps3Helper','ground_sweep_helper')
        edit('    void ActorTracer::findGround(',find)
    else: raise AssertionError(name)
    return INCLUDE+PREFIX+text,functions

def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA and digest(AUDIT)==AUDIT_SHA
    base=json.loads(BASE.read_bytes()); files=[]; patch=[]
    build=Path('/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build')
    for name in ('physicssystem.cpp','movementsolver.cpp','trace.cpp'):
        relative='apps/openmw/mwphysics/'+name; dest=str(ENGINE/relative)
        if dest in base['engine_applied_copies']:
            row=base['engine_applied_copies'][dest]; original=Path(row['path']); expected=row['sha256']
        else: original=ENGINE/relative; expected=ORIGINALS[name][0]
        assert digest(original)==expected
        target='apps/openmw/CMakeFiles/openmw-lib.dir/mwphysics/'+name+'.obj'
        if name in ORIGINALS: assert digest(build/target)==ORIGINALS[name][1]
        before=original.read_text(); after,functions=transform(name,before)
        record=dict(relative=relative,destination=dest,original=str(original),original_sha256=expected,target=target,instrumented_functions=functions)
        for role,data in [('control',before),('candidate',after)]:
            p=OUT/role/relative; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data.encode())
            record[role]=str(p); record[role+'_sha256']=digest(p)
        files.append(record)
        patch.extend(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))
    path=ROOT/'overlays/openmw-0.51.0/wp1426-ps3-ground-query-trace.patch'; assert not path.exists(); path.write_bytes(''.join(patch).encode())
    result=dict(work_package='WP-1426',baseline=str(BASE),baseline_sha256=BASE_SHA,baseline_audit=str(AUDIT),baseline_audit_sha256=AUDIT_SHA,
        files=files,preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),patch=str(path),patch_sha256=digest(path),
        gameplay_operations_retained=True,existing_bounded_startup_writer=True,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1426_SOURCE_PREPARED consumers=3 gameplay_operations_retained=1')

if __name__=='__main__': main()
