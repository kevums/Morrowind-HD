"""Measure the preselected map regions in two independently verified native frames."""
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True); raw = path.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return raw

    regions = json.loads(read(ROOT/'reports/renderer/wp1420-map-comparison-regions-v1.json'))
    images, reports = {}, {}
    for role in ('control', 'candidate'):
        report = json.loads(read(ROOT/f'reports/renderer/wp1420-map-{role}-review-v2.json'))
        assert report['scoped_passed'] and report['all_five_native_captures_verified']
        evidence = ROOT/f'reports/runtime/wp1420-map-{role}-0002'
        closure = json.loads(read(evidence/'host-closure.json'))
        assert closure['owned_processes_stopped'] and closure['guest_logs_read_only_after_exit']
        row, = [row for row in report['images'] if row['frame'] == 'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm']
        path = Path(row['png']); read(path, row['png_sha256'])
        if role == 'control': read(path, regions['control_sha256'])
        image = Image.open(path).convert('RGB'); assert image.size == (1280, 720)
        images[role], reports[role] = image, report
        crop_path = path.with_name('map-explored-center-4x.png'); read(crop_path)
        crop = image.crop(regions['regions']['explored_center'])
        expected = crop.resize((crop.width*4, crop.height*4), Image.Resampling.NEAREST)
        with Image.open(crop_path) as actual:
            assert actual.size == expected.size and actual.tobytes() == expected.tobytes()
        world, = [item for item in report['images'] if item['frame'] == 'openmw_ps3_wp1324_later_3.ppm']
        read(world['png'], world['png_sha256'])
    measurements = {}
    for name, region in regions['regions'].items():
        pixels = {role: list(image.crop(region).getdata()) for role, image in images.items()}
        summary = {}
        for role, colors in pixels.items():
            values = [.2126*r+.7152*g+.0722*b for r, g, b in colors]
            nonblack = [v for v, color in zip(values, colors) if any(color)]
            summary[role] = dict(pixel_count=len(colors), nonblack_pixels=len(nonblack),
                mean_encoded_luma=sum(values)/len(values),
                nonblack_mean_encoded_luma=sum(nonblack)/len(nonblack),
                mean_rgb=[sum(color[channel] for color in colors)/len(colors) for channel in range(3)])
        summary['changed_pixels'] = sum(a != b for a, b in zip(pixels['control'], pixels['candidate']))
        summary['mean_absolute_rgb_difference'] = sum(abs(a-b) for left, right in zip(pixels['control'], pixels['candidate'])
            for a, b in zip(left, right))/(len(pixels['control'])*3)
        measurements[name] = summary
    center = measurements['explored_center']
    assert center['candidate']['mean_encoded_luma'] > center['control']['mean_encoded_luma']
    result = dict(work_package='WP-1420', inspected_after_runtime_closure=True,
        both_full_map_tabs_visible=True, map_brightness_improvement_observed=True,
        visual_observations='The candidate explored map center is visibly brighter and warmer; roofs and ground remain visible. '
            'The surrounding unexplored area remains black. Buildings, NPCs, terrain and chimney smoke remain visible '
            'in both inspected world captures. This is a stationary nighttime test, not map coverage or FPS acceptance.',
        measurements=measurements, full_frame_difference_bbox=ImageChops.difference(images['control'], images['candidate']).getbbox(),
        local_map_publications={role: report['local_map_published'] for role, report in reports.items()},
        visual_result_recorded_by='assistant inspection of native full-frame and nearest-neighbor map crops',
        walking_and_new_cell_exploration_tested=False, world_map_retested=False,
        map_rendering_complete=False, physical_ps3_tested=False, fps_established=False,
        checked_files_sha256=checked)
    read(__file__)
    target = ROOT/'reports/renderer/wp1420-map-comparison-v2.json'; assert not target.exists()
    target.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(dict(brighter=True, center=center, full_frame_difference_bbox=result['full_frame_difference_bbox']), indent=2))


if __name__ == '__main__':
    main()
