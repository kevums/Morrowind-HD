"""Bound PS3 decoded-frame storage and rebuild every VideoState layout consumer."""
import difflib
import json
from pathlib import Path
import subprocess

from build_intro_media_wp1415 import ROOT,digest,write
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE,recorded_dependencies,isolated_compile,sdk_environment
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members

SOURCE=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
REL='extern/osg-ffmpeg-videoplayer/include/osg-ffmpeg-videoplayer/videostate.hpp'
OUT=ROOT/'artifacts/diagnostics/wp1417-movie-queue-native-objects-v2'
TARGETS={
    'extern/osg-ffmpeg-videoplayer/CMakeFiles/osg-ffmpeg-videoplayer.dir/'+n+'.cpp.obj'
    for n in ('videoplayer','audiodecoder','videostate')
}|{'apps/openmw/CMakeFiles/openmw-lib.dir/mwsound/movieaudiofactory.cpp.obj'}


def main():
    assert not OUT.exists()
    header=SOURCE/REL;before=header.read_bytes();text=before.decode()
    old='#define VIDEO_PICTURE_QUEUE_SIZE 50'
    new='''#if defined(__PSL1GHT__)
// Two queued RGBA frames plus the existing extra display slot. At 640x480,
// this bounds picture storage to 3,686,400 bytes instead of 62,668,800.
#define VIDEO_PICTURE_QUEUE_SIZE 2
#else
#define VIDEO_PICTURE_QUEUE_SIZE 50
#endif'''
    assert text.count(old)==1
    after=text.replace(old,new).encode()
    records=recorded_dependencies(ENGINE)
    targets={t for t,d in records.items() if str(header) in d['paths']}
    assert targets==TARGETS and all(records[t]['valid'] for t in targets)
    parent=ROOT/'artifacts/diagnostics/wp1416-intro-game-nativepack-v1/candidate-identity.json'
    base=json.loads(parent.read_bytes());assert base['link_passed'] and base['inputs_unchanged']
    assert not targets & {u['target'] for u in base['units']}
    checked={str(parent):digest(parent)}
    dependencies=set().union(*(records[t]['paths'] for t in targets))
    for p in dependencies:checked[p]=digest(p)
    for t in targets:checked[str(ENGINE/t)]=digest(ENGINE/t)
    checked[str(Path(__file__).resolve())]=digest(__file__)
    OUT.mkdir(parents=True)
    for role,data in (('control',before),('candidate',after)):
        p=OUT/role/REL;p.parent.mkdir(parents=True);p.write_bytes(data)
    patch=ROOT/'overlays/openmw-0.51.0/wp1417-ps3-bounded-movie-queue.patch'
    expected_patch=''.join(difflib.unified_diff(text.splitlines(True),after.decode().splitlines(True),
        fromfile='a/'+REL,tofile='b/'+REL)).encode()
    assert patch.read_bytes()==expected_patch
    report=dict(work_package='WP-1417',parent_identity=str(parent),parent_identity_sha256=digest(parent),
        header=str(header),original_header_sha256=digest(header),candidate_header_sha256=digest(OUT/'candidate'/REL),
        patch=str(patch),patch_sha256=digest(patch),selected_consumers=sorted(targets),
        header_consumer_census_complete=True,objects={},units=[],original_controls_reproduced=False,
        all_consumers_compiled=False,source_restored=False,runtime_tested=False,inputs_unchanged=False)
    archives={}
    try:
        for target in sorted(targets):
            command=rule(ENGINE,target)
            assert '-D__PSL1GHT__=1' in command
            archive=ENGINE/('apps/openmw/libopenmw-lib.a' if target.startswith('apps/') else 'extern/osg-ffmpeg-videoplayer/libosg-ffmpeg-videoplayer.a')
            checked[str(archive)]=digest(archive)
            members=archives.setdefault(str(archive),archive_members(archive))
            obj=ENGINE/target;assert members.count((obj.name,digest(obj)))==1
            control=OUT/'control-objects'/obj.name;control.parent.mkdir(exist_ok=True)
            cc=isolated_compile(command,control)
            print('WP1417_CONTROL_BEGIN '+obj.name,flush=True)
            subprocess.run(cc,cwd=ENGINE,env=sdk_environment(cc),check=True)
            assert digest(control)==digest(obj),'Control object mismatch: '+target
            deps=compiled_dependencies(control)
            assert deps==records[target]['paths']
            report['objects'][target]=dict(original_object=str(obj),original_sha256=digest(obj),archive=str(archive),
                compile_command=command,control=dict(object=str(control),sha256=digest(control),compile_command=cc,
                dependency_file_sha256=digest(str(control)+'.d'),dependency_sha256={p:checked[p] for p in sorted(deps)}))
            write(OUT/'compiler-result.json',report)
        report['original_controls_reproduced']=True
        header.write_bytes(after)
        for target,row in report['objects'].items():
            obj=OUT/'candidate-objects'/Path(target).name;obj.parent.mkdir(exist_ok=True)
            command=isolated_compile(row['compile_command'],obj)
            print('WP1417_CANDIDATE_BEGIN '+obj.name,flush=True)
            subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
            deps=compiled_dependencies(obj);assert deps==records[target]['paths']
            # Rebuild every layout consumer; code not using changed offsets can remain identical.
            row['object_changed'] = digest(obj)!=row['original_sha256']
            hashes={p:digest(p) for p in sorted(deps)}
            assert {p for p in deps if hashes[p]!=checked[p]}=={str(header)}
            row['candidate']=dict(object=str(obj),sha256=digest(obj),compile_command=command,
                dependency_file_sha256=digest(str(obj)+'.d'),dependency_sha256=hashes)
            report['units'].append(dict(build=str(ENGINE),target=target,archive=row['archive'],
                original_object=row['original_object'],original_sha256=row['original_sha256'],
                candidate_object=str(obj),candidate_sha256=digest(obj),compile_command=command,
                dependency_paths=sorted(deps),generated_dependencies_sha256=digest(str(obj)+'.d')))
            write(OUT/'compiler-result.json',report)
        changed={Path(t).name for t,row in report['objects'].items() if row['object_changed']}
        assert {'videostate.cpp.obj','videoplayer.cpp.obj'} <= changed
        report['changed_objects']=sorted(changed)
        report['all_consumers_compiled']=True
    except BaseException as error:
        report['error']=repr(error);raise
    finally:
        header.write_bytes(before)
        report['source_restored']=header.read_bytes()==before
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['checked_files_sha256']=checked
        write(OUT/'compiler-result.json',report)
    assert report['source_restored'] and report['inputs_unchanged']
    assert report['original_controls_reproduced'] and report['all_consumers_compiled']
    print('WP1417_NATIVE_OBJECTS_PASS control=4 candidate=4 sources_restored=1',flush=True)


if __name__=='__main__':main()
