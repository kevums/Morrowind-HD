"""Derive retained-unit linking and independent audit from the WP1386 workflow."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    rows=[]
    pairs=[('tools/build_tutorial_prompts_wp1386.py','tools/build_scene_clear_wp1388.py'),
           ('tools/audit_tutorial_prompts_wp1386.py','tools/audit_scene_clear_wp1388.py'),
           ('scripts/link-tutorial-prompts-wp1386.sh','scripts/link-scene-clear-wp1388.sh')]
    outputs={}
    for source,output in pairs:
        raw=(ROOT/source).read_bytes(); text=raw.decode().replace('\r\n','\n'); changes=[]
        def change(old,new,count=1):
            nonlocal text
            assert text.count(old)==count,(source,old,text.count(old),count)
            text=text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
        for old,new in (
            ('prepare_tutorial_prompts_wp1386','prepare_scene_clear_wp1388'),
            ('wp1383-controller-release-native-audit-v1.json','wp1386-tutorial-prompts-native-audit-v1.json'),
            ('c8ef821fe1147ba3f65a3fb64e02feec01b74310c8aa4aa71d5c6f14caae77b5',
             '754ca6a1998b93421f3cc2e7255a4f6e43ab91329e4c21418b59691881e73861'),
            ('mwscript/interpretercontext.cpp','mwworld/scene.cpp'),
            ('interpretercontext.cpp.obj','scene.cpp.obj'),
            ('WP-1386','WP-1388'),('WP1386','WP1388'),
            ('openmw-wp1386-v1','openmw-wp1388-v1'),
            ('wp1386-tutorial-prompts-native-v2','wp1388-scene-clear-native-v1'),
            ('wp1386-tutorial-prompts-nativepack-v1','wp1388-scene-clear-nativepack-v1'),
            ('wp1386-tutorial-prompts-link-v1','wp1388-scene-clear-link-v1'),
            ('build_tutorial_prompts_wp1386.py','build_scene_clear_wp1388.py'),
            ('link-tutorial-prompts-wp1386.sh','link-scene-clear-wp1388.sh'),
            ('derive_tutorial_native_wp1386.py','derive_scene_clear_native_wp1388.py'),
            ('wp1386-native-tool-derivation-v2.json','wp1388-native-tool-derivation.json'),
            ('actual_message_dispatch_body','actual_scene_clear_body'),
            ('tutorial prompt correction','scene cleanup correction')):
            if old in text: change(old,new,text.count(old))
        if source.startswith('tools/build'):
            change('len(current) == 44 and len(previous) == 43','len(current) == 44 and len(previous) == 44')
            change('assert set(previous) < set(current)','assert set(previous) == set(current)')
            change("    assert {Path(t).name for t in set(current)-set(previous)} == {'scene.cpp.obj'}\n",'')
        if source.startswith('tools/audit'):
            change('len(old)==43 and len(new)==44 and set(new)-set(old)=={target}',
                   'len(old)==44 and len(new)==44 and set(new)==set(old)')
            change('all(new[t]==u for t,u in old.items())','all(new[t]==u for t,u in old.items() if t!=target)')
            change("    assert len(host['variants']['ps3-candidate']['cases'])==14\n"
                   "    assert all(host['variants']['ps3-candidate']['cases'].values())\n"
                   "    assert sum(not v for v in host['variants']['ps3-control']['cases'].values())==4",
                   "    assert host['variants']['ps3-control']['exit_code']==1\n"
                   "    assert host['variants']['ps3-candidate']['exit_code']==0\n"
                   "    assert host['variants']['desktop-control']==host['variants']['desktop-candidate']")
            change("assert pairs['control']['sha256']==unit['original_sha256']==compiled['control_archive_member_sha256']",
                   "assert pairs['control']['sha256']==old[target]['candidate_sha256']==compiled['control_shipped_object_sha256']\n"
                   "    assert unit['original_sha256']==compiled['control_archive_member_sha256']")
            change("    assert compiled['unchanged_member_in_shipped_archive']\n",'')
            change("    additional=str(SOURCE/'apps/openmw/mwinput/actions.hpp')\n    assert set(b)==set(a)|{additional}",
                   "    assert set(b)==set(a)")
            change("pairs['candidate']['sha256']==unit['candidate_sha256']!=unit['original_sha256']",
                   "pairs['candidate']['sha256']==unit['candidate_sha256']!=pairs['control']['sha256']")
        path=ROOT/output; assert not path.exists(); outputs[output]=text.encode()
        rows.append(dict(source=source,source_sha256=hashlib.sha256(raw).hexdigest(),output=output,
                         output_sha256=hashlib.sha256(text.encode()).hexdigest(),changes=changes))
    for name,raw in outputs.items(): (ROOT/name).write_bytes(raw)
    for row in rows:
        text=(ROOT/row['source']).read_bytes().decode().replace('\r\n','\n')
        for c in row['changes']:
            assert text.count(c['old'])==c['count']; text=text.replace(c['old'],c['new'])
        assert text.encode()==(ROOT/row['output']).read_bytes()
    report=ROOT/'reports/input/wp1388-native-tool-derivation.json'; assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1388',passed=True,
        generated_tools_reconstructed=3,derivations=rows),indent=2)+'\n').encode())
    print('WP1388_NATIVE_TOOLS_RECONSTRUCTED count=3')


if __name__=='__main__': main()
