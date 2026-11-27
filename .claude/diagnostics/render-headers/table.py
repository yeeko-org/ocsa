"""Print results-*.json of measure-list-render.mjs as markdown tables.

Usage: python3 table.py results-before.json [results-after.json ...]
"""
import json
import sys

COLS = ['shell_paint_ms', 'headers_paint_ms', 'full_paint_ms', 'longtasks',
        'longtask_total_ms', 'longest_task_ms', 'script_ms', 'task_ms',
        'frames_with_placeholders', 'request_ms']

for path in sys.argv[1:]:
    d = json.load(open(path))
    print(f"\n### {d['label']} — {d['chrome']} — {d['cpu']}\n")
    print('| list | rows | CPU | run | ' + ' | '.join(COLS) + ' |')
    print('|' + '---|' * (4 + len(COLS)))
    for s in d['summary']:
        runs = [r for r in d['runs'] if r['coll'] == s['coll']
                and r['size'] == s['size'] and r['rate'] == s['rate']]
        for r in runs:
            print(f"| {r['coll']} | {r.get('rows')} | {r['rate']}x | "
                  f"{r['run']} | " + ' | '.join(str(r.get(c)) for c in COLS)
                  + ' |')
        print(f"| **{s['coll']}** | {s['rows']} | {s['rate']}x | **med** | "
              + ' | '.join(f"**{s.get(c)}**" if c in s else ''
                           for c in COLS) + ' |')
