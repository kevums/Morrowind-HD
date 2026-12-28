"""Correct archive validation to distinguish duplicate basenames by payload."""
import ast
import json
from pathlib import Path

from prepare_map_sun_wp1420 import ROOT, digest


def main():
    source = ROOT/'tools/build_map_sun_wp1420.py'
    output = ROOT/'tools/build_map_sun_v2_wp1420.py'
    text = source.read_text()
    changes = [
        ('wp1420-map-sun-nativepack-v1', 'wp1420-map-sun-nativepack-v2'),
        ('wp1420-map-sun-link-v1', 'wp1420-map-sun-link-v2'),
        ('openmw-wp1420-v1-raw.elf', 'openmw-wp1420-v2-raw.elf'),
        ("assert [h for n, h in members if n == name] == [row['original_sha256']]",
         "assert members.count((name, row['original_sha256'])) == 1\n"
         "                assert next(h for n, h in members if n == name) == row['original_sha256']"),
        ("replacements = {Path(u['candidate_object']).name: u['candidate_sha256'] for u in selected}\n"
         "            assert archive_members(archive) == [(n, replacements.get(n, h)) for n, h in archive_members(Path(row['original']))]",
         "replacements = {Path(u['candidate_object']).name: u for u in selected}\n"
         "            assert archive_members(archive) == [(n, replacements[n]['candidate_sha256']\n"
         "                if n in replacements and h == replacements[n]['original_sha256'] else h)\n"
         "                for n, h in archive_members(Path(row['original']))]"),
    ]
    for old, new in changes:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    ast.parse(text); assert not output.exists(); output.write_bytes(text.encode())
    wrapper = ROOT/'scripts/link-map-sun-wp1420.sh'
    new_wrapper = ROOT/'scripts/link-map-sun-v2-wp1420.sh'
    text = wrapper.read_text()
    for old, new in [('build_map_sun_wp1420.py', 'build_map_sun_v2_wp1420.py'),
        ('wp1420-map-sun-nativepack-v1', 'wp1420-map-sun-nativepack-v2'),
        ('openmw-wp1420-v1-raw.elf', 'openmw-wp1420-v2-raw.elf')]:
        assert old in text; text = text.replace(old, new)
    assert not new_wrapper.exists(); new_wrapper.write_bytes(text.encode())
    target = ROOT/'reports/renderer/wp1420-link-v2-derivation.json'
    assert not target.exists()
    target.write_bytes((json.dumps(dict(work_package='WP-1420',
        replacements=changes, source_sha256=digest(source), output_sha256=digest(output),
        wrapper_source_sha256=digest(wrapper), wrapper_output_sha256=digest(new_wrapper),
        first_link_not_started=True, originals_unchanged=True), indent=2)+'\n').encode())


if __name__ == '__main__':
    main()
