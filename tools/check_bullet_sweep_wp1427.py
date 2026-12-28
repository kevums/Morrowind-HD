"""Compare real Bullet collision results with and without the diagnostic scopes."""
import json
import re
import subprocess
from pathlib import Path
from prepare_bullet_sweep_wp1427 import ROOT,BASE,BULLET,OUT as SOURCE,HEADER,digest,transform

OUT=ROOT/'artifacts/diagnostics/wp1427-bullet-sweep-host-v2'

def main():
    assert not OUT.exists(); OUT.mkdir(parents=True)
    manifest=SOURCE/'source-manifest.json'; m=json.loads(manifest.read_bytes()); checked={str(manifest):digest(manifest)}
    for row in m['files']:
        for role in ('control','candidate'):
            p=Path(row[role]); assert digest(p)==row[role+'_sha256']; checked[str(p)]=digest(p)
        assert transform(Path(row['relative']).name,Path(row['control']).read_text())==Path(row['candidate']).read_text()
    base=json.loads(BASE.read_bytes())
    old=next(Path(v['path']) for k,v in base['retained_root_controls'].items() if k.endswith('/StartupScriptTrace.hpp'))
    assert digest(ROOT/'platform/ps3/diagnostics/StartupScriptTrace.hpp')==digest(old)
    for p in (old,ROOT/HEADER,SOURCE/'helper'/HEADER): checked[str(p)]=digest(p)
    inc=OUT/'stub/sys'; inc.mkdir(parents=True)
    (inc/'systime.h').write_text('#pragma once\n#include <cstdint>\ninline std::int64_t sysGetSystemTime(){return 7;}\n')
    (inc/'thread.h').write_text('''#pragma once
#include <atomic>
#include <cstdint>
using sys_ppu_thread_t=unsigned long long;
struct sys_ppu_thread_stack_t { void* addr; unsigned size; };
inline int sysThreadGetId(sys_ppu_thread_t* id) {
 static std::atomic<unsigned> next{1}; thread_local unsigned value=next.fetch_add(1); *id=value; return 0;
}
inline int sysThreadGetStackInformation(sys_ppu_thread_stack_t* s) { s->addr=nullptr; s->size=1048576; return 0; }
''')
    cpp=OUT/'sweeps.cpp'; cpp.write_text(r'''
#include <platform/ps3/diagnostics/BulletSweepTrace.hpp>
#include <btBulletCollisionCommon.h>
#include <cassert>
#include <thread>
#include <stdexcept>
#include <iomanip>
#include <iostream>
namespace OpenMWPS3::Diagnostic::BulletSweep { Context& context() { static Context c; return c; } }
int main() {
 using namespace OpenMWPS3::Diagnostic;
 startupScriptTrace()=StartupScriptTrace("startup.txt", startupScriptClock);
 BulletSweep::context().trace=StartupScriptTrace("bullet.txt", startupScriptClock);
 int side=0;
 { PS3_BULLET_SCOPE(inactive,"inactive",++side,0) }
 assert(side==0);
 btDefaultCollisionConfiguration configuration;
 btCollisionDispatcher dispatcher(&configuration); btDbvtBroadphase broadphase;
 btCollisionWorld world(&dispatcher,&broadphase,&configuration);
 btBoxShape box(btVector3(20,20,1)), child(btVector3(12,12,1));
 btTriangleMesh mesh; mesh.addTriangle(btVector3(-20,-20,0),btVector3(20,-20,0),btVector3(20,20,0));
 mesh.addTriangle(btVector3(-20,-20,0),btVector3(20,20,0),btVector3(-20,20,0));
 btBvhTriangleMeshShape meshShape(&mesh,true); btCompoundShape compound;
 btTransform identity; identity.setIdentity(); compound.addChildShape(identity,&child);
 btCollisionObject objects[3]; btCollisionShape* shapes[]={&box,&meshShape,&compound};
 for(int i=0;i<3;i++) { objects[i].setCollisionShape(shapes[i]); btTransform t=identity; t.setOrigin(btVector3(i*80,0,0)); objects[i].setWorldTransform(t); world.addCollisionObject(&objects[i],1,1); }
 btBoxShape player(btVector3(1,1,2));
 std::cout<<std::setprecision(17);
 { StartupScriptTrace::Session startup(startupScriptTrace());
   { BulletSweep::Query query;
     assert(BulletSweep::enabled());
     std::thread worker([&]{assert(!BulletSweep::enabled()); PS3_BULLET_SCOPE(w,"wrong_thread",++side,0)}); worker.join(); assert(side==0);
     for(int i=0;i<12;i++) {
       btTransform from=identity,to=identity; const int shape=i%3;
       from.setOrigin(btVector3(shape*80,(i>=9)?100:0,(i>=6 && i<9)?0.5:20)); to.setOrigin(from.getOrigin()-btVector3(0,0,8192));
       btCollisionWorld::ClosestConvexResultCallback result(from.getOrigin(),to.getOrigin());
       result.m_collisionFilterGroup=1; result.m_collisionFilterMask=(i>=3 && i<6)?2:1;
       errno=EDOM; world.convexSweepTest(&player,from,to,result); assert(errno==EDOM);
       // Initial overlap is implementation-dependent; compare those three cases
       // exactly against the unmodified library instead of assuming a hit.
       if(i<6 || i>=9) assert(result.hasHit()==(i<3));
       std::cout<<i<<' '<<result.hasHit()<<' '<<result.m_closestHitFraction;
       if(result.hasHit()) { for(int j=0;j<3;j++) std::cout<<' '<<result.m_hitPointWorld[j]<<' '<<result.m_hitNormalWorld[j]; }
       std::cout<<'\n';
     }
     try { PS3_BULLET_SCOPE(unwind,"unwind",0,0) throw std::runtime_error("test"); } catch(...) {}
   }
   assert(!BulletSweep::enabled());
   { BulletSweep::Query repeat; assert(!BulletSweep::enabled()); }
   startup.complete();
 }
 for(auto& object:objects) world.removeCollisionObject(&object);
}
''')
    flags=['g++','-std=c++20','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-DBT_THREADSAFE=1','-DBT_USE_DOUBLE_PRECISION','-D__PSL1GHT__=1','-I'+str(OUT/'stub'),'-I'+str(ROOT),'-I'+str(BULLET/'source/bullet3-3.17/src')]
    libs=[BULLET/'build-host/src/BulletCollision/libBulletCollision.a',BULLET/'build-host/src/LinearMath/libLinearMath.a']
    for p in libs: checked[str(p)]=digest(p)
    for role in ('control','candidate'):
        objects=[]; folder=OUT/role; folder.mkdir()
        for row in m['files']:
            if row['group']!='bullet': continue
            obj=folder/(Path(row['relative']).stem+'.o')
            command=flags+['-I'+str(Path(row['destination']).parent),'-c',row[role],'-o',str(obj)]
            subprocess.run(command,check=True); objects.append(str(obj)); checked[str(obj)]=digest(obj)
        binary=folder/'sweeps'; subprocess.run(flags+[str(cpp)]+objects+list(map(str,libs))+['-pthread','-o',str(binary)],check=True)
        with (folder/'results.txt').open('w') as log: subprocess.run([str(binary)],cwd=folder,stdout=log,check=True)
    assert (OUT/'control/results.txt').read_bytes()==(OUT/'candidate/results.txt').read_bytes()
    rows=[dict(re.findall(r'(\w+)=([^\s]+)',line)) for line in (OUT/'candidate/bullet.txt').read_text().splitlines()]
    assert len(rows)<2048 and all(r['lost']==r['dropped']=='0' for r in rows)
    assert rows[-1]['phase']=='startup' and rows[-1]['result']=='1'
    assert not any(r['phase'] in ('inactive','wrong_thread') for r in rows)
    assert next(r for r in rows if r['phase']=='unwind' and r['event']=='exit')['result']=='-1'
    stack=[]
    for r in rows:
        if r['event']=='begin': stack.append(r)
        else: assert stack.pop()['span']==r['span']
    assert not stack
    for p in OUT.rglob('*'):
        if p.is_file(): checked[str(p)]=digest(p)
    checked[str(Path(__file__).resolve())]=digest(__file__)
    result=dict(work_package='WP-1427',host_tests_passed=True,asan_ubsan=True,real_bullet_comparison=True,collision_results_identical=True,
        cases=12,trace_records=len(rows),original_operations_retained=True,thread_guard_verified=True,unwind_verified=True,
        source_manifest_sha256=digest(manifest),checked_files_sha256=checked,hardware_freeze_resolved=False)
    (OUT/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1427_HOST_PASS cases=12 real_bullet=1 results_identical=1 records='+str(len(rows)))
if __name__=='__main__': main()
