#!/usr/bin/env python3
"""Preserve two built OSG members without modifying the active build inputs."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Snapshot directory must be new')
    base = Path('/home/kevums/.cache/openmw-ps3/wp430-final')
    source = base / 'osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db'
    build = base / 'osg/build-ppu'
    ar = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75/ppu/bin/ppu-ar')
    inputs = (
        ('src/osg/Geometry.cpp', 'src/osg/CMakeFiles/osg.dir/Geometry.cpp.obj', 'libosg.a',
         'b55237409e84f860a94194716d2f7f2fc310406253fc6261010d2e7e81c55e37',
         'WP1293: preserve getArrayList'),
        ('src/osgPlugins/dds/ReaderWriterDDS.cpp', 'src/osgPlugins/dds/CMakeFiles/osgdb_dds.dir/ReaderWriterDDS.cpp.obj',
         'libosgdb_dds.a', '1ce517e77a6526719b6c629aae1e80d96e9b77f568ecdab4d4e7912df7b33264',
         'unsigned char ps3HeaderBytes[4 + sizeof(ddsd)];'),
    )
    records, copies = [], []
    for source_name, object_name, archive_name, original_sha, marker in inputs:
        source_path, object_path = source / source_name, build / object_name
        archive = base / 'prefix-ppu/lib' / archive_name
        source_bytes = source_path.read_bytes()
        object_bytes = object_path.read_bytes()
        object_sha = hashlib.sha256(object_bytes).hexdigest()
        archive_sha = digest(archive)
        if marker.encode() not in source_bytes or object_sha == original_sha:
            raise RuntimeError('Expected completed patched OSG objects, not restored originals')
        member = subprocess.check_output([str(ar), 'p', str(archive), object_path.name])
        if member != object_bytes:
            raise RuntimeError('Archive does not contain the observed candidate object')
        if digest(source_path) != hashlib.sha256(source_bytes).hexdigest() or digest(object_path) != object_sha \
                or digest(archive) != archive_sha:
            raise RuntimeError('OSG inputs changed during the snapshot; discard this observation')
        records.append({'source': str(source_path), 'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
            'object': str(object_path), 'object_sha256': object_sha, 'object_bytes': len(object_bytes),
            'original_object_sha256': original_sha, 'archive': str(archive), 'archive_sha256': archive_sha,
            'member_matches_object': True, 'copy': object_path.name})
        copies.append((object_path.name, object_bytes))
    args.output.mkdir(parents=True)
    for name, data in copies:
        (args.output / name).write_bytes(data)
    report = {'work_package': 'WP-1316', 'purpose': 'Candidate members for a future exact native relink control',
        'records': records, 'active_build_inputs_unchanged': True, 'raw_executable_reproduced': False,
        'full_archives_copied': False, 'total_object_bytes': sum(len(data) for _, data in copies)}
    (args.output / 'identity.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
