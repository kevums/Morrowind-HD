"""Retarget verified string-only boot isolation to the map-restore candidate."""
import json
from prepare_map_save_memory_wp1395 import ROOT, digest


def main():
    rows=[]
    for source,target in (
        ('tools/isolate_map_save_memory_wp1395.py','tools/isolate_map_restore_wp1396.py'),
        ('tools/verify_map_save_isolation_wp1395.py','tools/verify_map_restore_isolation_wp1396.py'),
        ('scripts/isolate-map-save-memory-wp1395.sh','scripts/isolate-map-restore-wp1396.sh')):
        text=(ROOT/source).read_text(); changes=[]
        for old,new in (('1395','1396'),('map_save_memory','map_restore'),('map-save-memory','map-restore'),
            ('MAP_SAVE_MEMORY','MAP_RESTORE'),('MAP-SAVE-MEMORY','MAP-RESTORE'),('map-save memory candidate','map-restore candidate')):
            count=text.count(old)
            if count:
                text=text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
        assert not (ROOT/target).exists(); (ROOT/target).write_bytes(text.encode())
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,
            output_sha256=digest(ROOT/target),changes=changes))
    out=ROOT/'reports/input/wp1396-isolation-tool-derivation-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1396',passed=True,derivations=rows),indent=2)+'\n').encode())
    print('WP1396_ISOLATION_TOOLS_PREPARED')


if __name__=='__main__': main()
