"""Validate completed paired matrices before creating fresh final analysis directories."""
import json,pathlib,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
for machine in ['arch4g','omarchy4g']:
 for phase,count in [('w1',39),('w2',52),('aux',30),('throughput',8),('model',24)]:
  ledger=ROOT/'evidence'/f'matrix-{machine}-{phase}-a.jsonl';rows=[json.loads(l) for l in ledger.read_text().splitlines()];success={v['job']['label'] for v in rows[1:] if v['exit_code']==0}
  if machine=='arch4g' and phase=='model':
   more=[json.loads(l) for l in (ROOT/'evidence/matrix-arch4g-model-a-continuation-01.jsonl').read_text().splitlines()];assert all(v['exit_code']==0 for v in more[1:]);success|={v['job']['original_label'] for v in more[1:]}
  assert len(rows[0]['plan'])==count and success=={v['label'] for v in rows[0]['plan']},(machine,phase)
for script,label in [('validate-matrix-evidence.py','matrix-evidence-audit-final-01'),('analyze-community.py','paired-community-final-01'),('analyze-models.py','paired-model-final-01'),('analyze-throughput.py','paired-throughput-final-01'),('analyze-idle.py','paired-idle-final-01')]:
 r=subprocess.run([sys.executable,'-B',str(ROOT/'scripts'/script),label],capture_output=True,text=True,encoding='utf-8');print(r.stdout,flush=True)
 assert r.returncode==0,r.stderr
expected={'cpu':130,'expansion':24,'mechanism':12,'lifecycle':10,'failed_formal':0}
assert json.loads((ROOT/'analysis/paired-community-final-01/summary.json').read_text())['counts']==expected
assert len(json.loads((ROOT/'analysis/paired-model-final-01/rounds.json').read_text()))==36
assert len(json.loads((ROOT/'analysis/paired-throughput-final-01/rounds.json').read_text()))==12
assert len(json.loads((ROOT/'analysis/paired-idle-final-01/rounds.json').read_text()))==6
for script in ['validate-final-supporting-evidence.py','analyze-paired-policy-effects.py']:
 r=subprocess.run([sys.executable,'-B',str(ROOT/'scripts'/script)],capture_output=True,text=True,encoding='utf-8');print(r.stdout,flush=True)
 assert r.returncode==0,r.stderr
print(json.dumps({'complete':True,'formal_performance_rounds':224,'idle_observations':6}))
