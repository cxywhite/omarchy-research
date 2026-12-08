from pathlib import Path
from io import BytesIO
from copy import deepcopy, copy
from zipfile import ZipFile
from collections import Counter
import hashlib, json, re, sys, uuid
from lxml import etree as E
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'/workspace');DEL=ROOT/'deliverables/2026-12-03';WORK=DEL/'analysis/skills-comparison'
TARGET=DEL/'01-omarchy-system-agent-research-reviewed.docx'
EXPECTED='ac33e06ae16a2b28f0e687b3a832c990eac2576232be567f536ceb237947b95c'
PEERS=DEL/'supporting-materials/source-agent-revision/peer-repos'
helper=DEL/'supporting-materials/clarity-review-2026-12-03/build_clarified_reports.py'
scope={};exec(compile(helper.read_text(encoding='utf-8').split('\nbaseline=json.loads',1)[0],str(helper),'exec'),scope)
rewrite=scope['rewrite'];add_md=scope['add_markdown'];plain=scope['plain'];export=scope['export_markdown']
def sha(b):return hashlib.sha256(b).hexdigest()
def create(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
raw=TARGET.read_bytes();assert sha(raw)==EXPECTED,'Report drifted; inspect current copy'
create(WORK/'before/01-omarchy-system-agent-research-reviewed.docx',raw)
create(WORK/'before/README.md',(DEL/'README.md').read_bytes())
protected={n:sha((DEL/n).read_bytes()) for n in ['02-omarchy-system-agent-experiments-reviewed.docx','03-omarchy-system-agent-results.csv']}
doc=Document(BytesIO(raw));body=doc.element.body;old=list(body);assert len(old)==141
before_tables=[E.tostring(t._tbl) for t in doc.tables]
changes=[]
def write(i,text):
 p=Paragraph(old[i],doc._body);a,b=rewrite(p,text);changes.append({'body_index':i,'before':a,'after':b});return old[i]
def set_span(p,oldtext,newtext):
 assert p.text.count(oldtext)==1,(oldtext,p.text)
 a=p.text;matches=[n for n in p._p.xpath('.//w:t') if oldtext in (n.text or '')]
 assert len(matches)==1,('Replacement crosses a native formatting boundary',oldtext)
 matches[0].text=matches[0].text.replace(oldtext,newtext)
 assert p.text==a.replace(oldtext,newtext)
 changes.append({'before':a,'after':p.text})

def field(label,instruction,base):
 nodes=[]
 for typ in ['begin','instruction','separate','result','end']:
  r=OxmlElement('w:r')
  if typ in ['begin','separate','end']:
   x=OxmlElement('w:fldChar');x.set(qn('w:fldCharType'),typ);r.append(x)
  elif typ=='instruction':
   x=OxmlElement('w:instrText');x.set(qn('xml:space'),'preserve');x.text=' '+instruction+' ';r.append(x)
  else:
   rp=deepcopy(base) if base is not None else OxmlElement('w:rPr')
   for x in list(rp):
    if x.tag==qn('w:color'):rp.remove(x)
   x=OxmlElement('w:color');x.set(qn('w:val'),'0563C1');rp.append(x);r.append(rp)
   x=OxmlElement('w:t');x.text=label;r.append(x)
  nodes.append(r)
 return nodes

def refs(para):
 for run in list(para._p):
  if run.tag!=qn('w:r'):continue
  ts=run.findall(qn('w:t'))
  if len(ts)!=1:continue
  text=ts[0].text or '';matches=list(re.finditer(r'SRC\d{2}',text))
  if not matches:continue
  offset=0
  for m in matches:
   if m.start()>offset:
    r=deepcopy(run);r.find(qn('w:t')).text=text[offset:m.start()];run.addprevious(r)
   for node in field(m.group(),f'HYPERLINK \\l "ref_{m.group()}"',run.find(qn('w:rPr'))):run.addprevious(node)
   offset=m.end()
  if offset<len(text):
   r=deepcopy(run);r.find(qn('w:t')).text=text[offset:];run.addprevious(r)
  para._p.remove(run)

def new(template,text):
 n=deepcopy(old[template])
 for child in list(n):
  if child.tag!=qn('w:pPr'):n.remove(child)
 n.set(qn('w14:paraId'),uuid.uuid4().hex[:8].upper())
 p=Paragraph(n,doc._body);basep=Paragraph(old[template],doc._body)
 base=next((r for r in basep.runs if r.text.strip() and r.bold is not True),basep.runs[0])
 add_md(p,text,deepcopy(base._r.rPr));refs(p);assert p.text==plain(text)
 return n

# Keep the five-section structure and numbering, without a priority ranking.
write(1,'项目特点与具体优化总结，以及逐项源码、示例与验证说明')
write(3,'总结：Omarchy 的项目特点与优化点')
write(4,'**本文归纳五项项目实现与优化：系统操作 skills 的分发与版本对应、崩溃任务交接、账号状态共享、Pi 网页输入整理，以及系统更新规则。** 以下编号仅对应正文第1—5节，不表示优先级。 [SRC05、SRC09、SRC10、SRC13、SRC14、SRC18]')
write(5,'项目特点按“相对所对照基础组件具体改了什么”说明。对已有类似机制的项目，进一步比较触发方式、适用对象和实现范围；客户端接入及完整技术对照放在附录。')
write(6,'**系统操作 skills 的分发与版本对应（维护优化）。** 升级迁移为已有安装补齐 skills；开发源码切换时调整技能目录链接，并保留用户同名内容。')
write(11,'1 系统操作 skills 的分发与版本对应')
write(12,'1.1 这些内容就是 skill：入口说明与主题文档')
write(13,'**这里的“指南”是 skill 中的操作说明。** 一个 skill 目录包含入口文件 `SKILL.md`，也可以附带主题文档。例如 `omarchy/SKILL.md` 定义适用场景与总体规则，并指引 Agent 读取 `system.md` 等文件。Omarchy 编写这些内容，再把整个 skill 目录链接到客户端读取的位置。 [SRC05]')
write(17,'这些系统操作 skills 覆盖系统配置、源码贡献、崩溃诊断，以及应用、游戏、插件和主题创建。具体内容说明可以改哪些配置、使用什么命令、如何核验；客户端负责发现和读取。 [SRC05]')
write(18,'default/agents/skills/\n  omarchy/                  <- 一个 skill 目录\n    SKILL.md                <- 入口、适用场景与操作规则\n    system.md               <- 系统配置与维护的主题说明\n    hyprland.md、apps.md 等  <- 其他主题说明')
write(19,'图1　skill 是完整的知识目录；“主题指南”是其中的说明文档。')
write(14,'1.2 两个使用场景：用户升级与开发源码切换')
ordinary=new(5,'**普通用户：更新后补齐新增 skills。** 迁移脚本记录了旧问题：只在首次登录时建链接，后来新增的 skill 没有进入已有安装。系统更新执行对应迁移时，重新建立目录链接，让这些客户端可以发现新增内容。 [SRC22]')
developer=new(5,'**开发者：让 skills 对应当前测试的源码。** 执行 `omarchy dev link` 时，如果目标源码树提供链接脚本，就把项目维护的链接指向该源码树；用户自己的同名目录或其他来源链接保留。触发点是配置、迁移或源码切换流程。 [SRC22]')
write(15,'普通用户更新系统 -> 对应迁移调用链接脚本\n开发者切换源码   -> dev link 调用目标源码树的链接脚本\n                          |\n                          v\n把项目 skill 目录链接到客户端技能目录\n保留用户自己的同名内容')
write(16,'1.4 验证依据：源码核对、客户端实验与重载检查')
write(20,'**Omarchy 源码核对。** 链接脚本从指定源码树取 skill 目录，按规则保留用户同名内容；既有结构检查核对了源码树选择规则。下列客户端实验另检查 skill 内容是否进入请求。 [SRC05；N096]')
write(21,'**既有客户端实验。** OpenCode、Goose、Cline 调用各自的 skill 工具后，说明文件中的预设标记出现在后续模型请求中。Goose、Cline 使用研究中补充的入口；结果验证了这些接入方式。 [S005–S009]')
comparison_heading=new(12,'1.3 其他项目有相近能力，差别在分发对象和触发方式')
comparison_intro=new(5,'**加载或更新 skill 已有其他实现。** Agno AgentOS 使用本地加载器和重载方法，Pi 提供资源包更新。Omarchy 这一项的具体做法，是将系统操作 skills 同时分发到多个客户端目录，并接入系统维护与开发切换流程。 [SRC23、SRC24]')

# Use the existing three-column source-comparison table as the native template.
template=old[99];new_table=deepcopy(template)
assert len(new_table.findall(qn('w:tr')))==4
table_values=[
 ['对照项目','已确认的相近能力','与 Omarchy 的关系'],
 ['Agno AgentOS','LocalSkills 读取 SKILL.md；Skills.reload() 重新扫描目录，纳入新增 skill。 [SRC23]','服务 Agno 应用内的 Agent。Omarchy 则把 skill 目录分发给多个外部客户端。'],
 ['Pi 客户端','支持 npm、Git 和本地资源包；包可包含 skills，能更新、固定版本和重新加载。 [SRC24]','管理 Pi 的资源。Omarchy 另把技能目录与系统升级、开发源码切换相连接。'],
 ['AIOS 与 Cerebrum','按作者、名称和版本下载、缓存及加载 Agent 程序包。 [SRC25]','这是 Agent 程序分发。本次核对的内核与 SDK 加载代码中，未找到对应的 SKILL.md 分发流程。']
]
for row,values in zip(new_table.findall(qn('w:tr')),table_values):
 for cell,text in zip(row.findall(qn('w:tc')),values):
  ps=cell.findall(qn('w:p'));first=ps[0]
  for n in ps[1:]:cell.remove(n)
  for child in list(first):
   if child.tag!=qn('w:pPr'):first.remove(child)
  pp=first.find(qn('w:pPr'))
  if pp is not None:
   for child in list(pp):
    if child.tag==qn('w:numPr'):pp.remove(child)
  header=(values is table_values[0])
  basep=Paragraph(template.findall(qn('w:tr'))[0 if header else 1].findall(qn('w:tc'))[0].find(qn('w:p')),doc._body)
  base=deepcopy(basep.runs[0]._r.rPr)
  if not header and base is not None:
   for child in list(base):
    if child.tag==qn('w:b'):base.remove(child)
   x=OxmlElement('w:b');x.set(qn('w:val'),'0');base.append(x)
  p=Paragraph(first,doc._body);add_md(p,text,base);refs(p)
for n in new_table.iter():
 if qn('w14:paraId') in n.attrib:n.set(qn('w14:paraId'),uuid.uuid4().hex[:8].upper())
comparison_limit=new(5,'**归属判断。** 这项属于系统操作 skills 的分发与版本一致性维护。相近的加载、重载和包版本机制已存在；Omarchy 的可辨识部分，是面向多个本机客户端的目录规则与操作系统维护流程的结合。比较范围为表列固定源码版本。 [SRC22、SRC23、SRC24、SRC25]')
agno_probe=new(5,'**本轮隔离函数检查。** 在合成目录中运行 Agno 原始加载和重载方法（关闭格式校验）：新增 beta 后，已加载列表仍只有 alpha；调用 `reload()` 后出现 alpha、beta。改用另一份目录并重载，列表也随之更新。检查范围为目录发现与内存列表更新。 [SRC23；SK001–SK004]')

# Replace section 1 locally, preserving all other native blocks.
section1=[old[11],old[12],old[13],old[18],old[19],old[17],old[14],ordinary,developer,old[15],comparison_heading,comparison_intro,new_table,comparison_limit,old[16],old[20],old[21],agno_probe]
for n in section1:old[22].addprevious(n)

# Keep terminology and attribution consistent at related locations.
for i in [45,46,61,62]:
 p=Paragraph(old[i],doc._body)
 mapping={45:('系统指南','系统操作 skills'),46:('与运行版本关联的系统指南','与源码对应的系统操作 skills'),61:('指南使用','skills 使用'),62:('准备任务和指南','准备任务和 skill 说明')}
 a,b=mapping[i];set_span(p,a,b)
write(107,'可以按建设场景参考本文五项实现：系统操作 skills 的分发与版本对应、崩溃任务交接、账号状态共享、Pi 网页输入整理，以及更新状态管理。分别明确适用对象、客户端范围和验收条件。')
write(109,'Omarchy 的参考价值集中在具体行为变化：skills 能及时分发并对应源码，崩溃事实与方法一起交接，同客户端账号共享指定状态，网页输入先整理，更新有明确完成条件。各项分别与现有能力对照，不以编号表达优先级。')
for index,replacements in [(73,[('Omarchy skills 与主题指南','Omarchy 系统操作 skills'),('分发项目指南；管理的链接指向选定源码树','分发 skill 目录；项目链接指向所选源码树')]),(99,[('加入系统指南','加入系统操作 skills')]),(108,[('将项目指南与运行源码关联','维护系统 skills 的分发与版本对应'),('源码切换时更新项目管理的链接，保留用户同名内容','升级迁移补齐 skills；开发切换指向相应源码，保留用户同名内容'),('集中维护系统操作知识，并尊重用户覆盖','普通用户获得新增 skills；开发者减少代码与说明的版本错配')])]:
 table=Table(old[index],doc._body)
 for a,b in replacements:
  found=[p for row in table.rows for cell in row.cells for p in cell.paragraphs if a in p.text]
  assert len(found)==1,(index,a,len(found));set_span(found[0],a,b)
set_span(Paragraph(old[123],doc._body),'版本关联的 skills 分发与系统指南','skills 目录链接与系统操作说明')

# Fixed-version primary sources for the added comparison.
omarchy=ROOT/'research-basecamp-omarchy-20261130';agno=PEERS/'agno-v3.1.12';pi=PEERS/'pi-upstream';aios=PEERS/'aios-v0.3.0';cerebrum=WORK/'sources/cerebrum'
source_specs=[
 ('SRC22','Omarchy skills 的升级补齐与开发切换',[
  ('omarchy',omarchy,'omacom/omarchy','58a8c6aec092c4dd92fce019d941d0dc63794209','migrations/1794988405.sh',1,6),
  ('omarchy',omarchy,'omacom/omarchy','58a8c6aec092c4dd92fce019d941d0dc63794209','bin/omarchy-dev-link',117,123),
  ('omarchy',omarchy,'omacom/omarchy','58a8c6aec092c4dd92fce019d941d0dc63794209','bin/omarchy-provision-user',84,86),
  ('omarchy',omarchy,'omacom/omarchy','58a8c6aec092c4dd92fce019d941d0dc63794209','bin/omarchy-update',110,119)]),
 ('SRC23','Agno 本地 skills 加载、重载及 AgentOS 接入',[
  ('agno',agno,'agno-agi/agno','9195f9e2a293c1997bf186f45fcdc3ff47520bf2','libs/agno/agno/skills/loaders/local.py',12,63),
  ('agno',agno,'agno-agi/agno','9195f9e2a293c1997bf186f45fcdc3ff47520bf2','libs/agno/agno/skills/agent_skills.py',29,61),
  ('agno',agno,'agno-agi/agno','9195f9e2a293c1997bf186f45fcdc3ff47520bf2','cookbook/05_agent_os/23_skills/basic.py',33,56)]),
 ('SRC24','Pi 资源包更新、版本固定与 skills 重载',[
  ('pi',pi,'earendil-works/pi','4fcd17e92adaf1595e206768dbbd2904b1147595','packages/coding-agent/docs/packages.md',1,76),
  ('pi',pi,'earendil-works/pi','4fcd17e92adaf1595e206768dbbd2904b1147595','packages/coding-agent/src/core/package-manager.ts',1193,1243),
  ('pi',pi,'earendil-works/pi','4fcd17e92adaf1595e206768dbbd2904b1147595','packages/coding-agent/src/core/resource-loader.ts',888,909)]),
 ('SRC25','AIOS 与 Cerebrum 的 Agent 程序包分发',[
  ('aios',aios,'agiresearch/AIOS','63120812f13a8f00f5c1e5eaed8bc9fd66d9f48b','aios/hooks/modules/agent.py',10,45),
  ('cerebrum',cerebrum,'agiresearch/Cerebrum','ab7e434aa9cf3109ffd819779c06c08569218c71','cerebrum/manager/agent.py',103,155),
  ('cerebrum',cerebrum,'agiresearch/Cerebrum','ab7e434aa9cf3109ffd819779c06c08569218c71','cerebrum/manager/agent.py',342,349),
  ('cerebrum',cerebrum,'agiresearch/Cerebrum','ab7e434aa9cf3109ffd819779c06c08569218c71','cerebrum/manager/agent.py',451,543)])]
source_map=[]
bookmark_id=max(int(n.get(qn('w:id'))) for n in doc.element.iter(qn('w:bookmarkStart')))+1
for sid,title,files in source_specs:
 n=new(123,'');p=Paragraph(n,doc._body)
 base=deepcopy(Paragraph(old[123],doc._body).runs[0]._r.rPr)
 for child in list(base):
  if child.tag in [qn('w:b'),qn('w:color')]:base.remove(child)
 zero=OxmlElement('w:b');zero.set(qn('w:val'),'0');base.append(zero)
 start=OxmlElement('w:bookmarkStart');start.set(qn('w:id'),str(bookmark_id));start.set(qn('w:name'),'ref_'+sid);n.append(start)
 add_md(p,'**'+sid+'　'+title+'。** ',base)
 rows=[]
 for k,(repo,tree,remote,commit,rel,lo,hi) in enumerate(files):
  path=tree/rel;assert path.is_file();lines=path.read_text(encoding='utf-8').splitlines();assert hi<=len(lines)
  url=f'https://github.com/{remote}/blob/{commit}/{rel}#L{lo}-L{hi}'
  for item in field(f'{rel}，L{lo}–{hi}',f'HYPERLINK "{url}"',base):n.append(item)
  add_md(p,'；' if k<len(files)-1 else '。',base)
  rows.append({'repository':repo,'commit':commit,'path':str(path),'relative_path':rel,'line_start':lo,'line_end':hi,'sha256':sha(path.read_bytes()),'url':url})
 end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(bookmark_id));n.append(end);bookmark_id+=1
 body[-1].addprevious(n);source_map.append({'id':sid,'title':title,'files':rows})

