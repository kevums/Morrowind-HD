"""Derive the bounded observation and update packaging for WP1426."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MANIFEST='1bbf49e45b4bad1befb8eb91a1648c24d0e98a50305e58046b00a43fbef7a4ad'

def main():
    rows=[]
    def derive(src,dst,edits=()):
        before=(ROOT/src).read_bytes(); text=before.decode(); changes=[]
        common=[('1425','1426'),('player-placement','ground-query'),('player_placement','ground_query'),
                ('02.56','02.57'),('v2.56','v2.57')]
        for a,b in common+list(edits):
            n=text.count(a)
            if not n and (a,b) in common: continue
            assert n,(src,a)
            text=text.replace(a,b); changes.append(dict(old=a,new=b,count=n))
        if dst.endswith('.py'): ast.parse(text)
        p=ROOT/dst
        if p.exists(): assert p.read_bytes()==text.encode(), str(p)
        else: p.write_bytes(text.encode())
        rows.append(dict(source=src,source_sha256=hashlib.sha256(before).hexdigest(),target=dst,
            target_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),changes=changes))
    derive('tools/prepare_player_placement_runtime_wp1425.py','tools/prepare_ground_query_runtime_wp1426.py',[
        ('wp1423-save-preview-hardware-v1','wp1425-player-placement-hardware-v1')])
    derive('tools/review_player_placement_runtime_wp1425.py','tools/review_ground_query_runtime_wp1426.py',[
        ("placement=[s for s in spans if s['script']=='ground_query']", "placement=[s for s in spans if s['script']=='player_placement']\n    ground=[s for s in spans if s['script']=='ground_query']\n    ground_phases={'physics_actor_lookup','physics_probe_flags','physics_movement_solver','solver_actor_offset','solver_find_ground','solver_ground_flag','solver_floor_ray','sweep_setup','bullet_convex_sweep','ground_sweep_helper'}"),
        ('checks.update(exact_ordered_new_game_stages=', 'checks.update(all_ground_query_phases=ground_phases<={s[\'phase\'] for s in ground},\n        all_ground_query_spans_successful=bool(ground) and all(s[\'result\']==1 for s in ground),\n        exact_ordered_new_game_stages='),
        ('placement_spans=placement,startup_records=', 'placement_spans=placement,ground_query_spans=ground,startup_records=')])
    common=[('wp1423-save-preview-hardware-v1','wp1425-player-placement-hardware-v1'),
        ('wp1423-hardware-package.json','wp1425-hardware-package.json'),
        ('ed88eed6a4c9272dbd4ba16085be8434c9d2d4b2ee001090b0ff844d259623f6',MANIFEST),
        ('WP1423','WP1425')]
    derive('tools/package_player_placement_wp1425.py','tools/package_ground_query_wp1426.py',common+[
        ('==(1,51)','==(3,51)'),('controlled_game_objects=52,rebuilt_game_objects=1','controlled_game_objects=54,rebuilt_game_objects=3'),
        ('New Game player placement diagnostic','New Game ground query diagnostic')])
    derive('tools/audit_player_placement_package_wp1425.py','tools/audit_ground_query_package_wp1426.py',[
        ('wp1423-save-preview.enabled','wp1425-player-placement.enabled'),('wp1423','wp1425')])
    derive('config/param-openmw-wp1425-player-placement.xml','config/param-openmw-wp1426-ground-query.xml')
    derive('scripts/package-player-placement-wp1425.sh','scripts/package-ground-query-wp1426.sh')
    derive('scripts/close-player-placement-package-wp1425.ps1','scripts/close-ground-query-package-wp1426.ps1')
    derive('tools/seal_player_placement_wp1425.py','tools/seal_ground_query_wp1426.py')
    p=ROOT/'reports/input/wp1426-delivery-tool-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1426',derivations=rows),indent=2)+'\n').encode())
    print('WP1426_DELIVERY_TOOLS_DERIVED')

if __name__=='__main__': main()
