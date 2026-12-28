"""Check exact pruning code with real OSG objects and bounded work contracts."""
import json
import subprocess
from pathlib import Path
from prepare_exterior_heap_wp1435 import ROOT,OUT as SOURCE,HEADER,TRANSFORMS,digest

def main():
    out=ROOT/'artifacts/diagnostics/wp1435-exterior-heap-host-v1'; assert not out.exists(); out.mkdir()
    manifest=SOURCE/'source-manifest.json'; source=json.loads(manifest.read_bytes())
    paths=[manifest,ROOT/HEADER,Path(__file__)]
    for row in source['files']:
        before=Path(row['control']).read_text(); after=Path(row['candidate']).read_text()
        assert TRANSFORMS[row['relative']](before)==after
        paths += [Path(row['control']),Path(row['candidate'])]
    scene=next(Path(r['candidate']).read_text() for r in source['files'] if r['relative'].endswith('/scene.cpp'))
    assert 'candidates.eligible()' in scene and 'std::vector<ActivationCandidate>' not in scene
    assert 'ExteriorStreamingRetry::moved' in scene and 'ExteriorStreamingRetry::elapsedAfter' in scene
    block=scene[scene.index('const auto reclaimRetired'):scene.index('struct ActivationCandidate')]
    assert 'clearNativeWorldResourceCache' not in block and 'pruneNativeWorldResourceCache' in block
    assert block.index('flushUnrefQueueAndWait')<block.index('clearCache()')<block.index('pruneNativeWorldResourceCache')
    sink=next(Path(r['candidate']).read_text() for r in source['files'] if r['relative'].endswith('/OsgNativeResourceSink.cpp'))
    begin=sink.index('    void OsgNativeResourceSink::pruneUnused()')
    fragment=sink[begin:sink.index('    void OsgNativeResourceSink::clear()',begin)]
    template=ROOT/'tests/renderer/test_native_stream_prune_wp1435.cpp'
    prune=out/'exact-prune.cpp'; prune.write_bytes((template.read_text()+'\n'+fragment).encode()); paths += [template,prune]
    osg=Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
    include=[osg/'build-host/include',osg/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include']
    libs=[osg/'build-host/lib/libosg.a',osg/'build-host/lib/libOpenThreads.a']
    tests=[ROOT/'tests/world/test_exterior_streaming_work_wp1435.cpp',prune,
        ROOT/'tests/world/test_exterior_streaming_wp1434.cpp',ROOT/'tests/world/test_exterior_heap_budget_wp1433.cpp']
    commands=[]
    for i,test in enumerate(tests):
        binary=out/f'test-{i}'; log=out/f'test-{i}.out'
        command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-I'+str(ROOT)]
        if test==prune:
            for inc in include: command += ['-isystem',str(inc)]
        command += [str(test),'-o',str(binary)]
        if test==prune: command += list(map(str,libs))+['-lGL','-pthread','-ldl']
        subprocess.run(command,check=True)
        run=subprocess.run([str(binary)],capture_output=True,text=True)
        log.write_bytes((run.stdout+run.stderr).encode()); assert run.returncode==0,run.stderr
        commands.append(command); paths += [test,binary,log]
    paths += libs
    result=dict(work_package='WP-1435',host_tests_passed=True,asan_ubsan=True,
        scene_recovery_contract_passed=True,source_transform_matches=True,
        source_manifest_sha256=digest(manifest),compile_commands=commands,
        exact_prune_method_extracted=True,real_osg_refcounts_and_parents=True,
        stable_nearest_queue_trials=200,largest_candidate_population=10000,
        prior_return_and_admission_tests_passed=True,runtime_tested=False,
        checked_files_sha256={str(p):digest(p) for p in paths})
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1435_HOST_PASS exact_prune=1 real_osg=1 bounded_candidates=1 asan_ubsan=1')

if __name__=='__main__': main()