versions=[t for t in doc.tables if t.rows[0].cells[0].text=='对象'];assert len(versions)==1
v=versions[0];row=deepcopy(v.rows[-1]._tr)
for cell,value in zip(row.findall(qn('w:tc')),['Cerebrum（AIOS SDK）','固定提交；ab7e434aa9cf','Agent 程序包下载、版本与加载']):
 ps=cell.findall(qn('w:p'));p=Paragraph(ps[0],doc._body)
 for n in ps[1:]:cell.remove(n)
 for n in list(p._p):
  if n.tag!=qn('w:pPr'):p._p.remove(n)
 rp=deepcopy(v.rows[-1].cells[0].paragraphs[0].runs[0]._r.rPr);add_md(p,value,rp)
for n in row.iter():
 if qn('w14:paraId') in n.attrib:n.set(qn('w14:paraId'),uuid.uuid4().hex[:8].upper())
v._tbl.append(row)
version_note=new(5,'补充对照使用2026年12月3日拉取的 Cerebrum 固定快照，检查其 Agent 程序包管理实现；该快照不作为上表 AIOS 版本的依赖锁定证明。SK001–SK004 为本轮 Agno 隔离函数检查，采用原始加载/重载方法与合成目录，关闭格式校验，仅验证目录发现及列表更新。')
# Append the new scope note to the evidence introduction, before the source list.
old[119].addprevious(version_note)

