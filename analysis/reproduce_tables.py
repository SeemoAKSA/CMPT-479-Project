"""Reproduce paper tables. Usage: python analysis/reproduce_tables.py (or supply two CSV, directory, or ZIP paths)"""
import collections
import csv
import io
import json
import pathlib
import sys
import zipfile

groups = collections.defaultdict(dict)
rows = []
inputs = sys.argv[1:] or [str(pathlib.Path(__file__).resolve().parents[1] / 'runs' / name / 'results.csv') for name in ('humanevalpack', 'bugsjs')]
for filename in inputs:
    path = pathlib.Path(filename)
    if path.is_dir():
        path = path / 'results.csv'
    if path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as archive:
            members = [n for n in archive.namelist() if n.endswith('/results.csv')]
            if len(members) != 1:
                raise ValueError('Expected exactly one results.csv per archive')
            contents = archive.read(members[0]).decode('utf-8-sig')
    else:
        contents = path.read_text(encoding='utf-8-sig')
    for row in csv.DictReader(io.StringIO(contents)):
        rows.append(row)
        key = tuple(row[k] for k in ('dataset', 'model', 'task', 'case', 'variant', 'repetition'))
        if row['label'] in groups[key]:
            raise ValueError('Duplicate condition in inputs')
        groups[key][row['label']] = row

matched = []
excluded = []
for key, conditions in groups.items():
    if set(conditions) == {'human', 'ai', 'unlabeled'} and all(
        r['status'] == 'complete' and r['task_success'] in ('0', '1')
        for r in conditions.values()
    ):
        matched.extend(conditions.values())
    else:
        excluded.append(key)

out = pathlib.Path(__file__).resolve().parent
for name, dimensions in [
    ('dataset', ('dataset', 'task', 'variant', 'label')),
    ('model', ('model', 'task', 'variant', 'label')),
    ('category', ('dataset', 'subtype', 'task', 'variant', 'label')),
    ('model_category', ('dataset', 'model', 'subtype', 'task', 'variant', 'label')),
    ('problem', ('dataset', 'case', 'task', 'variant', 'label')),
]:
    cells = collections.defaultdict(list)
    for row in matched:
        cells[tuple(row[d] for d in dimensions)].append(int(row['task_success']))
    with (out / (name + '_counts.csv')).open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow([*dimensions, 'successes', 'denominator', 'percent'])
        for key, values in sorted(cells.items()):
            writer.writerow([*key, sum(values), len(values), round(100 * sum(values) / len(values), 4)])

with (out / 'analysis_status.json').open('w') as stream:
    json.dump({'requests': len(rows), 'statuses': dict(collections.Counter(r['status'] for r in rows)),
               'matched_responses': len(matched), 'excluded_groups': excluded}, stream, indent=2)
print('Wrote dataset, model, category, model-category, and problem counts.')
