"""Replay synthetic snapshot selection from fixed Snapper source."""
import hashlib
import json
from pathlib import Path
import re

base = Path(__file__).resolve().parents[3]
task = Path(__file__).resolve().parents[1]
source = base / 'deliverables/2026-12-03/omarchy-system-attribution/tmp/sources/snapper/client/cleanup.cc'
template = base / 'research-basecamp-omarchy-20261130/default/snapper/root'
setup = base / 'research-basecamp-omarchy-20261130/install/config/snapper.sh'
migration = base / 'research-basecamp-omarchy-20261130/migrations/1784809452.sh'
out = task / 'evidence/snapshot-replay-01.json'
assert not out.exists()
s = source.read_text(encoding='utf-8')
assert all(x in s for x in ('ret.push_front(it);', 'ret.reverse();',
    'num_important < parameters.limit_important.value(value)',
    'return it->getDate() > t;', 'filter_pre_post(snapshots, tmp);'))
assert 'install -m 0644 "$template" "$SNAPPER_CONFIG_PATH"' in setup.read_text(encoding='utf-8')
assert 'TIMELINE_CREATE="no"' in migration.read_text(encoding='utf-8')
new = dict(re.findall(r'^([A-Z_]+)="([^"]*)"$', template.read_text(encoding='utf-8'), re.M))
old = dict(NUMBER_LIMIT='25', NUMBER_LIMIT_IMPORTANT='10', NUMBER_MIN_AGE='7200', TIMELINE_CREATE='yes')

def candidates(rows, policy, now):
    """Transcribe NumberCleaner::calculate_candidates and Cleaner::filter."""
    newest = list(reversed([r for r in rows if r['cleanup'] == 'number']))
    num = imp = 0
    drop = []
    for r in newest:
        keep = False
        if imp < int(policy['NUMBER_LIMIT_IMPORTANT']) and r['important']:
            imp += 1
            keep = True
        if num < int(policy['NUMBER_LIMIT']):
            num += 1
            keep = True
        if not keep:
            drop.append(r)
    drop.reverse()
    drop = [r for r in drop if not r.get('active') and not r.get('default')
            and r['time'] <= now - int(policy['NUMBER_MIN_AGE'])]
    ids = {r['id'] for r in drop}
    return [r['id'] for r in drop if not r.get('pair') or r['pair'] in ids]

now = 1000000000
initial = [dict(id=i, time=now - 7201 - i*60, cleanup='number', important=i in (2, 7))
           for i in range(1, 16)]
pairs = [dict(id=i, time=now - 90 - (i-16)*15, cleanup='number', important=False,
              pair=i+1 if i%2 == 0 else i-1) for i in range(16, 22)]
policies = {'user': old, 'omarchy': new,
            'age-restored': {**new, 'NUMBER_MIN_AGE': '7200'},
            'limits-restored': {**new, 'NUMBER_LIMIT': '25', 'NUMBER_LIMIT_IMPORTANT': '10'}}
cases = []
for name, rows in [('latest-restore', initial), ('after-three-pairs', initial+pairs)]:
    for policy_name, policy in policies.items():
        drop = candidates(rows, policy, now)
        cases.append(dict(scene=name, policy=policy_name, proposed_delete=drop,
                          retained=[r['id'] for r in rows if r['id'] not in drop],
                          restore_15_retained=15 not in drop))
boundary = candidates([dict(id=i, time=now-(7200 if i == 30 else 7199),
                            cleanup='number', important=False) for i in (30, 31)],
                      {**old, 'NUMBER_LIMIT': '0', 'NUMBER_LIMIT_IMPORTANT': '0'}, now)
assert boundary == [30]
assert candidates(initial, new, now) == [1, 3, 4, 5, 6, 8, 9, 10]
assert 15 in candidates(initial+pairs, new, now)
assert 15 not in candidates(initial+pairs, old, now)
timeline = [dict(scene=name, proposed_delete=[22, 23] if config and
                 config.get('TIMELINE_CREATE') == 'no' else []) for name, config in
            [('original-yes', old), ('templated-no', new), ('unreadable', None)]]
paths = (source, template, setup, migration)
record = dict(method='Source-anchored Python transcription, not compiled Snapper; no deletion',
              sources={str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in paths}, input=dict(now=now, initial=initial, pairs=pairs, policies=policies),
              config_list_before=['root', 'home'], config_list_after=['root'],
              cases=cases, age_boundary_proposed_delete=boundary, timeline=timeline)
out.write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
assert json.loads(out.read_text(encoding='utf-8')) == record
print(json.dumps({'cases': cases, 'timeline': timeline, 'boundary': boundary}, indent=2))
