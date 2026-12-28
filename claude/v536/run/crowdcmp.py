"""What a crowd costs: python -B crowdcmp.py NAME... (waits "crowd..." of the plan muster; emulator, ms a frame)."""
import re
import sys

import phases



def main(names):
    print('%-12s %-14s %6s %7s %7s %8s %8s %8s %8s %9s' % ('run', 'step', 'frames', 'frame', 'worst', 'render', 'world', 'emit', 'emits', 'mechanics'))
    for name in names:
        run, parts = phases.read(name)
        for what, rows in parts.items():
            what = what.removeprefix('wait ')
            if not what.startswith(('crowd', 'empty')):
                continue
            n = [int(r['frames']) for r in rows]
            total = sum(n)
            mean = lambda key: sum(float(r[key]) * k for r, k in zip(rows, n)) / total
            sampled = sum(float(r['render_samples']) for r in rows) or 1
            each = lambda key: sum(float(r[key]) for r in rows) / sampled
            print('%-12s %-14s %6d %7.1f %7.1f %8.1f %8.2f %8.2f %8.1f %9.2f' % (name, what, total, mean('mean_frame_us') / 1e3,
                  max(float(r['worst_frame_us']) for r in rows) / 1e3, mean('rendering') / 1e3, each('world_callback_us') / 1e3,
                  each('resource_emit_us') / 1e3, each('resource_emit_calls'), mean('mechanics') / 1e3))
        sweep = (phases.HERE / 'out' / name / 'openmw-claude-sweep.txt').read_text(errors='replace')
        rows = [{k: float(v) for k, v in re.findall(r'(\w+)=(-?[\d.]+)', l)} for l in sweep.splitlines() if 'ACTOR_CULL ' in l]
        many = [r for r in rows if r.get('flat_near_x10', 0) >= 100]
        if many:
            f = lambda k: sum(r[k] for r in many) / len(many) / 10
            print('%-12s windows with 10 or more people near: %d; near %.1f, groups renewed %.1f, meshes %.1f, refused %.1f, cull %.2f ms' % (
                '', len(many), f('flat_near_x10'), f('pose_near_x10'), f('pose_meshes_x10'), f('pose_refused_x10'),
                sum(r['actor_cull_us_per_frame'] for r in many) / len(many) / 1e3))


main(sys.argv[1:])
