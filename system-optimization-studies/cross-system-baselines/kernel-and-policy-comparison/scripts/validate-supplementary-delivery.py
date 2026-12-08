"""Validate completed experimental outputs and content; no report rendering."""
from pathlib import Path
from collections import Counter
import hashlib, json, re
ROOT=Path(__file__).resolve().parents[1]
WORKSPACE=ROOT.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(name):
    text=(ROOT/'evidence'/name).read_text(encoding='utf-8')
    assert 'GUEST_JOB_COMPLETE' in text, name
    return [json.loads(s) for s in text.splitlines() if s.startswith('{')]

main=rows('guest-supplement-tests-v1-relay-v2-output.txt')
migration=rows('guest-migration-recovery-v2-relay-v2-output.txt')
failed=rows('guest-migration-recovery-v1-relay-v2-output.txt')
cases=[r for r in main+migration if 'test' in r and isinstance(r.get('passed'),bool)]
assert len(cases)==26 and all(r['passed'] for r in cases)
assert len([r for r in failed if r.get('passed') is False])==5
post=next(r['actual'] for r in main if r.get('test')=='postflight')
assert post['test_units']['rc']==0 and not post['test_units']['stdout']
assert 'TasksCurrent=0' in post['research_slice']['stdout']
assert post['oomd_since_start']['rc']==0 and not post['oomd_since_start']['stdout']
native=(ROOT/'evidence/guest-supplement-final-native-output.txt').read_text(encoding='utf-8')
assert 'VERR_DUPLICATE' in native
final={'completed':False,'last_confirmed_check':'postflight of the 21-case batch','last_confirmed_values':post,
       'later_attempts':'keyboard relay lost or repeated input; Guest Control returned VERR_DUPLICATE',
       'recorded_limitation':'no claim that the later full environmental audit completed'}

preserved={
 'deliverables/2026-12-03/final-reports/01-omarchy-agent-features-report.docx':'d8cb0bfa610e4d18ab5921979f88199dbaaa7b2798eb896016ce5a8401e1463f',
 'deliverables/2026-12-03/final-reports/02-omarchy-system-comparison-report.docx':'1c1b083e1cd0c3165f9b3113f0ef665d8e753b2b24e445e1ad05a330f0da40ce',
 'deliverables/2026-12-04/system-comparison/drafts/system-report.md':'ed557bfce7c60fe8fa8d51a7bff9382b1075157b6c58c2dc24ad210049637f8f',
 'deliverables/2026-12-04/system-comparison/drafts/candidate-v1/02-omarchy-system-comparison-report.docx':'d1056611caaf786f7897062e6924159b7379c172e1253958308f0a171e1eb8b5',
}
for rel,expected in preserved.items():assert sha(WORKSPACE/rel)==expected,rel
docs=[ROOT/'drafts/system-report-content-v2.md',ROOT/'analysis/supplementary-experiments.md',
      ROOT/'analysis/next-experiment-priorities.md',ROOT/'analysis/supplement-troubleshooting.md',
      ROOT/'README.md',ROOT.parent/'README.md']
for p in docs:
    t=p.read_text(encoding='utf-8');assert t.strip() and '\ufffd' not in t
    for target in re.findall(r'\]\(([^)]+)\)',t):
        if target.startswith(('https://','http://','#')):continue
        assert (p.parent/target.split('#')[0]).resolve().exists(),(p.name,target)
report=docs[0].read_text(encoding='utf-8')
for n in range(8,15):assert f'E{n:02d}' in report
assert re.findall(r'^图 (\d+)\s',report,re.M)==[str(i) for i in range(1,10)]
for bad in [r'(?<![A-Za-z])[A-Za-z]:[\\/]',r'(?i)host-user',r'/var/tmp',r'/home/\w+',r'\[\[']:
    assert not re.search(bad,report),bad
assert '待测试' not in report
sources=json.loads((ROOT/'validation/supplement-source-selection-v1.json').read_text())
for source in sources:assert sha(ROOT/'sources'/source['source'])==source['source_sha256']
record={
 'completed_supplement_cases':len(cases),'passed':sum(r['passed'] for r in cases),
 'case_counts_by_group':dict(Counter(r['test'] for r in cases)),
 'first_migration_round':'five harness failures retained; CRLF diagnosed; five canonical-source retests passed',
 'originals_sha256_preserved':preserved,
 'documents':[{ 'path':str(p.relative_to(WORKSPACE)).replace('\\','/'),'sha256':sha(p)} for p in docs],
 'final_guest_check':final,'references_resolved':True,'privacy_check_passed':True,
 'layout_work':'paused; existing Word candidate and formal reports unchanged',
}
p=ROOT/'validation/supplementary-delivery.json'
with p.open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
assert json.loads(p.read_text(encoding='utf-8'))==record
print(json.dumps({'cases':len(cases),'passed':26,'retained_originals':len(preserved),'checked_documents':len(docs),'latest_full_guest_audit_completed':False,'earlier_batch_postflight_verified':True,'validation':p.name}))
