"""Derive the normal-menu observation and private incremental hardware package."""
import ast
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    rows=[]
    def derive(src,dst,edits=()):
        before=(ROOT/src).read_bytes(); s=before.decode(); changes=[]
        for a,b in [('1426','1427'),('ground-query','bullet-sweep'),('ground_query','bullet_sweep'),
                    ('prepare_bullet_sweep_trace_wp1427','prepare_bullet_sweep_wp1427'),('02.57','02.58'),('v2.57','v2.58')]+list(edits):
            n=s.count(a)
            if not n: continue
            s=s.replace(a,b); changes.append(dict(old=a,new=b,count=n))
        if dst.endswith('.py'): ast.parse(s)
        p=ROOT/dst; assert not p.exists(); p.write_bytes(s.encode())
        rows.append(dict(source=src,source_sha256=hashlib.sha256(before).hexdigest(),target=dst,target_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),changes=changes))
    derive('tools/prepare_ground_query_runtime_wp1426.py','tools/prepare_bullet_sweep_runtime_wp1427.py',[
      ('wp1425-player-placement-hardware-v1','wp1426-ground-query-hardware-v1'),
      ("('1372|1374|1375|1402|1412|1413|1427')","('1372|1374|1375|1402|1412|1413|1426|1427')")])
    derive('tools/review_ground_query_runtime_wp1426.py','tools/review_bullet_sweep_runtime_wp1427.py',[
      ("ground=[s for s in spans if s['script']=='bullet_sweep']", "ground=[s for s in spans if s['script']=='ground_query']"),
      ("    placement=[s for s in spans", """    bullet=[]; bullet_stack=[]; bullet_spans=[]
    for line in read(E/'openmw_ps3_w1427_bullet_sweep.txt').decode().splitlines():
        r=dict(p.split('=',1) for p in line.split()[1:]); bullet.append(r)
        assert int(r['sequence'])==len(bullet) and r['lost']==r['dropped']=='0'
        if r['event']=='begin':
            assert r['parent']==(bullet_stack[-1]['span'] if bullet_stack else '0')
            bullet_stack.append(r)
        else:
            b=bullet_stack.pop(); assert r['span']==b['span'] and r['result']=='1'
            bullet_spans.append(dict(phase=r['phase'],detail=r['script'],seconds=(int(r['sampled_us'])-int(b['sampled_us']))/1e6))
    assert not bullet_stack and bullet[-1]['phase']=='startup' and bullet[-1]['result']=='1'
    phases={r['phase'] for r in bullet}
    assert {'stack_available','query_shape','sweep_enter','profile_hook','sweep_velocity','temporal_aabb',
        'sweep_callback_setup','sweep_broadphase','dbvt_thread_index','dbvt_tree_0','dbvt_tree_1','candidate_object','object_query'}<=phases
    placement=[s for s in spans"""),
      ('checks.update(all_bullet_sweep_phases=', 'checks.update(bullet_trace_complete=True,bullet_internal_phases_verified=True,all_bullet_sweep_phases='),
      ('placement_spans=placement,','bullet_records=len(bullet),bullet_spans=bullet_spans,placement_spans=placement,')])
    common=[('wp1425-player-placement-hardware-v1','wp1426-ground-query-hardware-v1'),
        ('wp1425-hardware-package.json','wp1426-hardware-package.json'),
        ('1bbf49e45b4bad1befb8eb91a1648c24d0e98a50305e58046b00a43fbef7a4ad','5eb112c29cdde38ed06f815f16ac89d6cbd94b739a6c791f915b3dbb488361a5'),
        ('WP1425','WP1426')]
    derive('tools/package_ground_query_wp1426.py','tools/package_bullet_sweep_wp1427.py',common+[
        ('==(3,51)','==(7,53)'),('controlled_game_objects=54,rebuilt_game_objects=3,retained_game_objects=51','controlled_game_objects=60,rebuilt_game_objects=7,retained_game_objects=53'),
        ('New Game ground query diagnostic','New Game Bullet sweep diagnostic')])
    derive('tools/audit_ground_query_package_wp1426.py','tools/audit_bullet_sweep_package_wp1427.py',[
        ('wp1425-player-placement.enabled','wp1426-ground-query.enabled'),('wp1425','wp1426')])
    for src,dst in [
      ('config/param-openmw-wp1426-ground-query.xml','config/param-openmw-wp1427-bullet-sweep.xml'),
      ('scripts/package-ground-query-wp1426.sh','scripts/package-bullet-sweep-wp1427.sh'),
      ('scripts/close-ground-query-package-wp1426.ps1','scripts/close-bullet-sweep-package-wp1427.ps1')]: derive(src,dst)
    derive('tools/seal_ground_query_wp1426.py','tools/seal_bullet_sweep_wp1427.py',[
      ('bullet-sweep-host-v1','bullet-sweep-host-v2'),
      ("'overlays/openmw-0.51.0', 'tests/fixtures'","'overlays/openmw-0.51.0', 'overlays/bullet-3.17', 'tests/fixtures'")])
    p=ROOT/'reports/input/wp1427-delivery-tool-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1427',derivations=rows),indent=2)+'\n').encode())
if __name__=='__main__': main()
