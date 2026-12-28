"""Retain the WP1426 game and instrument the exact linked Bullet sweep implementation."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ENGINE=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BULLET=Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
BASE=ROOT/'artifacts/diagnostics/wp1426-ground-query-nativepack-v1/candidate-identity.json'
BASE_SHA='f67aedc7d1e59bdf02417386dab640f6330fb840219a060a199ab3b79d645b55'
AUDIT=ROOT/'reports/renderer/wp1426-ground-query-link-audit-v1.json'
OUT=ROOT/'artifacts/diagnostics/wp1427-bullet-sweep-source-v1'
HEADER='platform/ps3/diagnostics/BulletSweepTrace.hpp'
INCLUDE='#include <'+HEADER+'>\n'
NAMES=['CollisionDispatch/btCollisionWorld.cpp','BroadphaseCollision/btDbvtBroadphase.cpp',
       'NarrowPhaseCollision/btRaycastCallback.cpp','NarrowPhaseCollision/btContinuousConvexCollision.cpp',
       'NarrowPhaseCollision/btGjkPairDetector.cpp','NarrowPhaseCollision/btGjkEpa2.cpp']

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def transform(name, text):
    original=text
    def replace(a,b,count=1):
        nonlocal text
        assert text.count(a)==count,(name,a,text.count(a))
        text=text.replace(a,b)
    def bracket(op,var,phase,a='0',b='0',count=1):
        indent=op[:len(op)-len(op.lstrip())]
        replace(op,indent+f'PS3_BULLET_SCOPE({var}, "{phase}", {a}, {b})\n'+op+'\n'+indent+f'PS3_BULLET_END({var})',count)
    def entry(signature,var,phase,a='0',b='0'):
        start=text.index(signature); brace=text.index('\n{',start)+2
        nonlocal_dummy=None
        return text[:brace]+f'\n\tPS3_BULLET_SCOPE({var}, "{phase}", {a}, {b})'+text[brace:]
    if name=='trace.cpp':
        replace('        PS3_FLOOR_SPAN(ps3Sweep, "bullet_convex_sweep", true)',
                '        PS3_BULLET_QUERY(ps3Query)\n        PS3_BULLET_SCOPE(ps3Input, "query_shape", shape->getShapeType(), actorFilter)\n        PS3_BULLET_END(ps3Input)\n        PS3_FLOOR_SPAN(ps3Sweep, "bullet_convex_sweep", true)')
    elif name=='btCollisionWorld.cpp':
        text=entry('void btCollisionWorld::convexSweepTest(', 'ps3Sweep','sweep_enter','castShape->getShapeType()','m_collisionObjects.size()')
        bracket('\tBT_PROFILE("convexSweepTest");','ps3Profile','profile_hook')
        bracket('\t\tbtTransformUtil::calculateVelocity(convexFromTrans, convexToTrans, 1.0f, linVel, angVel);','ps3Velocity','sweep_velocity')
        bracket('\t\tcastShape->calculateTemporalAabb(R, zeroLinVel, angVel, 1.0f, castShapeAabbMin, castShapeAabbMax);','ps3Aabb','temporal_aabb')
        bracket('\tbtSingleSweepCallback convexCB(castShape, convexFromWorld, convexToWorld, this, resultCallback, allowedCcdPenetration);','ps3Callback','sweep_callback_setup')
        bracket('\tm_broadphasePairCache->rayTest(convexFromTrans.getOrigin(), convexToTrans.getOrigin(), convexCB, castShapeAabbMin, castShapeAabbMax);','ps3Broadphase','sweep_broadphase')
        text=entry('void btCollisionWorld::objectQuerySingleInternal(', 'ps3Object','object_query','colObjWrap->getCollisionShape()->getShapeType()','colObjWrap->getCollisionObject()->getWorldArrayIndex()')
        bracket('\t\t\t\ttriangleMesh->performConvexcast(&tccb, convexFromLocal, convexToLocal, boxMinLocal, boxMaxLocal);','ps3Mesh','mesh_traversal')
        bracket('\t\t\t\t\tconcaveShape->processAllTriangles(&tccb, rayAabbMinLocal, rayAabbMaxLocal);','ps3Concave','concave_traversal')
        bracket('\t\t\t\t\ttree->collideTV(tree->m_root, bounds, callback);','ps3Compound','compound_traversal')
        # This occurrence belongs only to the sweep callback (the ray callback has different arguments).
        op='\t\t\tm_world->objectQuerySingle(m_castShape, m_convexFromTrans, m_convexToTrans,\n\t\t\t\t\t\t\t\t\t   collisionObject,\n\t\t\t\t\t\t\t\t\t   collisionObject->getCollisionShape(),\n\t\t\t\t\t\t\t\t\t   collisionObject->getWorldTransform(),\n\t\t\t\t\t\t\t\t\t   m_resultCallback,\n\t\t\t\t\t\t\t\t\t   m_allowedCcdPenetration);'
        bracket(op,'ps3Candidate','candidate_object','collisionObject->getWorldArrayIndex()','collisionObject->getCollisionShape()->getShapeType()')
    elif name=='btDbvtBroadphase.cpp':
        text=entry('void btDbvtBroadphase::rayTest(', 'ps3Dbvt','dbvt_enter')
        bracket('\tint threadIndex = btGetCurrentThreadIndex();','ps3Thread','dbvt_thread_index')
        for i in (0,1):
            start=text.index(f'\tm_sets[{i}].rayTestInternal('); end=text.index('callback);',start)+len('callback);')
            bracket(text[start:end],f'ps3Tree{i}',f'dbvt_tree_{i}')
    elif name=='btRaycastCallback.cpp':
        text=entry('void btTriangleConvexcastCallback::processTriangle(', 'ps3Triangle','triangle_query','partId','triangleIndex')
    elif name=='btContinuousConvexCollision.cpp':
        text=entry('bool btContinuousConvexCollision::calcTimeOfImpact(', 'ps3Toi','time_of_impact')
        text=entry('void btContinuousConvexCollision::computeClosestPoints(', 'ps3Closest','closest_points')
        bracket('\t\tgjk.getClosestPoints(input, pointCollector, 0);','ps3Gjk','gjk_query')
    elif name=='btGjkPairDetector.cpp':
        start=text.index('\t\t\t\tbool isValid2 = m_penetrationDepthSolver->calcPenDepth(')
        end=text.index('debugDraw);',start)+len('debugDraw);')
        bracket(text[start:end],'ps3Depth','penetration_depth')
    elif name=='btGjkEpa2.cpp':
        text=entry('bool btGjkEpaSolver2::Penetration(', 'ps3Penetration','epa_enter')
        bracket('\tGJK::eStatus::_ gjk_status = gjk.Evaluate(shape, -guess);','ps3GjkEval','epa_gjk_evaluate')
        bracket('\t\t\tEPA::eStatus::_ epa_status = epa.Evaluate(gjk, -guess);','ps3EpaEval','epa_evaluate')
    else: raise AssertionError(name)
    assert '\n'.join(x for x in text.split('\n') if not x.lstrip().startswith('PS3_BULLET_'))==original
    if name=='trace.cpp':
        text+='\n#if defined(__PSL1GHT__)\nnamespace OpenMWPS3::Diagnostic::BulletSweep { Context& context() { static Context state; return state; } }\n#endif\n'
    return INCLUDE+text

def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes()); rows=[]; patches={}
    sources=[('game','apps/openmw/mwphysics/trace.cpp')]+[('bullet','BulletCollision/'+s) for s in NAMES]
    for group,relative in sources:
        dest=(ENGINE if group=='game' else BULLET/'source/bullet3-3.17/src')/relative
        original=Path(base['engine_applied_copies'][str(dest)]['path']) if group=='game' else dest
        before=original.read_text(); after=transform(dest.name,before)
        build=Path('/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build') if group=='game' else BULLET/'build-ppu'
        target='apps/openmw/CMakeFiles/openmw-lib.dir/mwphysics/trace.cpp.obj' if group=='game' else 'src/BulletCollision/CMakeFiles/BulletCollision.dir/'+relative.removeprefix('BulletCollision/').removesuffix('.cpp')+'.obj'
        archive=build/('apps/openmw/libopenmw-lib.a' if group=='game' else 'src/BulletCollision/libBulletCollision.a')
        row=dict(group=group,relative=relative,destination=str(dest),original=str(original),original_sha256=digest(original),build=str(build),target=target,archive=str(archive))
        for role,text in [('control',before),('candidate',after)]:
            path=OUT/role/group/relative; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(text.encode())
            row[role]=str(path); row[role+'_sha256']=digest(path)
        rows.append(row)
        patches.setdefault(group,[]).extend(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))
    for group,parts in patches.items():
        folder='openmw-0.51.0' if group=='game' else 'bullet-3.17'
        path=ROOT/'overlays'/folder/'wp1427-ps3-bullet-sweep-trace.patch'; path.parent.mkdir(exist_ok=True)
        assert not path.exists(); path.write_bytes(''.join(parts).encode())
    helper=OUT/'helper'/HEADER; helper.parent.mkdir(parents=True); helper.write_bytes((ROOT/HEADER).read_bytes())
    result=dict(work_package='WP-1427',baseline=str(BASE),baseline_sha256=BASE_SHA,baseline_audit=str(AUDIT),baseline_audit_sha256=digest(AUDIT),
        files=rows,helper=str(helper),helper_sha256=digest(helper),preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        collision_operations_retained=True,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1427_SOURCE_PREPARED game=1 bullet=6 collision_operations_retained=1')
if __name__=='__main__': main()
