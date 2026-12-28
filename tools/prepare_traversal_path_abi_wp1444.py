"""Retain the BSA reader layout already compiled into the rolling baseline."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts/diagnostics'
OUT=ART/'wp1444-traversal-source-v13'
assert not OUT.exists()
shutil.copytree(ART/'wp1444-traversal-source-v11', OUT)
name='components/bsa/bsafile.hpp'
retained=ROOT/'.codex-tmp-wp1263-stack'/name
assert hashlib.sha256(retained.read_bytes()).hexdigest()=='d07d71086c3f03eff4347cf1a25204e2425b929d85aaad9529baffd71751054d'
shutil.copyfile(retained, OUT/name)
stream='components/files/constrainedfilestream.hpp'
buffer='components/files/constrainedfilestreambuf.hpp'
for n in [stream,buffer]:
    shutil.copyfile(ROOT/'.codex-tmp-wp1260-prod'/n,OUT/n)
# Restore WP1266's production layout, whose shared-reader constructor takes
# bool (the diagnostic variant instead takes an unsigned route).
s=(OUT/stream).read_text()
old='''        std::size_t length = std::numeric_limits<std::size_t>::max())
    {
        return std::make_unique<ConstrainedFileStream>(
            std::make_unique<ConstrainedFileStreamBuf>(std::move(file), start, length));'''
assert s.count(old)==1
s=s.replace(old,old.replace('max())','max(), bool ps3SmallDds = false)').replace('start, length));','start, length, ps3SmallDds));'))
(OUT/stream).write_text(s)
s=(OUT/buffer).read_text()
old='ConstrainedFileStreamBuf(std::shared_ptr<SharedFileReader> file, std::size_t start, std::size_t length);'
assert s.count(old)==1
s=s.replace(old,old.replace('length);','length, bool ps3SmallDds);'))
old='        std::shared_ptr<SharedFileReader> mSharedFile;'
assert s.count(old)==1
s=s.replace(old,old+'\n        bool mPs3SmallDds = false;')
old='        char mBuffer[8192]{ 0 };'
assert s.count(old)==1
s=s.replace(old,'#if defined(__PSL1GHT__)\n        char mBuffer[16384]{ 0 };\n#else\n'+old+'\n#endif')
(OUT/buffer).write_text(s)
p=OUT/'wp1444-source.json'
names=set(json.loads(p.read_text()))|{name,stream,buffer}
p.write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in sorted(names)},indent=2)+'\n')
