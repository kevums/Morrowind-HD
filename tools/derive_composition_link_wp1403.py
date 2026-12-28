"""Retain WP1402 native link/isolation checks for the reviewed renderer object."""
import ast
import json
from pathlib import Path

from prepare_composition_order_wp1403 import ROOT, digest


def main():
    rows=[]
    common=[('1402','1403'),('cell_load_trace','composition_order'),('cell-load-trace','composition-order')]
    def derive(source,destination,changes=()):
        text=(ROOT/source).read_text(); applied=[]
        for old,new in common+list(changes):
            count=text.count(old)
            if not count and (old,new) in common: continue
            assert count,(source,old)
            text=text.replace(old,new); applied.append(dict(old=old,new=new,count=count))
        path=ROOT/destination
        assert not path.exists(),str(path)
        path.write_bytes(text.encode())
        if path.suffix=='.py': ast.parse(text)
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=destination,
            output_sha256=digest(path),changes=applied))
    review='''    review_path=ROOT/'reports/renderer/wp1403-composition-order-review-v1.json'
    review=read(review_path,'2a25f44750284ddf50ec01b1204682869f910eba1c1402529561ce9f2b8e7667')
    assert review['verification_passed'] and review['baseline_sha256']==BASE_SHA
    for p,h in review['checked_files_sha256'].items(): watch(p,h)
'''
    derive('tools/build_cell_load_trace_wp1402.py','tools/build_composition_order_wp1403.py',[
        ('Link cell-load diagnostics while retaining the shipped WP1400 image.',
         'Link the reviewed composition order while retaining the WP1402 loader diagnostics.'),
        ("    base = read(BASE, BASE_SHA)\n", "    base = read(BASE, BASE_SHA)\n"+review),
        ("    helper=watch(manifest['retained_helper'],manifest['helper_sha256'])\n"
         "    report['retained_root_controls'][manifest['helper']]=dict(path=str(helper),sha256=digest(helper))\n",''),
    ])
    derive('tools/audit_cell_load_trace_wp1402.py','tools/audit_composition_native_wp1403.py',[
        ('Audit the cell-load diagnostic consumer','Audit the composition ordering consumer'),
        ("    base=read(BASE,BASE_SHA)\n", "    base=read(BASE,BASE_SHA)\n"+review),
        ("    helper=watch(m['retained_helper'],m['helper_sha256'])\n"
         "    watch(m['helper'],m['helper_sha256'])\n"
         "    expected_root[m['helper']]=dict(path=str(helper),sha256=digest(helper))\n",''),
        ("        assert set(a)<=set(b) and m['helper'] in b\n"
         "        assert all(p==m['helper'] or p.startswith('/home/kevums/.local/ps3dev-') for p in set(b)-set(a))",
         "        assert set(a)==set(b), 'Composition ordering must not change dependencies'"),
        ("'host_tests_passed','asan_ubsan','bounded_first_interior_trace',\n"
         "        'actual_trace_writer_tested','original_operations_retained','class_layout_unchanged','desktop_preprocessed_tokens_unchanged'",
         "'host_tests_passed','asan_ubsan','actual_composition_bodies_tested',\n"
         "        'unchanged_outside_composition_bind_and_texture','class_layout_unchanged',\n"
         "        'control_ordering_violation_detected','candidate_patch_before_bind'"),
        ('actual_trace_writer_host_tested=True','actual_composition_bodies_host_tested=True'),
        ('bounded_cell_load_diagnostics=True','composition_patch_before_bind=True,cell_load_diagnostics_retained=True'),
        ('derive_composition_order_tools_wp1403.py','derive_composition_link_wp1403.py'),
        ('wp1403-native-tool-derivation-v1.json','wp1403-link-tool-derivation-v1.json'),
        ("    symbols=subprocess.check_output(",
         "    for name in ('w1372_rsx_wait_trace','w1374_gpu_progress','w1375_new_game_trace','w1402_cell_load_trace'):\n"
         "        assert ('/dev_hdd0/tmp/openmw_ps3_'+name+'.txt').encode()+b'\\0' in raw.read_bytes()\n"
         "    symbols=subprocess.check_output("),
    ])
    for kind in ('link','isolate'):
        derive(f'scripts/{kind}-cell-load-trace-wp1402.sh',f'scripts/{kind}-composition-order-wp1403.sh')
    derive('tools/isolate_cell_load_trace_wp1402.py','tools/isolate_composition_order_wp1403.py',[
        ('w1403_composition_order','w1402_cell_load_trace'),
    ])
    derive('tools/verify_cell_load_trace_isolation_wp1402.py','tools/verify_composition_order_isolation_wp1403.py',[
        ('CELL_LOAD_TRACE','COMPOSITION_ORDER'),('CELL-LOAD-TRACE','COMPOSITION-ORDER'),
        ('w1403_composition_order','w1402_cell_load_trace'),
    ])
    output=ROOT/'reports/input/wp1403-link-tool-derivation-v1.json'; assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1403',passed=True,derivations=rows),indent=2)+'\n').encode())
    print('WP1403_LINK_TOOLS_DERIVED count='+str(len(rows)))


if __name__=='__main__': main()
