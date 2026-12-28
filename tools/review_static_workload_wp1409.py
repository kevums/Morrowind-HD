"""Check residency histories and compare sufficiently sampled identical draw-count cohorts."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import statistics

from assess_map_menu_wp1355 import records


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control',type=Path,required=True)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--comparison',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists()
    checked={}

    def read(path,expected=None):
        path=Path(path).resolve(strict=True)
        raw=path.read_bytes(); value=hashlib.sha256(raw).hexdigest()
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value
        return raw

    comparison=json.loads(read(args.comparison))
    assert comparison['matched_fixture_and_schedule']
    reviews=[json.loads(read(path,comparison['checked_files_sha256'][str(path.resolve())]))
        for path in (args.control,args.candidate)]
    assert [r['role'] for r in reviews]==['control','candidate']
    workloads=[]; residency=[]
    for review in reviews:
        assert review['scoped_checks_passed'] and review['ai_toggle_requested']
        root=Path(review['evidence'])
        tty_path=root/'TTY.log'
        tty=read(tty_path,review['checked_files_sha256'][str(tty_path)]).decode('utf-8-sig')
        updates=records(tty,'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
        retires=records(tty,'OPENMW_PS3_EXTERIOR_RESIDENCY_RETIRE')
        assert updates
        residency.append(dict(update_samples=len(updates),retired=sum(int(r['retired']) for r in updates),
            explicit_retirements=retires,final_residents=int(updates[-1]['residents']),
            final_dormant=int(updates[-1]['dormant']),
            geometry_cleared=sum(int(r['native_geometry_cleared']) for r in updates),
            textures_cleared=sum(int(r['native_textures_cleared']) for r in updates),
            player_positions=sorted({(r['player_x'],r['player_y']) for r in updates})))
        leaves=defaultdict(list)
        for row in records(tty,'OPENMW_PS3_WP1338_LEAF_PHASES'):
            assert row['valid']=='1' and row['active']=='0'
            leaves[int(row['osg_frame'])].append(row)
        work={int(r['frame']):r for r in records(tty,'OPENMW_PS3_WP1336_RENDER_WORK')}
        engine={int(r['frame']):r for r in records(tty,'OPENMW_PS3_WP1335_ENGINE_PHASE')}
        groups={}
        for name,group in review['groups'].items():
            cohorts=defaultdict(list)
            for f in group['frames']:
                assert f in leaves and f in work and f in engine
                leaf=leaves[f]; w=work[f]; e=engine[f]
                assert w['valid']=='1' and w['active_scopes']=='0'
                key=tuple([sum(int(r[k]) for r in leaf) for k in
                    ('leaves','route_entries','geometry_entries','sink_emit_entries')]+
                    [int(w[k]) for k in ('world_callback_calls','shader_dispatch_calls','resource_emit_calls','ui_submit_calls')])
                cohorts[key].append(dict(frame=f,bindings_lighting_view_us=sum(int(r[k]) for r in leaf
                    for k in ('bindings_us','lighting_us','view_us')),
                    leaf_total_us=sum(int(r['total_us']) for r in leaf),world_callback_us=int(w['world_callback_us']),
                    engine_total_us=int(e['total_us'])))
            groups[name]=cohorts
        workloads.append(groups)
    histories_match=(residency[0]['final_residents'],residency[0]['final_dormant'],residency[0]['player_positions'])==(
        residency[1]['final_residents'],residency[1]['final_dormant'],residency[1]['player_positions'])
    no_retirements_or_clears=all(not r['retired'] and not r['explicit_retirements']
        and not r['geometry_cleared'] and not r['textures_cleared'] for r in residency)
    results={}
    for name in workloads[0]:
        common=set(workloads[0][name]) & set(workloads[1][name])
        eligible=[key for key in common if min(len(w[name][key]) for w in workloads)>=20]
        # Select by common sample support only, never by the measured timing.
        eligible.sort(key=lambda key:(-min(len(w[name][key]) for w in workloads),key))
        row=dict(common_shapes=len(common),eligible_shapes=len(eligible),minimum_samples_per_run=20)
        if eligible:
            key=eligible[0]; samples=[w[name][key] for w in workloads]
            fields=('bindings_lighting_view_us','leaf_total_us','world_callback_us','engine_total_us')
            medians=[{k:statistics.median(r[k] for r in rows) for k in fields} for rows in samples]
            row.update(workload=list(key),samples=[len(r) for r in samples],
                accepted_frames=[[r['frame'] for r in rows] for rows in samples],
                excluded_samples=[sum(len(v) for v in w[name].values())-len(w[name][key]) for w in workloads],
                timings={k:dict(control=medians[0][k],candidate=medians[1][k],
                    change_percent=100*(medians[1][k]/medians[0][k]-1)) for k in fields})
        results[name]=row
    read(__file__)
    out=dict(work_package='WP-1409',display_profile=comparison['display_profile'],
        static_fixture_requested=True,ai_state_read_directly=False,residency=residency,
        final_residency_matches=histories_match,no_retirements_or_cache_clears=no_retirements_or_clears,
        groups=results,paired_runs=1,hardware_fps_verified=False,
        interpretation='Identical count cohorts within one fixed-actor interpreter pair; '
            'selection uses sample support only. Counts alone do not prove identical per-draw geometry. '
            'Inclusive scopes overlap; timings are not physical PS3 FPS or whole-game performance.',
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(out,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in out.items() if k not in ('checked_files_sha256','groups')},indent=2))
    for name,row in results.items():
        print(name,'samples='+str(row.get('samples',[])),'timings='+str(row.get('timings',{})))


if __name__=='__main__': main()