out=BytesIO()
with ZipFile(BytesIO(raw)) as zin,ZipFile(out,'w') as zout:
 for info in zin.infolist():
  data=E.tostring(doc.element,encoding='UTF-8',xml_declaration=True,standalone=True) if info.filename=='word/document.xml' else zin.read(info.filename)
  zout.writestr(copy(info),data)
final=out.getvalue();create(WORK/'drafts/research-candidate.docx',final)
saved=Document(BytesIO(final));assert len(saved.tables)==8
with ZipFile(BytesIO(raw)) as a,ZipFile(BytesIO(final)) as b:
 assert b.testzip() is None
 for name in a.namelist():
  if name!='word/document.xml':assert a.read(name)==b.read(name),name
original=Document(BytesIO(raw))
for tag,attr in [('bookmarkStart','name'),('bookmarkEnd','id')]:
 before=Counter(n.get(qn('w:'+attr)) for n in original.element.iter(qn('w:'+tag)))
 after=Counter(n.get(qn('w:'+attr)) for n in saved.element.iter(qn('w:'+tag)))
 assert not(before-after)
bookmarks={n.get(qn('w:name')) for n in saved.element.iter(qn('w:bookmarkStart'))}
for n in saved.element.iter(qn('w:instrText')):
 m=re.search(r'HYPERLINK\s+\\l\s+"([^"]+)"',n.text or '')
 if m:assert m.group(1) in bookmarks,m.group(1)
begins=sum(n.get(qn('w:fldCharType'))=='begin' for n in saved.element.iter(qn('w:fldChar')))
ends=sum(n.get(qn('w:fldCharType'))=='end' for n in saved.element.iter(qn('w:fldChar')));assert begins==ends
assert E.tostring(original.element.body[-1])==E.tostring(saved.element.body[-1])
for name,value in protected.items():assert sha((DEL/name).read_bytes())==value
create(WORK/'analysis/report.md',export(saved).encode('utf-8'))
create(WORK/'analysis/report-edits.json',json.dumps(changes,ensure_ascii=False,indent=2).encode('utf-8'))
create(WORK/'evidence/source-comparison.json',json.dumps(source_map,ensure_ascii=False,indent=2).encode('utf-8'))
record={'baseline_sha256':EXPECTED,'candidate_sha256':sha(final),'paragraphs':len(saved.paragraphs),'tables':len(saved.tables),'package_parts_changed':['word/document.xml'],'protected_files':protected,'readback':'passed','render':'pending'}
create(WORK/'validation/candidate.json',json.dumps(record,ensure_ascii=False,indent=2).encode('utf-8'))
print(json.dumps(record,ensure_ascii=False))
