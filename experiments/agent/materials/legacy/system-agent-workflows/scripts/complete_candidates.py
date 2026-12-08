from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from copy import deepcopy
import json, hashlib, sys
from lxml import etree
from docx import Document
from docx.oxml.ns import qn
sys.stdout.reconfigure(encoding='utf-8')
stage=Path(r'/workspace\deliverables\2026-12-03\tmp\system-agent-workflows')
code=(stage/'scripts/build_reports.py').read_text(encoding='utf-8')
head=code.split("\nr=Editor(",1)[0].replace('DRAFT.mkdir(exist_ok=False)','assert DRAFT.is_dir()').replace('VALID.mkdir(exist_ok=False)','assert VALID.is_dir()')
scope={};exec(compile(head,'build_reports.py:definitions','exec'),scope)
scope['research_result']=json.loads((stage/'validation/build-v2/research-build.json').read_text(encoding='utf-8'))
assert not (stage/'drafts/v2/02-omarchy-system-agent-experiments-reviewed.docx').exists()
tail="e=Editor("+code.split("\ne=Editor(",1)[1]
exec(compile(tail,'build_reports.py:experiments','exec'),scope)

# Restore the fixed-version table omitted by the research source-introduction edit.
# The substantive research candidate is already built; only this table is added.
path=stage/'drafts/v2/01-omarchy-system-agent-research-reviewed.docx'
before=path.read_bytes();doc=Document(BytesIO(before))
assert len(doc.tables)==6
old=Document(stage/'before/01-omarchy-system-agent-research-reviewed.docx')
table=deepcopy(old.tables[7]._tbl)
for row in list(table.findall(qn('w:tr'))):
    label=''.join(row.findall(qn('w:tc'))[0].xpath('.//w:t/text()'))
    if label in ['Cerebrum（AIOS SDK）','Codex 上游','OpenCode 上游']:table.remove(row)
row=deepcopy(table.findall(qn('w:tr'))[1])
for cell,value in zip(row.findall(qn('w:tc')),['Herdr','固定提交；e8d7d9705a7a','Agent 控制接口与 Omarchy 系统封装的归属']):
    p=cell.find(qn('w:p'));t=p.xpath('.//w:t');assert len(t)==1;t[0].text=value
table.append(row)
for el in table.iter():
    for key in list(el.attrib):
        if key.startswith('{http://schemas.microsoft.com/office/word/2010/wordml}'):el.attrib.pop(key)
anchor=next(p for p in doc.paragraphs if p.text.startswith('SRC01'))
anchor._p.addprevious(table)
payload=BytesIO();xml=etree.tostring(doc.element,encoding='UTF-8',xml_declaration=True,standalone=True)
with ZipFile(BytesIO(before)) as src,ZipFile(payload,'w') as dst:
    for entry in src.infolist():dst.writestr(entry,xml if entry.filename=='word/document.xml' else src.read(entry.filename))
out=stage/'drafts/v3';out.mkdir(exist_ok=False)
scope['create'](out/path.name,payload.getvalue())
actual=Document(out/path.name);assert len(actual.tables)==7
scope['create'](out/'research.md',scope['export_markdown'](actual).encode('utf-8'))
with ZipFile(out/path.name) as z:assert z.testzip() is None
record={'file':str(out/path.name),'sha256':hashlib.sha256(payload.getvalue()).hexdigest(),'added_table':'fixed source snapshots','tables':len(actual.tables)}
scope['create'](stage/'validation/research-table-restoration.json',(json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(record,ensure_ascii=False))
