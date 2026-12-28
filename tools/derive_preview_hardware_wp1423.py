"""Derive the next private rolling update from the audited WP1421 packager."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    derived = []
    def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
    def derive(source, destination, edits):
        source = ROOT/source; target = ROOT/destination
        assert not target.exists()
        text = source.read_text(); recorded = []
        for old, new in edits:
            count = text.count(old); assert count, (source, old)
            text = text.replace(old, new)
            recorded.append(dict(old=old, new=new, count=count))
        if target.suffix == '.py': ast.parse(text)
        target.write_bytes(text.encode())
        derived.append(dict(source=str(source), source_sha256=digest(source),
            target=str(target), target_sha256=digest(target), edits=recorded))
    common = [
        ('wp1421', 'wp1423'), ('WP1421', 'WP1423'), ('WP-1421', 'WP-1423'),
        ('2.54', '2.55'), ('map-lighting', 'save-preview'), ('Map Lighting', 'Save Preview'),
        ('a2a107adc0ad276347909215fcf918a2f5456e2a058d8ff7b6de0ae37d50bb5e',
         'a989beca111ea1c08f17256954cf60fe6eb74bac765a1340c249b902a5e19562'),
        ('wp1418-new-game-intro-hardware-v1', 'wp1421-map-lighting-hardware-v1'),
        ('5392f6c181d65296a004470c651b0afabe76f083b300c35181de33902e6a8649',
         'bca2f14afa56d286cc60fb00df0654ee764e615b76d83815a964c0de67400704'),
        ('wp1420-map-sun-isolated-nativepack-v1', 'wp1422-save-preview-budget-isolated-nativepack-v2'),
        ('wp1420-map-sun-link-audit-v1', 'wp1422-save-preview-budget-link-audit-v2'),
        ('wp1420-completion-v1', 'wp1422-completion-v1'),
        ('wp1420-map-candidate-review-v2', 'wp1422-save-preview-review-v2'),
        ('OPENMWPS3-W1420', 'OPENMWPS3-W1422'),
        ('exact_closed_wp1420_executable', 'exact_closed_wp1422_executable'),
        ('nighttime_map_lighting_verified', 'thumbnail_display_verified')]
    derive('tools/package_map_hardware_wp1421.py', 'tools/package_preview_hardware_wp1423.py', common+[
        ('Package the exact closed WP1420 executable over the retained WP1418 payload.',
         'Package the exact closed WP1422 executable over the retained WP1421 payload.'),
        ('4419583519c68216865731d9c8724eed4e848ed3a5044e6eb4548aaa6f54febd','28d9094ad395ed3279220377922ef98a6e9923bc420c24e9ba0434d48e0274aa'),
        ('e366dfc01a6eda6706b86d8babc6d5de1923f08be1b07bc06fe9c3712468552c','8c862f4d44faa818feedda01607115b2ffc4722fc136e362c14ba46002290d7d'),
        ("    if len(path) > 2", "    if path.startswith('//wsl.localhost/Ubuntu-24.04/'):\n        path = path[len('//wsl.localhost/Ubuntu-24.04'):]\n    if len(path) > 2"),
        ("'source_and_native_checks_passed'", "'host_sanitizers_and_boundaries_passed'"),
        ("'both_full_map_tabs_visible', 'map_brightness_improvement_observed'", "'thumbnail_visually_verified', 'ordinary_load_and_return_observed'"),
        ("    assert not seal['physical_ps3_tested']", "    assert seal['closed_scoped_runtime_checks_passed'] == 56\n    assert not seal['physical_ps3_tested']"),
        ('wp1420-map-sun-nativepack-v2', 'wp1422-save-preview-budget-nativepack-v2'),
        ('openmw-wp1420-runtime-linked.elf', 'openmw-wp1422-runtime-linked.elf'),
        ("runtime['all_five_native_captures_verified']", "runtime['frame_fnv_verified'] and runtime['lossless_conversion_verified']"),
        ("runtime['local_map_published'] == 12", "runtime['checks_passed'] == runtime['checks_total'] == 56"),
        ('wp1418-hardware-package.json', 'wp1421-hardware-package.json'),
        ("native_build_baseline='WP1417', delivery_baseline='WP1418'", "native_build_baseline='WP1420', delivery_baseline='WP1421'"),
        ("thumbnail_display_verified=True,", "thumbnail_display_verified=True, map_lighting_code_retained=True, current_map_lighting_retested=False,")])
    derive('tools/audit_map_hardware_wp1421.py', 'tools/audit_preview_hardware_wp1423.py', common+[
        ('retained WP1418 installation scope', 'retained WP1421 installation scope'),
        ("seal['map_brightness_improvement_observed']", "seal['thumbnail_visually_verified']"),
        ('wp1418-new-game-intro.enabled', 'wp1421-map-lighting.enabled'),
        ('unchanged_wp1418_payloads', 'unchanged_wp1421_payloads'),
        ('tools/package_map_hardware_wp1423.py', 'tools/package_preview_hardware_wp1423.py'),
        ("thumbnail_display_verified=True,", "thumbnail_display_verified=True, map_lighting_code_retained=True, current_map_lighting_retested=False,")])
    derive('config/param-openmw-wp1421-map-lighting.xml', 'config/param-openmw-wp1423-save-preview.xml', [
        ('2.54', '2.55'), ('WP1421 Map Lighting', 'WP1423 Save Preview')])
    report = ROOT/'reports/input/wp1423-package-tool-derivation-v1.json'; assert not report.exists()
    report.write_bytes((json.dumps(dict(derivations=derived, generator_sha256=digest(Path(__file__))), indent=2)+'\n').encode())
    print('WP1423_PACKAGE_TOOLS_PREPARED')


if __name__ == '__main__': main()
