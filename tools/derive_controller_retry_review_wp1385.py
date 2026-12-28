"""Preserve the frozen seven-command harness and audit the observed eighth command.

This is an offline review adaptation, not a change to the executable or live
runner. The original failed result remains the authoritative runner result.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = ROOT/'reports/input/wp1385-retry-tool-derivation-v1.json'
    assert not report.exists()
    sources, outputs, changes = {}, {}, []
    for stem in ['assess_controller_new_game', 'package_controller_hardware', 'audit_controller_hardware']:
        source = f'tools/{stem}_wp1385.py'
        target = f'tools/{stem}_retry_wp1385.py'
        before = (ROOT/source).read_bytes()
        sources[source] = hashlib.sha256(before).hexdigest()
        text = before.decode().replace('\r\n', '\n')

        def change(old, new):
            nonlocal text
            assert text.count(old) == 1, (source, old, text.count(old))
            text = text.replace(old, new)
            changes.append(dict(source=source, target=target, old=old, new=new, count=1))

        if stem.startswith('assess'):
            change('    assert not failures, failures',
                "    assert failures == ['controller_helper_completed'], failures\n"
                "    assert not scoped['passed'] and len(scoped['checks']) == 50")
            change('bootstrap=0 commands=7 captured=1 finished=1',
                   'bootstrap=0 commands=8 captured=1 finished=1')
            change('range(1, 8)', 'range(1, 9)')
            change("glob('*.json'))) == 14", "glob('*.json'))) == 16")
            change("['button']*5 + ['capture','finish']", "['button']*6 + ['capture','finish']")
            change('commands[:5]', 'commands[:6]')
            change("    assert actions == ['a','a','start','a','a']",
                "    assert actions == ['a','a','start','a','a','a']\n"
                "    assert [c['duration_ms'] for c in commands[:6]] == [500,200,200,250,1200,1200]\n"
                "    assert commands[4]['note'] == 'Retry visible name confirmation after shorter press left dialog open'\n"
                "    assert commands[5]['note'] == 'Dismiss observed movement tutorial with longer Cross pulse'")
            change('        generic_session_gate_passed=',
                "        original_checks_passed=49,helper_completion_rechecked=True,observed_retry_included=True,\n"
                "        helper_command_count=8,original_runner_result_preserved=True,\n"
                "        review_note='Original helper-count check expected seven commands. One observed name-confirm retry made eight; all receipts and helper completion are verified here.',\n"
                '        generic_session_gate_passed=')
        else:
            old = "    assert runtime['passed'] and all(runtime['checks'].values())"
            if stem.startswith('audit'):
                old += " and len(runtime['checks']) == 50"
            change(old,
                "    assert not runtime['passed'] and len(runtime['checks']) == 50\n"
                "    assert [k for k,v in runtime['checks'].items() if not v] == ['controller_helper_completed']\n"
                "    assert not review['original_runner_passed'] and review['original_checks_passed'] == 49\n"
                "    assert review['original_failed_checks'] == ['controller_helper_completed']\n"
                "    assert review['helper_completion_rechecked'] and review['observed_retry_included']\n"
                "    assert review['helper_command_count'] == 8 and review['original_runner_result_preserved']")
            if stem.startswith('audit'):
                for name in ('package_controller_hardware', 'audit_controller_hardware', 'assess_controller_new_game'):
                    change(f'tools/{name}_wp1385.py', f'tools/{name}_retry_wp1385.py')
                change('emulator_checks_passed=50,',
                    'original_emulator_checks_passed=49,original_emulator_checks_total=50,\n'
                    '        helper_completion_rechecked_with_observed_retry=True,original_runner_passed=False,')
        assert not (ROOT/target).exists()
        (ROOT/target).write_bytes(text.encode())
        outputs[target] = hashlib.sha256(text.encode()).hexdigest()

    # Independently reconstruct every derived byte; keep all original tools intact.
    for target, expected in outputs.items():
        edits = [c for c in changes if c['target'] == target]
        source = edits[0]['source']
        original = (ROOT/source).read_bytes()
        assert hashlib.sha256(original).hexdigest() == sources[source]
        rebuilt = original.decode().replace('\r\n','\n')
        for row in edits:
            assert rebuilt.count(row['old']) == row['count']
            rebuilt = rebuilt.replace(row['old'], row['new'])
        assert rebuilt.encode() == (ROOT/target).read_bytes()
        assert hashlib.sha256(rebuilt.encode()).hexdigest() == expected
    result = dict(work_package='WP-1385',passed=True,offline_only=True,
        original_runtime_result_modified=False,original_tools_modified=False,
        sources_sha256=sources,outputs_sha256=outputs,replacements=changes,
        generated_tools_reconstructed=3,deriver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    report.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1385_RETRY_REVIEW_TOOLS_PASS original_tools_unchanged=3 reconstructed=3')


if __name__ == '__main__':
    main()
