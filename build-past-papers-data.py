#!/usr/bin/env python3
"""Auto-generate past-papers-data.js by scanning past-papers/ directory.

Supports both filename conventions:
  Long (2022+):  0620_Chemistry_June_2022_Question_paper_42.pdf
                 0620_Chemistry_June_2022_Mark_Scheme_42.pdf
  Short (2016-2021, original CAIE names):
                 0620_s16_qp_42.pdf / 0620_s16_ms_42.pdf
                 (m = March, s = June, w = November; yy = year)
"""
import json, os, re

os.chdir(r'C:\ProgramData\WorkBuddy\chromium-env\6k03by\WorkBuddy\2026-06-09-12-23-40\charles1ding.github.io')

DATA = {}
paper_dir = 'past-papers'

LONG_RE = re.compile(r'^0620_Chemistry_(March|June|November)_(\d{4})_(Mark_Scheme|Question_[Pp]aper)_(\d{2})\.pdf$')
SHORT_RE = re.compile(r'^0620_([msw])(\d{2})_(qp|ms)_(\d{2})\.pdf$')
CODE_TO_SEASON = {'m': 'March', 's': 'June', 'w': 'November'}


def make_label(paper_num):
    if 21 <= paper_num <= 23:
        subtype = 'Multiple Choice'
        core = ' (Core)' if paper_num == 21 else ' (Extended)'
    elif 41 <= paper_num <= 43:
        subtype = 'Theory'
        core = ' (Extended)'
    elif paper_num == 32:
        subtype = 'Theory'
        core = ' (Core)'
    elif 61 <= paper_num <= 63:
        subtype = 'Alt. to Practical'
        core = ''
    else:
        subtype = 'Paper'
        core = ''
    return f'Paper {paper_num} - {subtype}{core}'


def human_size(path):
    kb = os.path.getsize(path) / 1024.0
    if kb >= 1024:
        return f'{kb / 1024.0:.1f} MB'
    return f'{round(kb)} KB'


for fn in sorted(os.listdir(paper_dir)):
    if not fn.endswith('.pdf'):
        continue
    m = LONG_RE.match(fn)
    if m:
        season, year, kind, paper = m.groups()
        mtype = 'Mark Scheme' if kind.startswith('Mark') else 'Question Paper'
    else:
        m = SHORT_RE.match(fn)
        if not m:
            print('SKIP unrecognised:', fn)
            continue
        code, yy, kind, paper = m.groups()
        season = CODE_TO_SEASON[code]
        year = str(2000 + int(yy))
        mtype = 'Mark Scheme' if kind == 'ms' else 'Question Paper'

    paper_num = int(paper)
    label = make_label(paper_num)
    size = human_size(os.path.join(paper_dir, fn))

    DATA.setdefault(year, {}).setdefault(season, {}).setdefault(mtype, []).append({
        'file': fn, 'paper': paper, 'label': label, 'size': size
    })

# Normalise: every session has both keys (even if empty, as the original data did)
# and entries are ordered by paper number.
for year in DATA:
    for season in DATA[year]:
        d = DATA[year][season]
        ordered = {}
        for k in ('Mark Scheme', 'Question Paper'):
            lst = d.get(k, [])
            lst.sort(key=lambda e: int(e['paper']))
            ordered[k] = lst
        DATA[year][season] = ordered

total = sum(len(v) for y in DATA for s in DATA[y] for v in DATA[y][s].values())
print(f'Generated {total} entries across {len(DATA)} years: {", ".join(sorted(DATA))}')


def dump_entry(e):
    return ('{"file":%s,"paper":%s,"label":%s, "size":%s}' % (
        json.dumps(e['file'], ensure_ascii=False),
        json.dumps(e['paper'], ensure_ascii=False),
        json.dumps(e['label'], ensure_ascii=False),
        json.dumps(e['size'], ensure_ascii=False),
    ))


lines = ['const DATA = {']
years = list(DATA.keys())
for yi, year in enumerate(years):
    lines.append('  %s: {' % json.dumps(year))
    sessions = list(DATA[year].keys())
    for si, season in enumerate(sessions):
        lines.append('    %s: {' % json.dumps(season))
        mtypes = list(DATA[year][season].keys())
        for mi, mtype in enumerate(mtypes):
            entries = DATA[year][season][mtype]
            comma = ',' if mi < len(mtypes) - 1 else ''
            if not entries:
                lines.append('      %s: []%s' % (json.dumps(mtype), comma))
                continue
            lines.append('      %s: [' % json.dumps(mtype))
            for ei, e in enumerate(entries):
                lines.append('        ' + dump_entry(e) + (',' if ei < len(entries) - 1 else ''))
            lines.append('      ]' + comma)
        lines.append('    }' + (',' if si < len(sessions) - 1 else ''))
    lines.append('  }' + (',' if yi < len(years) - 1 else ''))
lines.append('};')

with open('past-papers-data.js', 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(lines) + '\n')
print('past-papers-data.js written')
