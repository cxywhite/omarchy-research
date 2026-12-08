from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from docx import Document
import json,hashlib,subprocess,sys,re
sys.stdout.reconfigure(encoding='utf-8')
root=Path(r'/workspace');delivery=root/'deliverables/2026-12-03';s=delivery/'tmp/system-agent-workflows'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
baseline=json.loads((s/'baseline.json').read_text(encoding='utf-8'))
assert all(sha(delivery/n)==h for n,h in baseline.items()),'Published baseline drifted'
test=json.loads((s/'tests/run-02/results.json').read_text(encoding='utf-8'))
assert len(test['cases'])==40 and all(c['passed'] for c in test['cases'])
source=root/'research-basecamp-omarchy-20261130'
hashes=test['source_sha256']
assert all(sha(source/'bin'/name)==h for name,h in hashes.items())
def git(*args,cwd):
 p=subprocess.run(['git',*args],cwd=cwd,check=True,capture_output=True,text=True,encoding='utf-8');return p.stdout.strip()
herdr=s/'sources/herdr'
assert git('rev-parse','HEAD',cwd=herdr)=='e8d7d9705a7a2c89cef4dd42079379f05685af87'
assert git('status','--porcelain',cwd=herdr)==''
manifest={
 'omarchy_commit':git('rev-parse','HEAD',cwd=source),
 'omarchy_source_sha256':hashes,
 'herdr':{'remote':git('remote','get-url','origin',cwd=herdr),'commit':git('rev-parse','HEAD',cwd=herdr),'worktree_clean':True,'files':{name:sha(herdr/name) for name in ['src/cli/agent.rs','docs/next/website/src/content/docs/agent-automation.mdx']}},
 'acquisition_note':'Herdr was fetched earlier in this task. The inherited execution record reports an initial Schannel credential error, followed by a successful command-scoped OpenSSL backend retry. TLS verification remained enabled; no global git configuration was changed. This manifest verifies the resulting checkout, not the failed network transaction.',
 'test_evidence':{'run_01':'preserved; invalid because boundary Python did not start reliably','run_02':'40 valid isolated checks; all assertions passed','results_sha256':sha(s/'tests/run-02/results.json'),'no_real_clients_or_models':True},
 'historical_evidence':['experiments/dsh-os-attribution-20261201-01/TEST-REPORT.md','experiments/agent-onboarding-from-zero-20261202-01/results/three-new-agent-onboarding-experiments.md']
}
for p in manifest['historical_evidence']:assert (root/p).is_file()
checks=[]
names=list(baseline)[:2]
for name in names:
 p=s/'drafts/final-v2'/name;d=Document(p);old=Document(s/'before'/name)
 with ZipFile(p) as new,ZipFile(s/'before'/name) as before:
  assert new.testzip() is None
  changed=[n for n in before.namelist() if before.read(n)!=new.read(n)]
  assert set(changed)<=set(['word/document.xml','word/numbering.xml'])
  ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
  oldxml=etree.fromstring(before.read('word/document.xml'));newxml=etree.fromstring(new.read('word/document.xml'))
  assert [etree.tostring(x) for x in oldxml.xpath('//w:sectPr',namespaces=ns)]==[etree.tostring(x) for x in newxml.xpath('//w:sectPr',namespaces=ns)]
 text='\n'.join(d.element.xpath('//w:t/text()'))
 assert '本轮隔离函数检查' not in text
 assert '账号管理与同客户端状态复用' not in text
 assert 'Pi 网页内容预处理' not in text
 assert not re.search(r'D:[/\\]|host-user|AppData',text)
 bms=d.element.xpath('//w:bookmarkStart/@w:name');assert len(bms)==len(set(bms))
 for code in d.element.xpath('//w:instrText/text()'):
  m=re.search(r'HYPERLINK\s+\\l\s+"([^"]+)"',code)
  if m:assert m.group(1) in bms,m.group(1)
 matrix=next(t for t in d.tables if t.cell(0,0).text=='客户端 ID')
 oldmatrix=next(t for t in old.tables if t.cell(0,0).text=='客户端 ID')
 assert [[c.text for c in row.cells] for row in matrix.rows[1:]]==[[c.text for c in row.cells] for row in oldmatrix.rows[1:]]
 if name.startswith('01'):
  assert len(d.tables[0].columns)==2 and len(d.tables[0].rows)==3
  assert not any('与 Omarchy 的关系' in c.text for row in d.tables[0].rows for c in row.cells)
  headings=[p.text for p in d.paragraphs if p.style.name=='Heading 1']
  assert headings.index('3 已登记与未登记 Agent 的接入流程和开发量')<headings.index('附录A 规则、记忆和工具分别由谁管理')
  for i in [66,68,70,72,73,74]:assert old.paragraphs[i].text in [p.text for p in d.paragraphs]
 else:
  cpu=next(t for t in d.tables if t.cell(0,0).text=='阶段')
  oldcpu=next(t for t in old.tables if t.cell(0,0).text=='阶段')
  assert [[c.text for c in row.cells] for row in cpu.rows]==[[c.text for c in row.cells] for row in oldcpu.rows]
  assert d.tables[0].cell(1,0).text=='本轮隔离检查'
  assert d.tables[0].cell(2,0).text=='DSH 真实任务'
  assert d.tables[0].cell(3,0).text=='Cline/Aider 真实接入'
 checks.append({'file':name,'sha256':sha(p),'native_tables':len(d.tables),'client_matrix_rows_preserved':len(matrix.rows)-1,'changed_package_parts':changed,'internal_references_valid':True,'section_geometry_preserved':True,'paragraphs':len(d.paragraphs)})
for path,data in [(s/'evidence/source-and-test-manifest.json',manifest),(s/'validation/content-and-integrity.json',checks)]:
 with path.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
print(json.dumps({'source_and_test_evidence_verified':True,'test_assertions_passed':40,'documents':checks},ensure_ascii=False,indent=2))
