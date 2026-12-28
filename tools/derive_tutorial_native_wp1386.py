"""Derive the audited single-unit native workflow for tutorial message dispatch."""
import hashlib
import json
import argparse
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',type=int,choices=(1,2),default=1)
    args=parser.parse_args()
    suffix='' if args.revision==1 else '-v2'
    report_path=ROOT/('reports/input/wp1386-native-tool-derivation'+suffix+'.json')
    assert not report_path.exists()
    previous=json.loads((ROOT/'reports/input/wp1386-native-tool-derivation.json').read_bytes()) if args.revision==2 else None
    sources,outputs,edits={},{},[]
    pairs=[(f'tools/{stem}_controller_release_wp1383.py',f'tools/{stem}_tutorial_prompts_wp1386.py')
           for stem in ('compile','build','audit')]
    pairs += [('scripts/link-controller-release-wp1383.sh','scripts/link-tutorial-prompts-wp1386.sh')]
    for source,target in pairs:
        raw=(ROOT/source).read_bytes(); sources[source]=hashlib.sha256(raw).hexdigest()
        text=raw.decode().replace('\r\n','\n')
        def change(old,new,count=1):
            nonlocal text
            assert text.count(old)==count,(source,old,text.count(old),count)
            text=text.replace(old,new); edits.append(dict(source=source,target=target,old=old,new=new,count=count))
        for old,new in [
            ('prepare_controller_release_wp1383','prepare_tutorial_prompts_wp1386'),
            ('wp1379-main-scene-native-audit-v1.json','wp1383-controller-release-native-audit-v1.json'),
            ('6c4be2c17a426619ed8b092bdf41ac3c8ebb767b9be56719a0cb7afdaad3ec1e',
             'c8ef821fe1147ba3f65a3fb64e02feec01b74310c8aa4aa71d5c6f14caae77b5'),
            ('mwinput/controllermanager.cpp','mwscript/interpretercontext.cpp'),
            ('controllermanager.cpp.obj','interpretercontext.cpp.obj'),
            ('WP-1383','WP-1386'),('WP1383','WP1386'),
            ('openmw-wp1383-v1','openmw-wp1386-v1'),
            ('wp1383-controller-release-native-v1','wp1386-tutorial-prompts-native-v1'),
            ('wp1383-controller-release-nativepack-v1','wp1386-tutorial-prompts-nativepack-v1'),
            ('wp1383-controller-release-link-v1','wp1386-tutorial-prompts-link-v1'),
            ('build_controller_release_wp1383.py','build_tutorial_prompts_wp1386.py'),
            ('link-controller-release-wp1383.sh','link-tutorial-prompts-wp1386.sh'),
            ('derive_controller_link_wp1383.py','derive_tutorial_native_wp1386.py'),
            ('wp1383-link-tool-derivation.json','wp1386-native-tool-derivation.json'),
            ('controller correction','tutorial prompt correction'),
            ('controller-release correction','tutorial prompt correction'),
            ('shipped v2.46','shipped v2.47'),
            ('retained_game_objects=42','retained_game_objects=43'),
            ('retained=42','retained=43'),
            ("'real_ics','actual_axis_and_gui_routing_bodies'","'actual_message_dispatch_body'")]:
            if old in text: change(old,new,text.count(old))
        if source.startswith('tools/compile'):
            change("len(base['units']) == 42","len(base['units']) == 43")
            change("    command = rule(ENGINE,target)",
                   "    additional = str(SOURCE/'apps/openmw/mwinput/actions.hpp')\n"
                   "    additional_hash = digest(watch(additional))\n"
                   "    command = rule(ENGINE,target)")
            change("            assert compiled_dependencies(obj) == deps\n            hashes = {p:digest(p) for p in sorted(deps)}",
                   "            expected_deps = deps | ({additional} if variant == 'candidate' else set())\n"
                   "            assert compiled_dependencies(obj) == expected_deps\n"
                   "            hashes = {p:digest(p) for p in sorted(expected_deps)}\n"
                   "            if additional in hashes: assert hashes[additional] == additional_hash")
            change("                unit.update(candidate_object=str(obj)",
                   "                unit['dependency_paths'] = sorted(expected_deps)\n"
                   "                unit.update(candidate_object=str(obj)")
            change('WP1379','WP1383',text.count('WP1379'))
        elif source.startswith('tools/build'):
            change('len(current) == 43 and len(previous) == 42','len(current) == 44 and len(previous) == 43')
        elif source.startswith('tools/audit'):
            change("==(1,42)","==(1,43)")
            change('len(old)==42 and len(new)==43','len(old)==43 and len(new)==44')
            change("['cases'])==25","['cases'])==14")
            change("['cases'].values())==9","['cases'].values())==4")
            change("        assert compiled_dependencies(obj)==set(row['dependency_sha256'])==set(unit['dependency_paths'])",
                   "        assert compiled_dependencies(obj)==set(row['dependency_sha256'])\n"
                   "        if role=='candidate': assert set(row['dependency_sha256'])==set(unit['dependency_paths'])")
            change("    assert {p for p,h in a.items() if b[p]!=h}=={str(SOURCE/RELATIVE)}",
                   "    additional=str(SOURCE/'apps/openmw/mwinput/actions.hpp')\n"
                   "    assert set(b)==set(a)|{additional}\n"
                   "    assert {p for p,h in a.items() if b[p]!=h}=={str(SOURCE/RELATIVE)}")
        if args.revision==2:
            if source.startswith('scripts/'):
                change('wp1386-tutorial-prompts-native-v1/compiler-result.json','wp1386-tutorial-prompts-native-v2/compiler-result.json')
            if source.startswith('tools/audit'):
                change('reports/input/wp1386-native-tool-derivation.json','reports/input/wp1386-native-tool-derivation-v2.json')
        path=ROOT/target
        if previous is None:
            assert not path.exists()
        else:
            assert hashlib.sha256(path.read_bytes()).hexdigest()==previous['outputs_sha256'][target]
        path.write_bytes(text.encode())
        outputs[target]=hashlib.sha256(text.encode()).hexdigest()
    for target,value in outputs.items():
        rows=[r for r in edits if r['target']==target]; source=rows[0]['source']
        raw=(ROOT/source).read_bytes(); assert hashlib.sha256(raw).hexdigest()==sources[source]
        text=raw.decode().replace('\r\n','\n')
        for r in rows:
            assert text.count(r['old'])==r['count']; text=text.replace(r['old'],r['new'])
        assert text.encode()==(ROOT/target).read_bytes()
        assert hashlib.sha256(text.encode()).hexdigest()==value
    report_path.write_bytes((json.dumps(dict(work_package='WP-1386',passed=True,
        sources_sha256=sources,outputs_sha256=outputs,replacements=edits,
        generated_tools_reconstructed=4),indent=2)+'\n').encode())
    print('WP1386_NATIVE_TOOLS_RECONSTRUCTED count=4')


if __name__=='__main__': main()
