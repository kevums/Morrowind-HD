"""Keep PROGRESS.md and my registry entry current. Only my own entry is edited.

  python -B claude/v536/tools/note.py entry "title" < body.md
  python -B claude/v536/tools/note.py state < bullet-list.md
  python -B claude/v536/tools/note.py resume "one-line resume note" [status]
"""
from datetime import datetime
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent.parent
PROGRESS = HERE / 'PROGRESS.md'
RESUME = HERE / 'RESUME.json'


def save(path, text):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(text, encoding='utf-8', newline='\n')
    os.replace(temp, path)


def body():
    return sys.stdin.buffer.read().decode('utf-8').replace('\r\n', '\n').strip('\n')


def main():
    kind = sys.argv[1]
    now = datetime.now().astimezone()
    if kind == 'entry':
        text = PROGRESS.read_text(encoding='utf-8').rstrip('\n')
        head = f'### {now:%Y-%m-%d %H:%M} CST: opus-work, {sys.argv[2]}'
        save(PROGRESS, text + '\n\n' + head + '\n\n' + body() + '\n')
        print(head)
    elif kind == 'state':
        text = PROGRESS.read_text(encoding='utf-8')
        a = text.index('## State now') + len('## State now')
        b = text.index('## Entries')
        save(PROGRESS, text[:a] + '\n\n' + f'(as of {now:%Y-%m-%d %H:%M} CST)\n\n' + body() + '\n\n' + text[b:])
        print('state updated')
    elif kind == 'resume':
        data = json.loads(RESUME.read_text(encoding='utf-8'))
        mine, = [s for s in data['sessions'] if s['role'] == 'opus-work']
        mine['resume_note'] = sys.argv[2]
        mine['updated'] = now.isoformat(timespec='seconds')
        if len(sys.argv) > 3:
            assert sys.argv[3] in data['status_values']
            mine['status'] = sys.argv[3]
        save(RESUME, json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        print(mine['status'], mine['updated'])
    else:
        raise SystemExit(__doc__)


main()
