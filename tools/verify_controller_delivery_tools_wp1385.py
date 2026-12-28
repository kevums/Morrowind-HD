"""Reconstruct versioned delivery tools and check the staged update's exact differences."""
import hashlib
import json
from pathlib import Path

from audit_hardware_package_wp1362 import sfo_strings

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = ROOT/'reports/input/wp1385-delivery-tool-reconstruction-v1.json'
    assert not target.exists()
    checked = {}
    def read(name,expected=None):
        path = ROOT/name.replace('\\','/')
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        assert expected is None or sha == expected,str(path)
        checked[str(path.relative_to(ROOT))] = sha
        return data
    count = 0
    for name in ['wp1385-new-game-tool-derivation.json','wp1385-package-tool-derivation.json']:
        report = json.loads(read('reports/input/'+name))
        assert len(report['sources_sha256']) == len(report['outputs_sha256'])
        for (source,sha),(destination,output_sha) in zip(report['sources_sha256'].items(),report['outputs_sha256'].items()):
            text = read(source,sha).decode().replace('\r\n','\n')
            for edit in report['replacements']:
                if edit['source'] == source:
                    assert text.count(edit['old']) == edit['count']
                    text = text.replace(edit['old'],edit['new'])
            assert text.encode() == read(destination,output_sha)
            count += 1
    assert count == 6
    manifests = []
    for name in ['wp1381-main-scene-hardware-v1','wp1385-controller-hardware-v1']:
        base = 'artifacts/diagnostics/'+name+'/'
        identity = json.loads(read(base+'result.json'))
        manifest = read(base+'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
        rows = {}
        for row in manifest.decode().splitlines():
            sha,relative = row.split('  ./',1)
            assert relative not in rows and '..' not in Path(relative).parts and not Path(relative).is_absolute()
            rows[relative] = sha
            read(base+'stage/'+relative,sha)
        assert len(rows) == 398
        manifests.append(rows)
    a,b = manifests
    changed = sorted(k for k in a.keys() & b.keys() if a[k] != b[k])
    added,removed = sorted(b.keys()-a.keys()),sorted(a.keys()-b.keys())
    assert changed == ['PARAM.SFO','USRDIR/EBOOT.BIN']
    assert added == ['USRDIR/openmw/wp1385-controller-release.enabled']
    assert removed == ['USRDIR/openmw/wp1381-main-scene-clear.enabled']
    sfo = sfo_strings(read('artifacts/diagnostics/wp1385-controller-hardware-v1/stage/PARAM.SFO'))
    assert sfo['TITLE_ID'] == 'OMWP00010' and sfo['APP_VER'] == sfo['VERSION'] == '02.47'
    assert sfo['CATEGORY'] == 'HG'
    read('tools/derive_controller_new_game_wp1385.py')
    read('tools/derive_controller_package_wp1385.py')
    read('tools/verify_controller_delivery_tools_wp1385.py')
    target.write_bytes((json.dumps(dict(work_package='WP-1385',passed=True,
        generated_tools_reconstructed=count,changed_payloads=changed,added_payloads=added,removed_payloads=removed,
        version='02.47',title_id='OMWP00010',checked_files_sha256=checked),indent=2)+'\n').encode())
    print('WP1385_DELIVERY_TOOLS_PASS reconstructed=6 payloads=398 config_and_settings_unchanged=1')


if __name__ == '__main__':
    main()
