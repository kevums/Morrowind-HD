#!/usr/bin/env python3
"""Resolve bounded allocation callers using the exact ELF and closed RPCS3 evidence."""
import argparse
import json
import subprocess
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records
from build_large_alloc_trace_wp1341 import BASELINE_SHA
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = digest(p)
        if expected is not None and h != expected: raise RuntimeError('Evidence changed: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path): return json.loads(check(path).read_bytes())
    native = read(args.native)
    assert native['work_package'] == 'WP-1341' and native['baseline_sha256'] == BASELINE_SHA
    assert native['link_passed'] and native['inputs_unchanged'] and native['diagnostic_only']
    runner = read(args.evidence / 'wp1310-runner-result.json')
    assert runner['work_package'] == 'WP-1341-NEARBY-TOWN'
    assert all(runner[k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored', 'temporary_profile_removed'))
    payload = read(args.evidence / 'post-run-payload-audit.json')
    assert payload['passed'] and payload['payload_count'] == 410 and payload['owner_count'] == 6
    raw = check(args.native.parent / 'openmw-wp1341-v1-raw.elf', native['raw_sha256'])
    check(args.native.parent / 'EBOOT.BIN', runner['expected_eboot_sha256'])
    tty = check(args.evidence / 'TTY.log').read_text()
    rpc = check(args.evidence / 'RPCS3.log').read_text()
    rows = records(tty, 'OPENMW_PS3_WP1341_LARGE_ALLOC')
    begins, ends = {}, {}
    for row in rows:
        assert row['schema'] == '1'
        i = int(row['id'])
        assert 1 <= i <= 64
        if row['event'] == 'begin':
            assert i not in begins
            converted = {k: int(v, 0) if k != 'kind' else v for k, v in row.items() if k not in ('event', 'schema')}
            assert converted['bytes'] >= 1024 * 1024 and 1 <= converted['terrain_frames'] <= 15
            assert converted['kind'] in ('malloc', 'new', 'new_array', 'calloc', 'realloc', 'memalign')
            begins[i] = converted
        else:
            assert row['event'] == 'end' and i in begins and i not in ends
            ends[i] = int(row['result'], 0)
    assert begins and set(begins) == set(range(1, len(begins) + 1))
    sdk_bin = Path(native['link_command'][0]).parent
    resolutions = {}
    for caller in sorted({row['caller'] for row in begins.values()}):
        assert caller >= 4 and caller % 4 == 0
        callsite = caller - 4  # PPU instructions are four bytes; LR is the following instruction.
        addr = subprocess.check_output([str(sdk_bin / 'ppu-addr2line'), '-f', '-C', '-i',
            '-e', str(raw), hex(callsite)], text=True)
        asm = subprocess.check_output([str(sdk_bin / 'ppu-objdump'), '-d',
            '--start-address=' + hex(callsite - 12), '--stop-address=' + hex(caller + 8), str(raw)], text=True)
        resolutions[hex(caller)] = dict(return_address=hex(caller), callsite=hex(callsite),
            addr2line=addr.strip().splitlines(), callsite_disassembly=asm.strip())
    # The trace's frame is the RSX lifecycle count, while engine timing uses
    # the OSG frame stamp. Do not equate those counters. Preserve only the
    # temporal association with the next completed engine record in TTY order.
    following_engine, pending, joined = {}, [], []
    for line in tty.splitlines():
        if line.startswith('OPENMW_PS3_WP1341_LARGE_ALLOC '):
            row = records(line, 'OPENMW_PS3_WP1341_LARGE_ALLOC')[0]
            if row['event'] == 'begin': pending.append(int(row['id']))
        elif line.startswith('OPENMW_PS3_WP1335_ENGINE_PHASE ') and pending:
            row = records(line, 'OPENMW_PS3_WP1335_ENGINE_PHASE')[0]
            converted = {k: float(v) if k == 'simulation_seconds' else int(v) for k, v in row.items()}
            joined.append(dict(converted, preceding_allocation_ids=list(pending)))
            for i in pending: following_engine[i] = converted['sample']
            pending.clear()
    requests = []
    for i, row in sorted(begins.items()):
        row = dict(row, caller_hex=hex(row['caller']), ended=i in ends,
            result_hex=hex(ends[i]) if i in ends else None,
            next_completed_engine_sample_from_tty_order=following_engine.get(i))
        requests.append(row)
    failures = [line for line in rpc.splitlines() if 'CELL_ENOMEM' in line or line.lstrip('\u00b7').startswith('F ')]
    report = dict(work_package='WP-1341', diagnostic_trace_valid=True, requests=len(begins),
        ended_requests=len(ends), record_limit_reached=len(begins) == 64,
        unique_callers=len(resolutions), allocations=requests, resolutions=resolutions,
        following_engine_records=joined, engine_association='TTY order, not equality of RSX and OSG frame counters',
        rpc_memory_or_fatal_lines=failures,
        nested_records_may_describe_one_allocation=True, request_bytes_are_not_summed=True,
        production_baseline='WP-1339', hardware_package_promoted=False,
        performance_improvement_claimed=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1341_TRACE_RESOLVED requests=' + str(len(begins)) + ' callers=' + str(len(resolutions)))
    for caller, result in resolutions.items():
        print(caller + ' ' + ' | '.join(result['addr2line']))


if __name__ == '__main__':
    main()
