"""go.py --patch claude/v540/boats/original.py : the switch file "boat-storage-original" in a run's own copy of the boat mod."""


def patch(root):
    from pathlib import Path
    folder = next(p for p in (Path(root) / 'USRDIR/userdata/openmw/watercraft/content', Path(root) / 'watercraft/content', Path(root) / 'content') if p.is_dir())
    (folder / 'boat-storage-original').write_bytes(b'')
