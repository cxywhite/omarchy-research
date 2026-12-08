from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import hashlib,json,sys,re
from lxml import etree
from docx import Document
from docx.text.paragraph import Paragraph
sys.stdout.reconfigure(encoding='utf-8')
root=Path(r'/workspace\deliverables\2026-12-03');stage=root/'tmp/system-agent-workflows'
helper=root/'supporting-materials/clarity-review-2026-12-03/build_clarified_reports.py';scope={}
exec(compile(helper.read_text(encoding='utf-8').split('\nbaseline=json.loads',1)[0],str(helper),'exec'),scope)
out=stage/'drafts/final-v2';out.mkdir(exist_ok=False)
replacements={
 '2026年12月1日，':'',
 '2026年12月2日实验使用':'既有实验使用',
 'Omarchy 固定为2026年11月30日提交':'Omarchy 固定提交为',
 'Herdr 使用2026年12月3日拉取的':'Herdr 使用单独拉取的',
 '2026年12月3日隔离检查':'本轮隔离检查',
 '2026年12月1日真实 DSH':'DSH 真实任务',
 '2026年12月2日真实 Cline/Aider':'Cline/Aider 真实接入',
 '以上来自2026年12月2日真实客户端和固定响应服务实验':'以上来自既有真实客户端和固定响应服务实验',
 '2026年12月2日旧实验':'此前的三款客户端实验',
 '分别按日期列出':'分别按证据类型列出',
 '12月3日启动器与参数补测':'此前启动器与参数补测',
 '12月3日新增Pi工具':'此前 Pi 工具检查',
 '12月3日命令示例复核':'此前命令示例复核',
}
expected={x['file']:x['sha256'] for x in json.loads((stage/'validation/final-layout.json').read_text(encoding='utf-8'))}
changes=[]
for name,hash in expected.items():
 data=(stage/'drafts/final'/name).read_bytes();assert hashlib.sha256(data).hexdigest()==hash
 d=Document(BytesIO(data));edits=[]
 for el in d.element.xpath('//w:p'):
  p=Paragraph(el,d._body);old=p.text;new=old
  for a,b in replacements.items():new=new.replace(a,b)
  if new!=old:scope['rewrite'](p,new);edits.append({'before':old,'after':new})
 for p in d.paragraphs:
  assert p.text.startswith('修订日期') or not re.search(r'2026年\d+月\d+日',p.text),p.text
 xml=etree.tostring(d.element,encoding='UTF-8',xml_declaration=True,standalone=True);result=BytesIO()
 with ZipFile(BytesIO(data)) as source,ZipFile(result,'w') as dest:
  for entry in source.infolist():dest.writestr(entry,xml if entry.filename=='word/document.xml' else source.read(entry.filename))
 with (out/name).open('xb') as f:f.write(result.getvalue())
 reread=Document(out/name);assert [p.text for p in d.paragraphs]==[p.text for p in reread.paragraphs]
 key='research' if name.startswith('01') else 'experiments'
 with (out/(key+'.md')).open('xb') as f:f.write(scope['export_markdown'](reread).encode('utf-8'))
 changes.append({'file':name,'sha256':hashlib.sha256(result.getvalue()).hexdigest(),'changes':edits})
with (stage/'validation/date-simplification.json').open('x',encoding='utf-8') as f:json.dump(changes,f,ensure_ascii=False,indent=2)
print(json.dumps([{'file':x['file'],'changes':len(x['changes']),'sha256':x['sha256']} for x in changes],ensure_ascii=False))
