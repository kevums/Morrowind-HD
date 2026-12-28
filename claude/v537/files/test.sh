#!/bin/bash
# Host test of the compact file list: bash claude/v537/files/test.sh [ROUNDS] [mutants]
set -e
cd "/mnt/h/OpenMW PS3"
H=claude/v537/files; O=/tmp/claude537-files; mkdir -p $O
export PYTHONDONTWRITEBYTECODE=1
python3 -B - "$O" <<'PY'
import sys; sys.path.insert(0, 'claude/v537/files')
import edit
from pathlib import Path
Path(sys.argv[1], 'manager.cpp').write_text(edit.text(Path('openmw-ps3/upstream/openmw/components/vfs/manager.cpp').read_text()))
PY
build() {   # build FLAGS... -> the test program
  g++ -std=c++20 -g "$@" -Wall -Wno-dangling-reference -DCLAUDE_FILES_TEST -I openmw-ps3/upstream/openmw -I openmw-ps3/upstream/openmw/components/vfs $H/test.cpp $O/manager.cpp -o $O/test
}
# A test that runs wild must not take the whole PC's memory (it did once).
build -O2 && (ulimit -v 3000000; $O/test $H/names.txt ${1:-300})
build -O1 -fsanitize=address,undefined && ASAN_OPTIONS=hard_rss_limit_mb=3000 $O/test $H/names.txt 8
