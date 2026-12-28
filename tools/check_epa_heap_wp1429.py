"""Compare real collision results and exercise aligned EPA allocation failure/unwind."""
import json
import subprocess
from pathlib import Path
from prepare_epa_heap_wp1429 import ROOT,BASE,BULLET,OUT as SOURCE,digest,transform

OUT=ROOT/'artifacts/diagnostics/wp1429-epa-heap-host-v1'
def main():
    assert not OUT.exists(); OUT.mkdir(parents=True)
    manifest=SOURCE/'source-manifest.json'; m=json.loads(manifest.read_bytes())
    row=m['files'][0]; checked={str(manifest):digest(manifest)}
    assert transform(Path(row['control']).read_text())==Path(row['candidate']).read_text()
    old=ROOT/'artifacts/diagnostics/wp1427-bullet-sweep-host-v2'
    for p in (old/'stub').rglob('*'):
        if p.is_file():
            dst=OUT/'stub'/p.relative_to(old/'stub'); dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(p.read_bytes())
            checked[str(p)]=digest(p)
    text=(old/'sweeps.cpp').read_text()
    text=text.replace('#include <btBulletCollisionCommon.h>', '''#include <btBulletCollisionCommon.h>
#include <BulletCollision/NarrowPhaseCollision/btGjkEpa2.h>
#include <LinearMath/btAlignedAllocator.h>
#include <cstdlib>
#include <new>
#include <atomic>
static unsigned allocated=0,freed=0;
static bool failAllocation=false;
static void* allocateScratch(size_t bytes,int alignment) {
    if(failAllocation) return nullptr;
    void* p=nullptr; if(posix_memalign(&p,alignment,bytes)!=0) return nullptr;
    assert(reinterpret_cast<std::uintptr_t>(p)%16==0); ++allocated; return p;
}
static void freeScratch(void* p) { ++freed; free(p); }
''')
    # The fixture's assert header originally follows the inserted declarations.
    text='#include <cassert>\n#include <cstdint>\n'+text
    text=text.replace(' for(auto& object:objects) world.removeCollisionObject(&object);',r'''
 btAlignedAllocSetCustomAligned(allocateScratch,freeScratch);
 btBoxShape a(btVector3(2,2,2)),b(btVector3(2,2,2));
 for(int i=0;i<64;i++) {
   btTransform t=identity; t.setOrigin(btVector3(i*0.1,0.15,0.25));
   t.setRotation(btQuaternion(btVector3(0,1,0),btScalar(i)*0.015));
   btGjkEpaSolver2::sResults r;
   bool ok=btGjkEpaSolver2::Penetration(&a,identity,&b,t,btVector3(1,0,0),r);
   std::cout<<"penetration "<<i<<' '<<ok<<' '<<r.status;
   if(ok) { std::cout<<' '<<r.distance; for(int j=0;j<3;j++) std::cout<<' '<<r.normal[j]<<' '<<r.witnesses[0][j]<<' '<<r.witnesses[1][j]; }
   std::cout<<'\n';
 }
#ifdef WP1429_HEAP_TEST
 assert(allocated>0 && allocated==freed);
 failAllocation=true; bool caught=false;
 try { btGjkEpaSolver2::sResults r; btGjkEpaSolver2::Penetration(&a,identity,&b,identity,btVector3(1,0,0),r); }
 catch(const std::bad_alloc&) { caught=true; }
 assert(caught && allocated==freed); failAllocation=false;
#else
 assert(allocated==0 && freed==0);
#endif
 btAlignedAllocSetCustomAligned(nullptr,nullptr);
 // Concurrent overlapping queries must not share the EPA hull scratch arrays.
 auto repeated=[&] { for(int i=0;i<100;i++) { btGjkEpaSolver2::sResults r; assert(btGjkEpaSolver2::Penetration(&a,identity,&b,identity,btVector3(1,0,0),r)); assert(r.distance<0); } };
 std::thread first(repeated),second(repeated); first.join(); second.join();
 for(auto& object:objects) world.removeCollisionObject(&object);''')
    cpp=OUT/'sweeps.cpp'; cpp.write_bytes(text.encode())
    flags=['g++','-std=c++20','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer',
        '-DBT_THREADSAFE=1','-DBT_USE_DOUBLE_PRECISION','-D__PSL1GHT__=1',
        '-I'+str(OUT/'stub'),'-I'+str(ROOT),'-I'+str(BULLET/'source/bullet3-3.17/src')]
    libs=[BULLET/'build-host/src/BulletCollision/libBulletCollision.a',BULLET/'build-host/src/LinearMath/libLinearMath.a']
    for p in libs: checked[str(p)]=digest(p)
    for role in ('control','candidate'):
        folder=OUT/role; folder.mkdir(); obj=folder/'btGjkEpa2.o'
        assert digest(row[role])==row[role+'_sha256']; checked[row[role]]=digest(row[role])
        subprocess.run(flags+['-I'+str(Path(row['destination']).parent),'-c',row[role],'-o',str(obj)],check=True)
        binary=folder/'sweeps'
        subprocess.run(flags+(['-DWP1429_HEAP_TEST'] if role=='candidate' else [])+[str(cpp),str(obj)]+list(map(str,libs))+['-pthread','-o',str(binary)],check=True)
        with (folder/'results.txt').open('w') as log: subprocess.run([str(binary)],cwd=folder,stdout=log,check=True)
    assert (OUT/'control/results.txt').read_bytes()==(OUT/'candidate/results.txt').read_bytes()
    assert len((OUT/'candidate/results.txt').read_text().splitlines())==76
    for p in OUT.rglob('*'):
        if p.is_file(): checked[str(p)]=digest(p)
    checked[str(Path(__file__).resolve())]=digest(__file__)
    result=dict(work_package='WP-1429',host_tests_passed=True,asan_ubsan=True,real_bullet_comparison=True,
        original_operations_retained=True,collision_results_identical=True,sweep_cases=12,penetration_cases=64,
        concurrent_queries=200,aligned_allocations_balanced=True,allocation_failure_unwound=True,
        source_manifest_sha256=digest(manifest),checked_files_sha256=checked,hardware_freeze_resolved=False)
    (OUT/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1429_HOST_PASS collision_comparisons=76 concurrent_queries=200 allocation_failure_unwound=1',flush=True)
if __name__=='__main__': main()
