"""Freeze packaging tools to the completed WP1402 diagnostic executable."""
import ast
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    seal_path=ROOT/'reports/input/wp1402-completion-seal-v1.json'
    seal=json.loads(seal_path.read_bytes())
    assert seal['candidate_sealed'] and seal['native_session_closed']
    rows=[]
    common=[('1400','1402'),('menu_focus','cell_load_trace'),('menu-focus','cell-load-trace'),
        ('02.48','02.49'),('v2.48','v2.49'),('Menu Focus','Cell Load Trace'),
        ('wp1385-controller-hardware-v1','wp1400-menu-focus-hardware-v1'),
        ('4a435b3bcb947bf138dcc46d0198614806e25186106d9c2d6fc7204e6cc25780',seal['isolated_eboot_sha256']),
        ('5300e5b7a7237c64ebf03f858d878209e5bb4dfa90e2976f2f76c206327ba0da',
         '7b678db77afbec7a8d5153b8d785f6195561b80a45a72f1d963a0e15cbfc79be')]
    def derive(source,destination,changes=()):
        text=(ROOT/source).read_text(); applied=[]
        for old,new in common+list(changes):
            count=text.count(old)
            if not count and (old,new) in common: continue
            assert count,(source,old)
            text=text.replace(old,new); applied.append(dict(old=old,new=new,count=count))
        path=ROOT/destination; assert not path.exists(); path.write_bytes(text.encode())
        if path.suffix=='.py': ast.parse(text)
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=destination,
            output_sha256=digest(path),changes=applied))
    derive('tools/package_menu_focus_hardware_wp1400.py','tools/package_cell_load_trace_hardware_wp1402.py',[
        ('661134879b1375476ca06ac98b879c4e924687dfb739397d0b934faf6bc895dc',seal['native_audit_sha256']),
        ('3ddbe075b13361ed8d7ef05c62ad328bd1fc802182ffccaed2e4f57049aefeca',digest(seal_path)),
        ('d585e8ccdeae4de43c0843655adc7a361f752197ccd1f3e1605cc153f06d173d',seal['native_identity_sha256']),
        ('restored_focus_navigation_correct','bounded_cell_load_diagnostics'),
        ('WP1401 interrupted before menu test','Bounded cell-load diagnostic; runtime validation pending'),
        ('menu focus and retained map/save fixes','bounded cell-load trace and retained map/save fixes'),
    ])
    derive('tools/audit_menu_focus_hardware_wp1400.py','tools/audit_cell_load_trace_hardware_wp1402.py',[
        ('USRDIR/openmw/wp1385-controller-release.enabled','USRDIR/openmw/wp1400-menu-focus.enabled'),
    ])
    derive('config/param-openmw-wp1400-menu-focus.xml','config/param-openmw-wp1402-cell-load-trace.xml')
    output=ROOT/'reports/input/wp1402-package-tool-derivation-v1.json'; assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1402',derivations=rows,
        native_seal_sha256=digest(seal_path)),indent=2)+'\n').encode())
    print('WP1402_PACKAGE_TOOLS_FROZEN count='+str(len(rows)))


if __name__=='__main__': main()
