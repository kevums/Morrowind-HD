"""Retarget code-preserving boot isolation to the map-save memory candidate."""
import json

from prepare_map_save_memory_wp1395 import ROOT, digest


def main():
    report = ROOT/'reports/input/wp1395-isolation-tool-derivation-v1.json'
    assert not report.exists()
    rows = []
    for source, target in (
        ('tools/isolate_save_preview_wp1392.py', 'tools/isolate_map_save_memory_wp1395.py'),
        ('tools/verify_save_preview_isolation_wp1392.py', 'tools/verify_map_save_isolation_wp1395.py'),
        ('scripts/isolate-save-preview-wp1392.sh', 'scripts/isolate-map-save-memory-wp1395.sh')):
        text = (ROOT/source).read_text()
        edits = []
        for old, new in (
            ('prepare_save_preview_native_wp1392', 'prepare_map_save_memory_wp1395'),
            ('save_preview', 'map_save_memory'), ('save-preview', 'map-save-memory'),
            ('SAVE-PREVIEW', 'MAP-SAVE-MEMORY'), ('SAVE_PREVIEW', 'MAP_SAVE_MEMORY'),
            ('1392', '1395'), ('save preview candidate', 'map-save memory candidate')):
            count = text.count(old)
            if count:
                text = text.replace(old, new)
                edits.append(dict(old=old, new=new, count=count))
        assert not (ROOT/target).exists()
        (ROOT/target).write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=target,
            output_sha256=digest(ROOT/target), changes=edits))
    for row in rows:
        text = (ROOT/row['source']).read_text()
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert text.encode() == (ROOT/row['output']).read_bytes()
    report.write_bytes((json.dumps(dict(work_package='WP-1395', passed=True,
        generated_tools_reconstructed=3, derivations=rows), indent=2)+'\n').encode())
    print('WP1395_ISOLATION_TOOLS_RECONSTRUCTED count=3')


if __name__ == '__main__':
    main()
