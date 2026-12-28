"""Seal inspected WP1384 observations and reconstruct generated harnesses in memory."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops, ImageStat
import prepare_controller_runtime_wp1384 as derive

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT/'reports/input/wp1384-controller-comparison-v1.json'
    assert not output.exists()
    generated = {}
    def virtual_write(path, data):
        assert path.parent == derive.OUT and path.name not in generated
        generated[path.name] = data
        return len(data)
    with patch.object(Path, 'mkdir'), patch.object(Path,'write_bytes',virtual_write):
        derive.main()
    assert len(generated) == 8
    for name, data in generated.items():
        assert (derive.OUT/name).read_bytes() == data, name

    checked, reviews = {}, {}
    def watch(path):
        data = path.read_bytes()
        checked[str(path.relative_to(ROOT))] = hashlib.sha256(data).hexdigest()
        return data

    for variant in ['control','candidate']:
        report = json.loads(watch(ROOT/f'reports/input/wp1384-controller-{variant}-review-v1.json'))
        assert report['closed_and_audited'] and report['scoped_passed'] and not report['failed_checks']
        assert report['fatal_lines'] == report['cell_enomem_lines'] == 0 and not report['ui_errors']
        for path, sha in report['checked_files_sha256'].items():
            assert hashlib.sha256(watch(ROOT/path)).hexdigest() == sha
        reviews[variant] = report
    # The trigger and dismiss commands have the same values in both arms.
    for index in range(4):
        commands = [reviews[v]['commands'][index]['command'] for v in ['control','candidate']]
        assert {k:v for k,v in commands[0].items() if k != 'note'} == {
            k:v for k,v in commands[1].items() if k != 'note'}
    fixtures = []
    for name in ['wp1379-main-scene-fixture-v1','wp1384-controller-candidate-fixture-v1']:
        rows = {}
        for row in watch(ROOT/f'artifacts/diagnostics/{name}/PAYLOAD-SHA256SUMS').decode().splitlines():
            sha, relative = row.split('  ./')
            canonical = relative.replace('.w1379of','.private').replace('.w1383of','.private')
            assert canonical not in rows
            rows[canonical] = sha
        fixtures.append(rows)
    assert fixtures[0].keys() == fixtures[1].keys()
    differences = [k for k in fixtures[0] if fixtures[0][k] != fixtures[1][k]]
    assert differences == ['USRDIR/EBOOT.BIN']
    metrics = []
    for variant, pair, observed in [('control',(6,7),'rotating without further input'),
                                    ('control',(8,9),'stationary after fresh stick release'),
                                    ('candidate',(5,6),'stationary after menu dismissal'),
                                    ('candidate',(7,8),'stationary after fresh stick release')]:
        base = ROOT/f'reports/runtime/wp1384-controller-{variant}-rpcs3-0001'
        paths = [base/f'host-{n:04d}.png' for n in pair]
        arrays = []
        for path in paths:
            watch(path)
            with Image.open(path) as image:
                assert image.size == (3840,2160)
                arrays.append(image.convert('RGB'))
        # Same central roof/upper-wall rectangle for all pairs, excluding HUD
        # and the moving foreground actors. This measures image differences,
        # not camera angles; the rotation conclusion comes from inspection.
        rect = [1000,300,2100,800]
        a,b = [x.crop(rect) for x in arrays]
        delta = ImageChops.difference(a,b)
        channels = delta.split()
        mask = ImageChops.lighter(ImageChops.lighter(channels[0],channels[1]),channels[2])
        elapsed = paths[1].stat().st_mtime-paths[0].stat().st_mtime
        assert elapsed >= 8
        metrics.append(dict(variant=variant,host_images=[p.name for p in paths],
            rectangle_xyxy=rect,changed_pixel_fraction=1-mask.histogram()[0]/(mask.width*mask.height),
            mean_absolute_channel_delta=sum(ImageStat.Stat(delta).mean)/3,
            capture_file_time_interval_seconds=elapsed,file_times_are_host_metadata=True,
            inspected_observation=observed,intervening_pad_commands=0))
    native = reviews['candidate']['native_images']
    inventory = next(r for r in native if 'wp1182' in r['ppm'])
    assert inventory['fnv_verified'] and inventory['lossless_verified']
    watch(Path(inventory['png']))
    watch(Path(__file__))
    result = dict(work_package='WP-1384',passed=True,generated_harnesses_reconstructed=7,
        canonical_fixture_differences=differences,first_four_input_commands_equivalent=True,
        control_reproduces_unattended_camera_rotation=True,candidate_post_menu_camera_stable=True,
        fresh_look_input_and_neutral_release_observed=True,
        candidate_inventory_open_selection_and_return_observed=True,
        native_inventory_framebuffer_inspected=True,native_inventory_png=inventory['png'],
        host_captures_are_not_native_gpu_proof=True,comparison_metrics=metrics,
        accepted_scope='One right-stick horizontal pause-menu release comparison in mono RPCS3; focused native/host routing tests are separate WP1383 evidence.',
        limitations=['No hardware evidence or FPS acceptance.',
            'No new tutorial, disconnect, stereo or other three stick-axis runtime acceptance.',
            'Runs begin at different load times and camera orientations after the chord; this is not a frame-time benchmark.',
            'Inventory D-pad focus moved to pants but its header still displayed Iron Dagger; complete menu correctness remains open.'],
        physical_ps3_evidence=False,hardware_freeze_resolved=False,hardware_package_promoted=False,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(passed=True,comparison_metrics=metrics),indent=2))


if __name__ == '__main__':
    main()
