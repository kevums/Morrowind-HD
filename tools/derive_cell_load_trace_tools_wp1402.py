"""Derive a one-scene-unit build from the audited WP1400 restoration workflow."""
import ast
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rows=[]
    common=[('1400','1402'),('menu_focus','cell_load_trace'),('menu-focus','cell-load-trace')]
    def derive(source,destination,changes=()):
        text=(ROOT/source).read_text(); applied=[]
        for old,new in common+list(changes):
            count=text.count(old)
            if not count and (old,new) in common: continue
            assert count,(source,old)
            text=text.replace(old,new); applied.append(dict(old=old,new=new,count=count))
        path=ROOT/destination
        if path.exists(): assert path.read_bytes()==text.encode(),destination
        else: path.write_bytes(text.encode())
        if path.suffix=='.py': ast.parse(text)
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=destination,
            output_sha256=digest(path),changes=applied))
    host_changes=[('actual_controller_handler_tested','actual_trace_writer_tested'),
        ('control_restored_focus_mismatch_reproduced','original_operations_retained'),
        ('candidate_restored_focus_navigation_correct','bounded_first_interior_trace')]
    derive('tools/control_menu_focus_wp1400.py','tools/control_cell_load_trace_wp1402.py',[
        ('native menu consumer before changing focus selection','native scene consumer before adding loader diagnostics')])
    derive('tools/compile_menu_focus_wp1400.py','tools/compile_cell_load_trace_wp1402.py',host_changes+[
        ('Compile the menu focus correction','Compile bounded cell-load diagnostics'),
        ("    units=copy.deepcopy(base['units'])", "    helper=watch(m['helper'],m['helper_sha256'])\n    watch(m['retained_helper'],m['helper_sha256'])\n    units=copy.deepcopy(base['units'])"),
        ("            assert deps==set(previous), 'Menu focus must not change the dependency set'",
         "            assert set(previous)<=deps, 'No retained dependency may disappear'\n"
         "            assert str(helper) in deps"),
        ('                elif p in previous: assert h==previous[p],p',
         "                elif p in previous: assert h==previous[p],p\n"
         "                else:\n"
         "                    assert p==str(helper) or p.startswith('/home/kevums/.local/ps3dev-'),p\n"
         "                    watch(p,h)"),
    ])
    derive('tools/build_menu_focus_wp1400.py','tools/build_cell_load_trace_wp1402.py',[
        ('Link the menu focus correction while retaining the shipped v2.47 image.',
         'Link cell-load diagnostics while retaining the shipped WP1400 image.'),
        ("    report.update(png14_host_result=str(version_path)",
         "    helper=watch(manifest['retained_helper'],manifest['helper_sha256'])\n"
         "    report['retained_root_controls'][manifest['helper']]=dict(path=str(helper),sha256=digest(helper))\n"
         "    report.update(png14_host_result=str(version_path)"),
    ])
    derive('tools/audit_menu_focus_wp1400.py','tools/audit_cell_load_trace_wp1402.py',host_changes+[
        ('Audit the menu focus consumer','Audit the cell-load diagnostic consumer'),
        ("    expected_root=dict(base['retained_root_controls'])",
         "    expected_root=dict(base['retained_root_controls'])\n"
         "    helper=watch(m['retained_helper'],m['helper_sha256'])\n"
         "    watch(m['helper'],m['helper_sha256'])\n"
         "    expected_root[m['helper']]=dict(path=str(helper),sha256=digest(helper))"),
        ("        assert set(a)==set(b), 'Menu focus must not change the dependency set'",
         "        assert set(a)<=set(b) and m['helper'] in b\n"
         "        assert all(p==m['helper'] or p.startswith('/home/kevums/.local/ps3dev-') for p in set(b)-set(a))"),
        ('actual_controller_handler_host_tested=True','actual_trace_writer_host_tested=True'),
        ('restored_focus_navigation_correct=True','bounded_cell_load_diagnostics=True'),
    ])
    for kind in ('link','isolate'):
        derive(f'scripts/{kind}-menu-focus-wp1400.sh',f'scripts/{kind}-cell-load-trace-wp1402.sh')
    derive('tools/isolate_menu_focus_wp1400.py','tools/isolate_cell_load_trace_wp1402.py',[
        ("'w1375_new_game_trace'):","'w1375_new_game_trace','w1402_cell_load_trace'):"),
    ])
    derive('tools/verify_menu_focus_isolation_wp1400.py','tools/verify_cell_load_trace_isolation_wp1402.py',[
        ('MENU_FOCUS','CELL_LOAD_TRACE'),('MENU-FOCUS','CELL-LOAD-TRACE'),
        ("'openmw_ps3_w1375_new_game_trace.txt'):","'openmw_ps3_w1375_new_game_trace.txt', 'openmw_ps3_w1402_cell_load_trace.txt'):"),
    ])
    output=ROOT/'reports/input/wp1402-native-tool-derivation-v1.json'; assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1402',passed=True,derivations=rows),indent=2)+'\n').encode())
    print('WP1402_NATIVE_TOOLS_DERIVED count='+str(len(rows)))


if __name__=='__main__': main()
