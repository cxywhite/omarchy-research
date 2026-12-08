from pathlib import Path
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile
import hashlib,json,sys,re
from lxml import etree
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
sys.stdout.reconfigure(encoding='utf-8')
root=Path(r'/workspace\deliverables\2026-12-03')
stage=root/'tmp/system-agent-workflows';out=stage/'drafts/final';out.mkdir(exist_ok=False)
helper=root/'supporting-materials/clarity-review-2026-12-03/build_clarified_reports.py'
scope={};exec(compile(helper.read_text(encoding='utf-8').split('\nbaseline=json.loads',1)[0],str(helper),'exec'),scope)
def create(p,b):
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
def bodyp(doc,template,text):
 el=OxmlElement('w:p')
 if template._p.pPr is not None:el.append(deepcopy(template._p.pPr))
 p=Paragraph(el,doc._body)
 run=next((r for r in template.runs if r.text.strip() and r.bold is not True),template.runs[0])
 scope['add_markdown'](p,text,deepcopy(run._r.rPr));return el
records=[]
for key,version,name in [('research','v3','01-omarchy-system-agent-research-reviewed.docx'),('experiments','v2','02-omarchy-system-agent-experiments-reviewed.docx')]:
 path=stage/'drafts'/version/name;before=path.read_bytes();d=Document(BytesIO(before));orig=Document(stage/'before'/name)
 changes=[]
 if key=='research':
  mapping={'2 崩溃事件筛选与诊断任务交接':28,'3 已登记与未登记 Agent 的接入流程和开发量':37,'4 多 Agent 控制与系统登录衔接':50,'附录B 技术归属对照与建设参考':110,'附录C 各客户端的安装、规则与恢复支持':121,'附录D 源码与证据索引':125}
  for p in d.paragraphs:
   if p.text in mapping:
    old=p._p.pPr
    if old is not None:p._p.remove(old)
    p._p.insert(0,deepcopy(orig.paragraphs[mapping[p.text]]._p.pPr));changes.append('restore heading pagination: '+p.text)
  t=d.tables[0];assert len(t.rows)==3 and len(t.columns)==2
  for row in t.rows[:-1]:
   for c in row.cells:
    for p in c.paragraphs:p.paragraph_format.keep_with_next=True
  prev=t._tbl.getprevious();Paragraph(prev,d._body).paragraph_format.keep_with_next=True
  changes.append('keep the three-row skills comparison together')
  t=next(t for t in d.tables if t.cell(0,0).text=='对照对象与层级')
  target=t.cell(1,2).paragraphs[0];neighbor=t.cell(2,2).paragraphs[0]
  if target._p.pPr is not None:target._p.remove(target._p.pPr)
  target._p.insert(0,deepcopy(neighbor._p.pPr))
  sample=next(r for r in neighbor.runs if r.text.strip())
  for run in target.runs:
   if not run.text:continue
   props=run._r.get_or_add_rPr()
   for tag in ['rFonts','sz','szCs']:
    for node in list(props.findall(qn('w:'+tag))):props.remove(node)
    setting=sample._r.rPr.find(qn('w:'+tag))
    if setting is not None:props.append(deepcopy(setting))
  changes.append('match changed Pi comparison cell to its neighboring cell')
 else:
  table=next(t for t in d.tables if t.cell(0,0).text=='问题' and t.cell(0,1).text=='首次结果')
  anchor=next(p for p in d.paragraphs if p.text=='附录C 证据索引')
  head=next(p for p in d.paragraphs if p.text.startswith('B.3 '));body=next(p for p in d.paragraphs if p.text.startswith('历史虚拟机运行记录'))
  table._tbl.getparent().remove(table._tbl)
  anchor._p.addprevious(bodyp(d,head,'B.4 历史接入中的失败与复测'))
  anchor._p.addprevious(bodyp(d,body,'下表保留既有客户端的验收问题，作为历史背景，不计入本轮40项检查。重点是分别核对规则读取、实际请求、任务结束和后台进程。 [M组；S组；Z组；O015–O016]'))
  anchor._p.addprevious(table._tbl);changes.append('move historical failure table to appendix B.4')
  p=next(p for p in d.paragraphs if p.text.startswith('已有入口省去名称'))
  scope['rewrite'](p,'已有入口省去名称与任务参数的开发，但仍需要配置真实客户端。未登记客户端多做这两处适配，再处理运行时与进程差异。Codex 本轮仅核对脚本交接；DSH 的真实调用以及 Cline、Aider 的固定响应接口实验分别按日期列出。')
  p=next(p for p in d.paragraphs if p.text.startswith('首轮环境错误保留'))
  scope['rewrite'](p,p.text.replace('新建 run-02 完成40项检查','另建复测目录完成40项检查'))
  cap=next(p for p in d.paragraphs if p.style.name=='Caption')
  scope['rewrite'](cap,cap.text.replace('图3','图2'))
  diagram=next(p for p in d.paragraphs if p.text.startswith('原版 Omarchy\n'))
  diagram._p.addnext(bodyp(d,cap,'图1　原版入口与研究适配副本分别验收；启动、任务和恢复是不同能力。'))
  changes.append('clarify evidence scope and number the two diagrams')
 xml=etree.tostring(d.element,encoding='UTF-8',xml_declaration=True,standalone=True);payload=BytesIO()
 with ZipFile(BytesIO(before)) as src,ZipFile(payload,'w') as dest:
  for entry in src.infolist():dest.writestr(entry,xml if entry.filename=='word/document.xml' else src.read(entry.filename))
 result=payload.getvalue();create(out/name,result)
 reread=Document(out/name);assert [p.text for p in d.paragraphs]==[p.text for p in reread.paragraphs]
 with ZipFile(out/name) as z:assert z.testzip() is None
 create(out/(key+'.md'),scope['export_markdown'](reread).encode('utf-8'))
 records.append({'file':name,'sha256':hashlib.sha256(result).hexdigest(),'changes':changes})
create(stage/'validation/final-layout.json',(json.dumps(records,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(records,ensure_ascii=False,indent=2))
