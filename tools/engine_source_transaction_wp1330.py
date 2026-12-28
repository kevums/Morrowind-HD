"""Scoped use of the reviewed retained engine source; no build regeneration."""
import json
import shutil
from pathlib import Path

from build_additive_fog_candidate_wp1319 import verify
from verify_restoration_manifest_wp1316 import digest


class EngineSourceTransaction:
    def __init__(self, identity_path):
        self.path = Path(identity_path).resolve(strict=True)
        self.identity = json.loads(self.path.read_bytes())
        if self.identity.get('passed') is not True or self.identity.get('authoritative_inputs_unchanged') is not True:
            raise RuntimeError('Expected a verified scratch source reconstruction')
        self.source = Path(self.identity['source_root']).resolve(strict=True)
        self.files = self.identity['files']
        self.expected = {}
        self.originals = {}
        self.restored = False
        self.changed = []
        for name, row in self.files.items():
            p = (self.source / name).resolve(strict=True)
            if not p.is_relative_to(self.source): raise RuntimeError('Engine source path escaped its root')
            self.expected[str(p)] = row['production_sha256']
            self.originals[str(p)] = row['original_sha256']

    def __enter__(self):
        verify(self.identity['input_sha256'])
        for row in self.files.values():
            verify({row['original']: row['original_sha256'], row['production']: row['production_sha256']})
        try:
            for name, row in self.files.items(): shutil.copy2(row['production'], self.source / name)
            verify(self.expected)
        except BaseException:
            self.restore()
            raise
        return self

    def restore(self):
        for name, row in self.files.items(): shutil.copy2(row['original'], self.source / name)
        verify(self.originals)
        verify(self.identity['protected_original_sha256'])
        self.restored = True

    def __exit__(self, exc_type, exc_value, traceback):
        self.changed = [p for p, h in self.expected.items() if digest(Path(p)) != h]
        self.restore()
        if self.changed and exc_type is None: raise RuntimeError('Active engine source changed unexpectedly')
        return False
