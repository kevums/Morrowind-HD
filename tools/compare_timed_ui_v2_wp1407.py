"""Compare closed, matched UI observations without deriving physical FPS."""
import argparse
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
        assert expected is None or expected == value, str(path)
        checked[str(path)] = value
        return raw

    def load(path):
        return json.loads(read(path))

    reviews = [load(args.control), load(args.candidate)]
    assert [r['role'] for r in reviews] == ['control', 'candidate']
    for review in reviews:
        assert review['closed_and_audited'] and review['scoped_checks_passed']
        for path, value in review['checked_files_sha256'].items():
            read(path, value)
    assert reviews[0]['display_profile'] == reviews[1]['display_profile']
    roots = [Path(r['evidence']) for r in reviews]
    for name in ('selected-INPUTCFG', 'effective-config.yml'):
        assert read(roots[0]/name) == read(roots[1]/name), name
    control_sfo, candidate_sfo = [read(root/'selected-PARAM.SFO') for root in roots]
    assert control_sfo.count(b'OPENMWPS3-W1403') == candidate_sfo.count(b'OPENMWPS3-W1406') == 1
    assert control_sfo.replace(b'OPENMWPS3-W1403', b'OPENMWPS3-W1406') == candidate_sfo
    command_fields = ('kind', 'scheduled_seconds', 'command_sha256')
    assert [[{k: row[k] for k in command_fields} for row in r['commands']] for r in reviews][0] == [
        {k: row[k] for k in command_fields} for row in reviews[1]['commands']]
    payloads = []
    owners = []
    for root in roots:
        audit = load(root/'post-run-payload-audit.json')
        assert audit['passed'] and audit['selected_rpcs3_stopped']
        payloads.append({row['path'].replace('.w1403of', '.private').replace('.w1406of', '.private'):
                         row['package_sha256'] for row in audit['payloads']})
        owners.append(audit['owner_files'])
    assert owners[0] == owners[1]
    assert payloads[0].keys() == payloads[1].keys()
    differences = [name for name in payloads[0] if payloads[0][name] != payloads[1][name]]
    assert differences == ['USRDIR/EBOOT.BIN'], differences
    comparisons = {}
    for name in ('before_inventory', 'inventory_open', 'after_inventory'):
        rows = [r['groups'][name] for r in reviews]
        if name == 'inventory_open':
            assert all(r['samples'] >= 20 for r in rows)
            assert set(rows[0]['ui_call_histogram']) == set(rows[1]['ui_call_histogram']) == {'554'}
            assert rows[0]['median_ui_cache']['batches'] == rows[1]['median_ui_cache']['batches'] == 553
        phases = {}
        for section in ('median_render_us', 'median_engine_us'):
            phases[section] = {key: dict(control=rows[0][section][key], candidate=rows[1][section][key],
                change_percent=(rows[1][section][key]/rows[0][section][key]-1)*100
                    if rows[0][section][key] else None) for key in rows[0][section]}
        distribution = []
        for root, row in zip(roots, rows):
            frames = set(row['frames'])
            work = records(read(root/'TTY.log').decode('utf-8-sig'), 'OPENMW_PS3_WP1336_RENDER_WORK')
            values = sorted(int(r['ui_submit_us']) for r in work if int(r['frame']) in frames)
            assert len(values) == row['samples']
            distribution.append(dict(samples=len(values), minimum=min(values), maximum=max(values),
                median=statistics.median(values), quartiles=statistics.quantiles(values, n=4, method='inclusive')))
        comparisons[name] = dict(control_samples=rows[0]['samples'], candidate_samples=rows[1]['samples'],
            control_ui_calls=rows[0]['ui_call_histogram'], candidate_ui_calls=rows[1]['ui_call_histogram'],
            control_ui_cache=rows[0]['median_ui_cache'], candidate_ui_cache=rows[1]['median_ui_cache'],
            ui_us_distribution=distribution, **phases)
    read(__file__)
    result = dict(work_package='WP-1407', display_profile=reviews[0]['display_profile'],
        matched_fixture_and_schedule=True, selected_sfo_only_difference='OPENMWPS3-W1403 -> OPENMWPS3-W1406',
        normalized_payload_differences=differences, comparisons=comparisons,
        paired_runs=1, interpretation='Observed CPU timings in one matched RPCS3 interpreter pair; not physical PS3 FPS.',
        overlapping_scopes_not_additive=True, visual_acceptance_separate=True, hardware_fps_verified=False,
        generic_session_gates=[r['generic_session_gate_passed'] for r in reviews], checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(comparisons['inventory_open'], indent=2))


if __name__ == '__main__':
    main()
