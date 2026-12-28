"""Compare closed, identically configured world leaves with inclusive timings kept separate."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import statistics

from assess_map_menu_wp1355 import records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return raw

    def load(path): return json.loads(read(path))

    reviews = [load(args.control), load(args.candidate)]
    assert [r['role'] for r in reviews] == ['control', 'candidate']
    assert all(r['closed_and_audited'] and r['scoped_checks_passed'] for r in reviews)
    for review in reviews:
        for path, value in review['checked_files_sha256'].items(): read(path, value)
    assert reviews[0]['display_profile'] == reviews[1]['display_profile']
    roots = [Path(r['evidence']) for r in reviews]
    for name in ('selected-INPUTCFG', 'effective-config.yml'):
        assert read(roots[0]/name) == read(roots[1]/name), name
    before, after = [read(root/'selected-PARAM.SFO') for root in roots]
    assert before.count(b'OPENMWPS3-W1406') == after.count(b'OPENMWPS3-W1408') == 1
    assert before.replace(b'OPENMWPS3-W1406', b'OPENMWPS3-W1408') == after
    commands = [[{k: row[k] for k in ('kind', 'scheduled_seconds', 'command_sha256')}
                 for row in r['commands']] for r in reviews]
    assert commands[0] == commands[1]
    payloads, owners, leaf_frames, render_frames, engine_frames, extraction = [], [], [], [], [], []
    for root in roots:
        audit = load(root/'post-run-payload-audit.json')
        assert audit['passed'] and audit['selected_rpcs3_stopped']
        payloads.append({r['path'].replace('.w1406of', '.private').replace('.w1408of', '.private'):
                         r['package_sha256'] for r in audit['payloads']})
        owners.append(audit['owner_files'])
        tty = read(root/'TTY.log').decode('utf-8-sig')
        by_frame = defaultdict(list)
        for row in records(tty, 'OPENMW_PS3_WP1338_LEAF_PHASES'):
            assert row['valid'] == '1' and row['active'] == '0'
            phases = [k for k in row if k.endswith('_us') and k != 'total_us']
            assert sum(int(row[k]) for k in phases) == int(row['total_us'])
            by_frame[int(row['osg_frame'])].append(row)
        leaf_frames.append(by_frame)
        render_frames.append({int(r['frame']): r for r in records(tty, 'OPENMW_PS3_WP1336_RENDER_WORK')})
        engine_frames.append({int(r['frame']): r for r in records(tty, 'OPENMW_PS3_WP1335_ENGINE_PHASE')})
        hands = records(tty, 'OPENMW_PS3_FIRST_PERSON_EXTRACTION')
        extraction.append(dict(samples=len(hands), color_leaves=sum(int(r['color_leaves']) for r in hands),
            depth_leaves=sum(int(r['depth_leaves']) for r in hands), unsupported=sum(int(r['unsupported']) for r in hands),
            aborted=sum(int(r['aborted']) for r in hands)))
    assert owners[0] == owners[1] and payloads[0].keys() == payloads[1].keys()
    differences = [k for k in payloads[0] if payloads[0][k] != payloads[1][k]]
    assert differences == ['USRDIR/EBOOT.BIN'], differences
    groups = {}
    for name in ('before_inventory', 'inventory_open', 'after_inventory'):
        summaries = []
        for index, review in enumerate(reviews):
            group = review['groups'][name]
            frames = group['frames']
            assert len(frames) >= (20 if name == 'inventory_open' else 10)
            leaves, work, engine = leaf_frames[index], render_frames[index], engine_frames[index]
            assert all(f in leaves and f in work and f in engine for f in frames)
            assert all(work[f]['valid'] == '1' and work[f]['active_scopes'] == '0' for f in frames)
            assert {len(leaves[f]) for f in frames} == ({2} if review['display_profile'] == 2 else {1})
            totals = [{k: sum(int(r[k]) for r in leaves[f]) for k in
                ('leaves', 'total_us', 'bindings_us', 'lighting_us', 'view_us', 'route_entries',
                 'geometry_entries', 'sink_emit_entries')} for f in frames]
            for row in totals: row['bindings_lighting_view_us'] = row['bindings_us']+row['lighting_us']+row['view_us']
            route_keys = ('world_callback_calls', 'shader_dispatch_calls', 'resource_emit_calls', 'ui_submit_calls')
            hist = Counter(tuple([row[k] for k in ('leaves', 'route_entries', 'geometry_entries', 'sink_emit_entries')]
                + [int(work[f][k]) for k in route_keys]) for f, row in zip(frames, totals))
            summaries.append(dict(samples=len(frames), workload_histogram=[dict(count=n, values=list(k))
                for k,n in sorted(hist.items())],
                leaf_median={k:statistics.median(row[k] for row in totals) for k in totals[0]},
                median_render_us=group['median_render_us'], median_engine_us=group['median_engine_us'],
                median_ui_cache=group['median_ui_cache']))
        matched = {tuple(r['values']) for r in summaries[0]['workload_histogram']} == {
            tuple(r['values']) for r in summaries[1]['workload_histogram']}
        timing = {}
        for section in ('leaf_median', 'median_render_us', 'median_engine_us'):
            timing[section] = {k:dict(control=summaries[0][section][k], candidate=summaries[1][section][k],
                change_percent=100*(summaries[1][section][k]/summaries[0][section][k]-1)
                    if summaries[0][section][k] else None) for k in summaries[0][section] if k.endswith('_us')}
        groups[name] = dict(control=summaries[0], candidate=summaries[1], workload_shapes_match=matched, timings=timing)
    read(__file__)
    result = dict(work_package='WP-1408', display_profile=reviews[0]['display_profile'], paired_runs=1,
        matched_fixture_and_schedule=True, normalized_payload_differences=differences,
        workload_histogram_fields=['leaves','route_entries','geometry_entries','sink_emit_entries',
            'world_callback_calls','shader_dispatch_calls','resource_emit_calls','ui_submit_calls'],
        groups=groups, first_person_extraction=extraction,
        interpretation='One matched RPCS3 interpreter pair; inclusive scopes overlap and are not additive. '
            'Unequal workloads prevent attributing all timing differences to uniform lookup.',
        generic_session_gates=[r['generic_session_gate_passed'] for r in reviews],
        visual_acceptance_separate=True, hardware_fps_verified=False, hardware_freeze_resolved=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({name:dict(workloads_match=row['workload_shapes_match'],
        uniform_phases=row['timings']['leaf_median']['bindings_lighting_view_us'],
        engine_total=row['timings']['median_engine_us']['total_us']) for name,row in groups.items()}, indent=2))


if __name__ == '__main__':
    main()
