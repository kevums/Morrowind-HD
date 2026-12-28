"""Associate each completed save with its own capture, encoding and JPEG."""
import re
from pathlib import Path

from assess_save_preview_runtime_wp1393 import rows


def review_previews(lines, saves, fixture_path):
    starts=rows(lines, 'Making a screenshot for saved game ')
    completed=rows(lines, ' is saved in ')
    loads=rows(lines, 'Reading save file ')
    reclaim=rows(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_RECLAIM ')
    new_saves=[s for s in saves if Path(s['path']).name != Path(fixture_path).name]
    pairs=[]
    for start,done in zip(starts,completed):
        names=[re.search(r"(?:Making a screenshot for saved game |\] )'([^']+)'", r['text']) for r in (start,done)]
        name=names[0].group(1) if names[0] else None
        matching=[s for s in new_saves if s['metadata']['description']==name]
        segment=lines[start['line']-1:done['line']]
        memory=rows(segment,'OPENMW_PS3_SAVE_PREVIEW_MEMORY ')
        capture=rows(segment,'OPENMW_PS3_SAVE_PREVIEW_CAPTURE ')
        image=rows(segment,'OPENMW_PS3_SAVE_PREVIEW_IMAGE ')
        policy=rows(segment,'OPENMW_PS3_SAVE_SCREENSHOT_POLICY ')
        phase={p:[r for r in memory if r['fields'].get('phase')==p] for p in ('capture','encode')}
        checks=dict(name_matches=bool(name and names[1] and names[1].group(1)==name),
            order=start['line']<done['line'],one_matching_new_save=len(matching)==1,
            two_phase_queries=len(memory)==2 and all(len(v)==1 for v in phase.values()),
            one_capture=len(capture)==1,one_image=len(image)==1,
            outer_policy=len(policy)==1 and policy[0]['fields'].get('skip')=='0')
        if checks['two_phase_queries'] and checks['one_capture'] and checks['one_image']:
            cm,em=(phase[p][0] for p in ('capture','encode'))
            transfer,pixels=capture[0],image[0]
            c,e,t,i=(r['fields'] for r in (cm,em,transfer,pixels))
            checks.update(capture_complete=t.get('completed')=='1' and t.get('source')=='1280x720'
                and t.get('output')=='518x266' and t.get('left_eye')=='0',
                image_complete=i.get('captured')=='1' and i.get('width')=='518' and i.get('height')=='266',
                phase_order=cm['line']<transfer['line']<pixels['line']<em['line'],
                unchanged_reserve=all(r.get('reserve')=='8388608' for r in (c,e)),
                capture_allowance=c.get('additional')==('0' if t.get('existing_readback')=='1' else '1048576'),
                encode_allowance=e.get('additional')=='2097152',
                admitted=all(r.get('query')=='0' and r.get('admitted')=='1'
                    and int(r['kernel_free'])>=int(r['reserve'])+int(r['additional']) for r in (c,e)))
        else:
            checks['phase_contract']=False
        if len(matching)==1:
            jpeg=matching[0]['screenshot']
            checks['real_jpeg']=jpeg.get('present') and jpeg.get('width')==518 and jpeg.get('height')==266
            checks['nonblack_jpeg']=jpeg.get('all_pixels_black') is False
        else:
            checks['real_jpeg']=False
        pairs.append(dict(name=name,start_line=start['line'],completed_line=done['line'],checks=checks,
            passed=all(checks.values()),capture_memory=phase['capture'],encode_memory=phase['encode'],
            capture=capture,image=image,save_path=matching[0]['path'] if len(matching)==1 else None))
    fresh_after_reload=(len(pairs)==2 and len(loads)==2 and len(reclaim)==1
        and pairs[0]['completed_line']<reclaim[0]['line']<loads[1]['line']<pairs[1]['start_line']
        and reclaim[0]['fields'].get('readback_released')=='1'
        and reclaim[0]['fields'].get('readback_bytes')=='1048576'
        and len(pairs[1]['capture'])==1
        and pairs[1]['capture'][0]['fields'].get('existing_readback')=='0')
    checks=dict(two_distinct_saved_previews=len(starts)==len(completed)==len(new_saves)==len(pairs)==2
        and len({p['name'] for p in pairs})==2,
        every_save_preview_passes=len(pairs)==2 and all(p['passed'] for p in pairs),
        post_reload_capture_uses_new_tile=fresh_after_reload)
    return dict(passed=all(checks.values()),checks=checks,saves=pairs)
