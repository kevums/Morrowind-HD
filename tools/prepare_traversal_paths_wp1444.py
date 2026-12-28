"""Avoid retaining libstdc++'s parsed path components for every loose asset."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT = ART / 'wp1444-traversal-source-v11'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert not OUT.exists()
    shutil.copytree(ART / 'wp1444-traversal-source-v10', OUT)
    originals = {}
    for name in ('components/vfs/filesystemarchive.hpp', 'components/vfs/filesystemarchive.cpp'):
        p = OUT / name
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ENGINE / name, p)
        originals[name] = digest(p)
    h = OUT / 'components/vfs/filesystemarchive.hpp'
    s = h.read_text()
    marker = '        std::filesystem::path mPath;'
    assert s.count(marker) == 2
    s = s.replace(marker, '''#if defined(__PSL1GHT__)
        // Keep the native spelling, without libstdc++'s separately allocated
        // parsed components for each indexed loose asset. Construct a path
        // only while opening/statting the individual file.
        std::filesystem::path::string_type mPath;
#else
        std::filesystem::path mPath;
#endif''', 1)
    h.write_text(s)
    p = OUT / 'components/vfs/filesystemarchive.cpp'
    s = p.read_text()
    marker = '''    FileSystemArchiveFile::FileSystemArchiveFile(const std::filesystem::path& path)
        : mPath(path)'''
    assert s.count(marker) == 1
    s = s.replace(marker, '''    FileSystemArchiveFile::FileSystemArchiveFile(const std::filesystem::path& path)
#if defined(__PSL1GHT__)
        : mPath(path.native())
#else
        : mPath(path)
#endif''')
    marker = '        return Files::pathToUnicodeString(mPath.stem());'
    assert s.count(marker) == 1
    s = s.replace(marker, '''#if defined(__PSL1GHT__)
        return Files::pathToUnicodeString(std::filesystem::path(mPath).stem());
#else
        return Files::pathToUnicodeString(mPath.stem());
#endif''')
    p.write_text(s)
    manifest = OUT / 'wp1444-source.json'
    names = set(json.loads(manifest.read_text())) | set(originals)
    manifest.write_text(json.dumps({n:digest(OUT/n) for n in sorted(names)},indent=2)+'\n')
    (OUT / 'path-source-control.json').write_text(json.dumps(originals,indent=2)+'\n')

if __name__ == '__main__': main()
