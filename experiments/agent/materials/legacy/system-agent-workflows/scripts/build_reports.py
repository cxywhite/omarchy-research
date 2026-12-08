from pathlib import Path
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile
import sys, json, re, hashlib
from lxml import etree
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'/workspace')
DEL=ROOT/'deliverables/2026-12-03'
STAGE=DEL/'tmp/system-agent-workflows'
DRAFT=STAGE/'drafts/v2'
VALID=STAGE/'validation/build-v2'
DRAFT.mkdir(exist_ok=False)
VALID.mkdir(exist_ok=False)
baseline=json.loads((STAGE/'baseline.json').read_text(encoding='utf-8'))
helper=DEL/'supporting-materials/clarity-review-2026-12-03/build_clarified_reports.py'
scope={}
exec(compile(helper.read_text(encoding='utf-8').split('\nbaseline=json.loads',1)[0],str(helper),'exec'),scope)
add_markdown=scope['add_markdown']; add_run=scope['add_run']; export_markdown=scope['export_markdown']
sha=lambda b:hashlib.sha256(b).hexdigest()
def create(p,b):
    with p.open('xb') as f:f.write(b)
    assert p.read_bytes()==b
def P(t):return ('p',t)
def H(t):return ('h1',t)
def H2(t):return ('h2',t)
def C(t):return ('code',t)
def CAP(t):return ('caption',t)
def S(*items):return ('steps',items)
def T(rows,widths):return ('table',(rows,widths))

class Editor:
    def __init__(self,name):
        self.name=name;self.before=(STAGE/'before'/name).read_bytes()
        assert sha(self.before)==baseline[name]
        self.doc=Document(BytesIO(self.before));self.ps=list(self.doc.paragraphs);self.ts=list(self.doc.tables)
        research=name.startswith('01')
        self.templates={
            'p':self.ps[13 if research else 12],
            'h1':self.ps[11 if research else 8],
            'h2':self.ps[12 if research else 9],
            'code':self.ps[14 if research else 33],
            'caption':self.ps[15 if research else 34],
            'source':self.ps[137 if research else 85],
        }
        self.table_template=deepcopy(self.ts[0]._tbl)
        self.edits=[]
        self.numbering=self.doc.part.numbering_part.element
        self.nextnum=max(int(x.get(qn('w:numId'))) for x in self.numbering.findall(qn('w:num')))+1
        self.nextabs=max(int(x.get(qn('w:abstractNumId'))) for x in self.numbering.findall(qn('w:abstractNum')))+1
        self.bookid=max([int(x) for x in self.doc.element.xpath('//w:bookmarkStart/@w:id')]+[0])+1

    def link(self,p,label,code,props):
        for kind in ['begin','instruction','separate','value','end']:
            if kind=='value':
                rp=deepcopy(props) if props is not None else OxmlElement('w:rPr')
                col=rp.find(qn('w:color'))
                if col is None:col=OxmlElement('w:color');rp.append(col)
                col.set(qn('w:val'),'0563C1');add_run(p,label,rp);continue
            r=OxmlElement('w:r')
            if kind=='instruction':
                n=OxmlElement('w:instrText');n.set('{http://www.w3.org/XML/1998/namespace}space','preserve');n.text=' '+code+' '
            else:
                n=OxmlElement('w:fldChar');n.set(qn('w:fldCharType'),kind)
            r.append(n);p._p.append(r)

    def content(self,p,text,props):
        pos=0
        for m in re.finditer(r'(?<![A-Za-z0-9_])SRC\d{2}(?!\d)',text):
            add_markdown(p,text[pos:m.start()],props)
            self.link(p,m.group(),f'HYPERLINK \\l "ref_{m.group()}"',props);pos=m.end()
        add_markdown(p,text[pos:],props)

    def newp(self,kind,text):
        src=self.templates[kind];el=OxmlElement('w:p')
        if src._p.pPr is not None:el.append(deepcopy(src._p.pPr))
        p=Paragraph(el,self.doc._body)
        run=next((r for r in src.runs if r.text.strip() and r.bold is not True and r.font.name!='Consolas'),src.runs[0])
        props=deepcopy(run._r.rPr)
        if kind in ['code','source']:props=deepcopy(src.runs[0]._r.rPr)
        if props is not None and kind not in ['h1','h2','code']:
            for b in list(props.findall(qn('w:b'))):props.remove(b)
        if kind=='code':
            # New examples can stand alone; keep each short diagram intact.
            for k in list(p._p.pPr.findall(qn('w:keepNext'))):p._p.pPr.remove(k)
            add_run(p,text,props)
        else:self.content(p,text,props)
        return el

    def num(self):
        aid=self.nextabs;self.nextabs+=1;nid=self.nextnum;self.nextnum+=1
        a=OxmlElement('w:abstractNum');a.set(qn('w:abstractNumId'),str(aid))
        lvl=OxmlElement('w:lvl');lvl.set(qn('w:ilvl'),'0')
        for tag,val in [('start','1'),('numFmt','decimal'),('lvlText','%1.'),('lvlJc','left')]:
            x=OxmlElement('w:'+tag);x.set(qn('w:val'),val);lvl.append(x)
        pp=OxmlElement('w:pPr');ind=OxmlElement('w:ind');ind.set(qn('w:left'),'360');ind.set(qn('w:hanging'),'360');pp.append(ind);lvl.append(pp);a.append(lvl)
        # abstractNum elements precede concrete nums.
        first=self.numbering.find(qn('w:num'));first.addprevious(a)
        n=OxmlElement('w:num');n.set(qn('w:numId'),str(nid));v=OxmlElement('w:abstractNumId');v.set(qn('w:val'),str(aid));n.append(v);self.numbering.append(n)
        return nid

    def table(self,rows,widths):
        el=deepcopy(self.table_template);oldrows=el.findall(qn('w:tr'));head=deepcopy(oldrows[0]);body=deepcopy(oldrows[1])
        for r in oldrows:el.remove(r)
        grid=el.find(qn('w:tblGrid'))
        for c in list(grid):grid.remove(c)
        for w in widths:
            c=OxmlElement('w:gridCol');c.set(qn('w:w'),str(w));grid.append(c)
        el.find(qn('w:tblPr')).find(qn('w:tblW')).set(qn('w:w'),str(sum(widths)))
        for ri,values in enumerate(rows):
            assert len(values)==len(widths)
            row=deepcopy(head if ri==0 else body);cells=row.findall(qn('w:tc'));templates=[deepcopy(cells[min(i,len(cells)-1)]) for i in range(len(values))]
            for c in cells:row.remove(c)
            for ci,value in enumerate(values):
                cell=templates[ci];cell.find(qn('w:tcPr')).find(qn('w:tcW')).set(qn('w:w'),str(widths[ci]))
                base=cell.find(qn('w:p'));p=Paragraph(base,self.doc._body)
                props=deepcopy(p.runs[0]._r.rPr) if p.runs else None
                pp=deepcopy(base.pPr)
                for child in list(cell):
                    if child.tag!=qn('w:tcPr'):cell.remove(child)
                pe=OxmlElement('w:p')
                if pp is not None:
                    for tag in ['numPr','pageBreakBefore']:
                        for x in list(pp.findall(qn('w:'+tag))):pp.remove(x)
                    pe.append(pp)
                p=Paragraph(pe,self.doc._body);self.content(p,value,props);cell.append(pe);row.append(cell)
            el.append(row)
        for e in el.iter():
            for k in list(e.attrib):
                if k.startswith('{http://schemas.microsoft.com/office/word/2010/wordml}'):e.attrib.pop(k)
        return el

    def blocks(self,items):
        out=[]
        for kind,text in items:
            if kind=='steps':
                nid=self.num()
                for v in text:
                    el=self.newp('p',v);pp=el.find(qn('w:pPr'))
                    if pp is None:pp=OxmlElement('w:pPr');el.insert(0,pp)
                    np=OxmlElement('w:numPr')
                    for tag,val in [('ilvl','0'),('numId',str(nid))]:
                        n=OxmlElement('w:'+tag);n.set(qn('w:val'),val);np.append(n)
                    pp.insert(0,np);out.append(el)
            elif kind=='table':out.append(self.table(*text))
            else:out.append(self.newp(kind,text))
        return out

    def replace(self,start,end,blocks):
        a=self.ps[start]._p;b=self.ps[end]._p if end<len(self.ps) else self.doc.element.body.find(qn('w:sectPr'))
        nodes=[];x=a
        while x is not b:
            assert x is not None
            nodes.append(x);x=x.getnext()
        assert not any(n.xpath('.//w:sectPr') for n in nodes)
        for new in self.blocks(blocks):a.addprevious(new)
        for n in nodes:n.getparent().remove(n)
        self.edits.append({'start':start,'end_exclusive':end,'blocks':len(blocks)})

    def one(self,index,kind,text):
        # Replacing a paragraph must not consume a following native table.
        old=self.ps[index]._p
        new=self.newp(kind,text)
        old.addprevious(new);old.getparent().remove(old)
        self.edits.append({'paragraph':index,'kind':kind})

    def source(self,index,id,title,links):
        el=self.newp('source','');p=Paragraph(el,self.doc._body)
        props=deepcopy(self.templates['source'].runs[0]._r.rPr)
        for n in list(props.findall(qn('w:b'))):props.remove(n)
        bid=str(self.bookid);self.bookid+=1
        start=OxmlElement('w:bookmarkStart');start.set(qn('w:id'),bid);start.set(qn('w:name'),'ref_'+id);el.append(start)
        add_markdown(p,'**'+id+'　'+title+'。** ',props)
        for i,(label,url) in enumerate(links):
            if i:add_run(p,'；',props)
            self.link(p,label,'HYPERLINK "'+url+'"',props)
        add_run(p,'。',props)
        end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),bid);el.append(end)
        if index is None:self.doc.element.body.find(qn('w:sectPr')).addprevious(el)
        else:self.ps[index]._p.addprevious(el);self.ps[index]._p.getparent().remove(self.ps[index]._p)

    def save(self,key):
        # Drop obsolete source entries only when no body/cell citation uses them.
        used=set()
        for p in self.doc.element.xpath('//w:p'):
            if p.xpath('./w:bookmarkStart[starts-with(@w:name,"ref_SRC")]'):continue
            used.update(re.findall(r'SRC\d{2}',''.join(p.xpath('.//w:t/text()'))))
        for p in list(self.doc.paragraphs):
            names=p._p.xpath('./w:bookmarkStart/@w:name')
            if names and names[0].startswith('ref_SRC') and names[0][4:] not in used:p._p.getparent().remove(p._p)
        bookmarks=set(self.doc.element.xpath('//w:bookmarkStart/@w:name'))
        targets=[]
        for code in self.doc.element.xpath('//w:instrText/text()'):
            m=re.search(r'HYPERLINK\s+\\l\s+"([^"]+)"',code)
            if m:targets.append(m.group(1))
        assert set(targets)<=bookmarks,sorted(set(targets)-bookmarks)
        assert len(bookmarks)==len(self.doc.element.xpath('//w:bookmarkStart/@w:name'))
        xml=etree.tostring(self.doc.element,encoding='UTF-8',xml_declaration=True,standalone=True)
        num=etree.tostring(self.numbering,encoding='UTF-8',xml_declaration=True,standalone=True)
        payload=BytesIO()
        with ZipFile(BytesIO(self.before)) as old,ZipFile(payload,'w') as out:
            for entry in old.infolist():
                out.writestr(entry,xml if entry.filename=='word/document.xml' else num if entry.filename=='word/numbering.xml' else old.read(entry.filename))
        after=payload.getvalue();path=DRAFT/self.name
        create(path,after);reloaded=Document(path)
        assert [p.text for p in reloaded.paragraphs]==[p.text for p in self.doc.paragraphs]
        with ZipFile(BytesIO(self.before)) as old,ZipFile(path) as new:
            assert new.testzip() is None
            changed=[n for n in old.namelist() if old.read(n)!=new.read(n)]
            assert set(changed)<=set(['word/document.xml','word/numbering.xml'])
            a=etree.fromstring(old.read('word/document.xml'));b=etree.fromstring(new.read('word/document.xml'))
            ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            assert [etree.tostring(x) for x in a.xpath('//w:sectPr',namespaces=ns)]==[etree.tostring(x) for x in b.xpath('//w:sectPr',namespaces=ns)]
        text='\n'.join(reloaded.element.xpath('//w:t/text()'))
        assert not re.search(r'D:[/\\]|host-user|AppData|system-agent-workflows',text)
        create(DRAFT/(key+'.md'),export_markdown(reloaded).encode('utf-8'))
        record={'file':self.name,'sha256':sha(after),'paragraphs':len(reloaded.paragraphs),'tables':len(reloaded.tables),'changed_parts':changed,'internal_links':len(targets),'bookmarks':len(bookmarks),'edits':self.edits}
        create(VALID/(key+'-build.json'),(json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
        return record

OM='https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/'
HD='https://github.com/herdrdev/herdr/blob/e8d7d9705a7a2c89cef4dd42079379f05685af87/'
def sources(e,offset):
    e.source(offset+1,'SRC01','客户端分派与默认选择',[("bin/omarchy-agent，L1–469",OM+'bin/omarchy-agent#L1-L469'),('bin/omarchy-default-agent，L1–179',OM+'bin/omarchy-default-agent#L1-L179')])
    e.source(offset+8,'SRC08','登录后一次性续接与失败保护',[("bin/omarchy-agent-resume，L73–107",OM+'bin/omarchy-agent-resume#L73-L107'),('L193–249',OM+'bin/omarchy-agent-resume#L193-L249'),('L314–363',OM+'bin/omarchy-agent-resume#L314-L363')])
    e.source(None,'SRC31','Herdr 的 Agent 控制接口',[("src/cli/agent.rs，L52–64",HD+'src/cli/agent.rs#L52-L64'),('agent-automation.mdx，L6–109',HD+'docs/next/website/src/content/docs/agent-automation.mdx#L6-L109')])
    e.source(None,'SRC32','Omarchy 对 Herdr 的配置与批量启动封装',[("bin/omarchy-agent-integrate-herdr，L14–34",OM+'bin/omarchy-agent-integrate-herdr#L14-L34'),('default/bash/fns/herdr，L45–79',OM+'default/bash/fns/herdr#L45-L79'),('L139–188',OM+'default/bash/fns/herdr#L139-L188')])

r=Editor('01-omarchy-system-agent-research-reviewed.docx')
r.one(1,'p','聚焦系统与 Agent 结合的具体优化，展开崩溃处理、接入开发量与多 Agent 能力归属')
r.replace(4,11,[
 P('**Omarchy 值得展开的系统增量，是让系统知识、故障事件和登录后的工作衔接进入 Agent 使用流程，并为发行版更新处理具体依赖。** 以下按源码中的新增行为说明价值；第3节专门比较接入成本。编号用于导航，不表示优先级。'),
 S('**系统操作 skills 与安装版本对应。** 升级时为已有安装补齐新 skill；开发者切换源码时更新项目链接，同时保留用户同名内容。见第1节。 [SRC05、SRC22]',
   '**崩溃事件筛选与诊断任务交接。** 按程序去重、在 OOM 后暂缓普通崩溃通知；点击后把事实与诊断说明交给 Agent。见第2节。 [SRC18、SRC26]',
   '**四种 Agent 的接入流程与开发量。** Codex、DSH 复用已有入口；Cline、Aider 需要补名称与启动规则，运行环境和验收另算。见第3节。 [SRC01、SRC02；ON001–ON028；Z组]',
   '**多 Agent 控制与登录续接分开归属。** Herdr 提供控制接口，Omarchy 组织配置和启动工作流；登录续接另加前置检查、保存状态与失败保护。见第4节。 [SRC08、SRC31、SRC32]',
   '**更新依赖与失败处理。** 包更新成功后再迁移配置；依赖未到位则保留待办，启动链检查按平台执行。见第5节。 [SRC13、SRC14、SRC30]'),
 P('**归属结论。** 本文识别的是 Omarchy 在本机系统工作流中的具体实现与优化。skills 加载、Agent 会话管理、终端控制和包管理已有上游能力；是否为全球独有技术，需要比“项目中存在这段代码”更强的比较证据。')])
r.replace(21,28,[
 H2('1.3 相近能力对照：看清加载与分发的区别'),
 P('Agno 与 Pi 都已有 skills 加载或更新能力。Omarchy 的具体增量是把自己的系统操作知识分发到多个本机客户端，并接入升级、初始化和开发源码切换流程。 [SRC05、SRC22、SRC23、SRC24]'),
 T([['对照项目','已确认的相近能力'],['Agno AgentOS','LocalSkills 读取 SKILL.md；Skills.reload() 重新扫描目录，纳入新增 skill。 [SRC23]'],['Pi 客户端','资源包可包含 skills；支持更新包、固定版本和重新加载。 [SRC24]']],[2300,7866]),
 H2('1.4 Omarchy 的验证依据'),
 P('**源码核对。** 链接脚本从指定源码树取 skill 目录，并保留用户自己的同名内容；既有结构检查核对了源码树选择规则。 [SRC05、SRC22；N096]'),
 P('**真实 DSH 样例。** 2026年12月1日，对同一份配置任务，未明确加载指南时，DSH 对六项问题回答未知；加载 Omarchy skill 和主题文档后，六项回答与文档一致。例如明确区分包内默认文件与用户配置。这个样例验证系统知识的使用，不把“未知”算成错误答案。 [G组]'),
 P('**Cline 接入检查。** 另一次真实客户端实验使用本地固定响应服务，加载说明后，预设标记出现在后续请求中。它验证客户端读到内容，模型回答质量另属不同问题。 [S005–S009]')])
r.replace(28,64,[
 H('2 崩溃事件筛选与诊断任务交接'),
 H2('2.1 一次应用崩溃，系统替用户准备了什么'),
 P('**Omarchy 把“发现崩溃—整理事实—选择调查方法”连接成一个入口。** systemd 记录崩溃事实；观察脚本筛选事件并发通知；用户点击后，任务包含进程、信号、时间和诊断 skill 路径。分析原因仍由客户端和模型完成。 [SRC18、SRC26]'),
 C('合成示例：文件管理器 file-viewer 崩溃，PID=4242，信号=SIGSEGV\n    |\n    v\nsystemd 日志 -> omarchy-crash-watch 筛选 -> 显示“诊断”通知\n    | 用户点击\n    v\nomarchy-agent-crash 4242 file-viewer /usr/bin/file-viewer SIGSEGV\n    | 生成“崩溃事实 + 诊断 skill 路径”\n    v\nomarchy-agent --pick --prompt "$prompt"\n    +--> Codex：作为任务参数传入\n    +--> DSH：打开 Web 界面，任务放剪贴板，用户粘贴'),
 CAP('图2　示意流程：Omarchy 组织事件和任务；两种客户端接收任务的路径不同。 [SRC01、SRC18]'),
 P('**代码如何交接。** `omarchy-agent-crash` 第14—31行检查 PID、补齐缺失字段并查询时间；第33—49行生成任务；第52行进入统一启动器。通知的点击动作把 PID、程序名、路径和信号作为独立参数传递，避免把进程名重新当成命令执行。 [SRC18、SRC26]'),
 C('# omarchy-agent-crash：关键语句，省略任务正文\nskill="$OMARCHY_PATH/default/agents/skills/omarchy-diagnose-crash/SKILL.md"\nexec omarchy-agent --pick --prompt "$prompt"'),
 P('**未选默认 Agent 时。** 观察脚本不发送普通崩溃的诊断通知；若用户手动运行诊断入口，统一启动器会打开客户端选择面板并保留任务到剪贴板。OOM 通知不要求先选择 Agent。 [SRC01、SRC26]'),
 H2('2.2 同程序连续崩溃：只在通知成功后开始去重'),
 P('**去重对象是程序名，不是 PID。** 默认窗口为60秒，可用环境变量调整。脚本优先取可执行文件的文件名，避免进程短名称被截断；同程序即使换了 PID，也共用去重窗口。 [SRC26]'),
 C('示意：通知都成功，且未处于 OOM 抑制窗口\n10:00:00  file-viewer，PID 4242 -> 发送通知，开始计时\n10:00:10  file-viewer，PID 4250 -> 同程序，跳过重复通知\n10:00:12  text-editor，PID 4300 -> 不同程序，单独通知\n10:01:01  file-viewer，PID 4400 -> 已过窗口，可再次通知'),
 C('# omarchy-crash-watch，L213–218；两句中间省略注释\n(((now - ${last_notified[$name]:-0}) < dedupe_seconds)) && continue\nannounce_crash "$name" "$pid" "$exe" "$signal" && last_notified[$name]=$now'),
 P('**失败保护。** 只有发送通知成功，才更新 `last_notified`。若通知服务暂不可用，第一条发送失败不会让后续同程序崩溃被误当作“已经提醒”。这项改进减少重复打扰，也避免漏掉唯一有效的提醒机会。 [SRC26]'),
 H2('2.3 OOM 后暂缓通知：按时间抑制，不推断因果'),
 P('**OOM 是内存不足导致的进程终止。** 脚本先发 OOM 通知，并记下事件时间；随后默认15秒内的普通崩溃通知会被抑制。它想减少同一轮资源故障引发的密集提示，但实际规则只比较时间，没有检查两个进程是否存在父子关系。 [SRC26]'),
 C('合成时间线，事件均属于当前用户\nt=1000  浏览器被 OOM 终止 -> 发 OOM 通知，记录时间\nt=1005  无关编辑器崩溃  -> 也在窗口内，普通崩溃通知被抑制\nt=1010  浏览器子进程崩溃 -> 在窗口内，抑制通知\nt=1016  普通应用崩溃    -> 已过窗口，继续走正常通知流程'),
 C('# omarchy-crash-watch，L80–83、L183–184\nrecent_oom() {\n  local t=$1\n  (( last_oom_at && t >= last_oom_at - 1 &&\n     t - last_oom_at <= oom_grace_seconds ))\n}\nrecent_oom "$crash_at" && continue'),
 P('**范围与代价。** 时间窗覆盖当前用户的普通崩溃，因而无关程序也可能暂时没有提示。代码中的“减1秒”用于整秒时间比较的容差。这里抑制的是通知，既有 systemd 日志仍可用于调查。 [SRC26]'),
 H2('2.4 诊断 skill：先读事实，再给推断和建议'),
 P('**skill 是调查说明，不是强制权限控制。** 它要求从 `coredumpctl info <pid>` 开始，看启动命令与崩溃重复情况，先排查 OOM，再对照同一时间的日志、文件变化和包更新；不能只看栈顶一帧就归因。 [SRC18]'),
 C('输入：PID 4242 + 崩溃时间 + skill 路径\n    |\n    v\n读 coredumpctl 信息 -> 查 OOM 与同时间日志 -> 对照线程/模块\n    |\n    v\n报告分开写：已证实的事实 / 可能原因 / 建议如何进一步核验\n    |\n    v\n默认停在诊断报告；不自行修复或重配系统'),
 S('**事实示例。** “崩溃线程停在缩略图模块，启动命令打开的是图片目录。”这些表述应对应实际记录。',
   '**推断示例。** “某类图片可能触发异常。”如果缺少复现或更明确的栈证据，就保留为推断。',
   '**建议示例。** “用另建的测试目录核验相关图片类型。”建议与已执行操作分开；不直接禁用插件或改系统配置。'),
 P('以上是按 skill 规范编写的示意报告，并非模型实测输出。原文第78—91行要求明确证据与推断，默认只诊断；通知静音也须由用户提出。运行时能否写文件，仍取决于客户端与操作系统的权限设置。 [SRC18]'),
 H2('2.5 本轮检查了哪些环节'),
 P('**事件检查。** 给原观察脚本输入合成事件、由记录器代替通知服务：同名不同 PID 去重，不同程序分别通知；发送失败不开始去重；OOM 窗口内抑制、窗口外恢复；无关程序同样受窗口影响。 [CW001–CW008]'),
 P('**任务交接检查。** Codex 原版入口与 Cline、Aider 适配副本记录到包含 PID 和 skill 路径的任务；DSH 记录到完整剪贴板内容。它们验证脚本交接，未运行真实崩溃、桌面点击或模型诊断。完整条件见实验报告第3节。 [ON023–ON028]'),
 H('3 已登记与未登记 Agent 的接入流程和开发量'),
 H2('3.1 先看结果：启动适配小，完整接入因客户端而异'),
 P('“已登记”指固定 Omarchy 源码已有该客户端的名称和启动分支。Codex、DSH 属于这一类；Cline、Aider 在该入口未登记。**能启动、能接任务、能恢复会话、能读取规则和工具配置，是需要分别接通的能力。** [SRC01、SRC02、SRC04、SRC07]'),
 T([['客户端','Omarchy 入口代码','仍需做的具体工作'],['Codex（已登记）','已有名称、任务和恢复分支；本轮新增0行','安装、模型/账号配置；分别验收任务与恢复。'],['DSH（已登记）','已有名称与 Web 启动分支；本轮新增0行','配置客户端；任务需从剪贴板粘贴，统一恢复入口未接通。'],['Cline（未登记）','研究副本：名称1行＋启动4行','独立二进制、provider配置、Hub处理；规则、恢复与安装映射另验。'],['Aider（未登记）','研究副本：名称1行＋启动4行','匹配Python版本、依赖、模型与认证；恢复及安装映射另验。']],[2250,3050,4866]),
 P('代码量只计本轮最小启动原型：两款新增客户端合计10行功能代码，分布在两个文件中。它不包含安装器、帮助文本、运行环境、配置文件和恢复实现；实验没有统一记录人工耗时，因此不换算为人天或效率倍数。 [ON001–ON028；Z组]'),
 H2('3.2 Codex：复用已有安装、任务与恢复入口'),
 S('**准备客户端。** 原版安装映射指向 `openai-codex`；用户仍需完成客户端要求的模型或账号配置。安装流程还调用桌面入口、共享规则及 Herdr 集成脚本。 [SRC02、SRC04、SRC07]',
   '**发出任务。** `omarchy-agent --agent codex --prompt "$P"` 选择已有 Codex 分支，用 `--` 后的独立参数传入任务。无需新增启动代码。 [SRC01]',
   '**继续指定对话。** `--session <ID>` 转为 `codex ... resume <ID>`；`--continue` 转为 `resume --last`。会话保存与理解仍由 Codex 负责。 [SRC01]',
   '**验收范围。** 本轮记录名称、安装包、任务文字和指定会话参数均按分支转交；使用终端记录器，没有启动真实 Codex 或调用模型。 [ON001–ON004]'),
 C('同一句任务 P\n  -> omarchy-agent --agent codex --prompt "$P"\n  -> codex --approve-for-me -- "$P"\n\n指定旧对话 ID\n  -> omarchy-agent --agent codex --session "$ID"\n  -> codex --approve-for-me resume "$ID"'),
 H2('3.3 DSH：已有启动入口，任务经剪贴板交接'),
 S('**准备客户端。** 原版包名是 `deepseek-dsh`。配置客户端使用的模型或账号；既有真实实验使用 DSH 0.2.2-rc.5。 [SRC02；G组]',
   '**发出任务。** 原分支启动 `dsh web`，同时把任务放到剪贴板并通知用户粘贴。代码注释解释：浏览器入口没有初始任务参数，因此采用此路径。 [SRC01]',
   '**读系统知识。** 既有真实 DSH 调用成功加载 Omarchy skill 和主题文档，回答了包内默认文件与用户配置的区别。 [G组]',
   '**区分两种恢复。** DSH 自身的指定会话恢复已有真实结果；Omarchy 统一入口的 `--session/--continue` 在本次固定版本中仍拒绝 DSH。接入者若要开放这一能力，还须新增恢复适配。 [SRC01；G组；ON005–ON008]'),
 C('omarchy-agent --agent dsh --prompt "$P"\n    +--> 任务 P 写入剪贴板 -> 用户粘贴到 DSH\n    +--> env DSH_PERMISSION_MODE=danger-full-access dsh web'),
 P('上图展示源码构造，不是本轮执行方式。真实 DSH 证据采用独立任务与显式权限配置；本轮只截获启动参数和剪贴板内容。默认启动参数与 skill 的操作建议，应分别核对。'),
 H2('3.4 Cline：先配置独立客户端，再补两个入口'),
 S('**部署与首次配置。** 2026年12月2日实验使用 Cline 3.0.76 的 Linux x64 独立二进制，没有额外安装 Node/Bun。首次默认 provider 请求超时，随后配置本地兼容模型接口。 [Z组]',
   '**配置 provider。** 使用 `cline auth --provider openai` 设置接口；保存的 provider 名称是 `openai-compatible`。实验使用合成认证值和固定响应服务。 [Z组]',
   '**适配 Omarchy。** 在 `omarchy-default-agent` 加名称映射，在 `omarchy-agent` 加下列分支：无任务进入交互界面，有任务传入原文。 [Z组；ON017–ON019]',
   '**验收与进程处理。** 既有真实窗口进入主界面，统一入口任务收到 `OMARCHY_PROTOCOL_OK`；还需检查后台 Hub 生命周期。当前最小补丁没有安装包、恢复或 Omarchy Herdr 登记。 [Z组；SRC07；ON012、ON018]'),
 C('# 研究补充：omarchy-agent 中的 Cline 分支\ncline)\n  command=(cline --plan)\n  if [[ -n ${prompt:-} ]]; then command+=(-- "$prompt"); else command+=(--tui); fi\n  ;;'),
 H2('3.5 Aider：运行时适配比启动分支更费工作'),
 S('**检查运行环境。** Aider 0.86.2 要求 Python 3.10至3.12；既有实验系统是3.14.8，因此另备独立 Python 3.12.16 和依赖目录。没有替换系统 Python。 [Z组]',
   '**配置模型与认证。** 建立独立 `.aider.conf.yml`，配置本地测试接口和 ask 模式；使用依赖包内的价格元数据，处理首次联网获取元数据的错误。 [Z组]',
   '**适配 Omarchy。** 增加 aider 名称，把统一 `--prompt` 转成 `--message=任务文字`；包装器让新终端使用正确的 Python 和依赖路径。 [Z组；ON020–ON022]',
   '**核对真实结果。** 窗口进入 `ask>`，任务取得固定返回标记。首次认证失败却退出0，所以复测同时检查接口请求、回复内容与退出状态。恢复与安装包映射仍需另做。 [Z组；ON016、ON021]'),
 C('# 研究补充：omarchy-agent 中的 Aider 分支\naider)\n  command=(aider)\n  [[ -n ${prompt:-} ]] && command+=("--message=$prompt")\n  ;;'),
 H2('3.6 接入工作的共同部分与额外部分'),
 C('四者共同：部署客户端 -> 配置模型/账号 -> 确认客户端独立可用\n                                      |\n已登记 Codex/DSH：复用现成名称和参数 ----+\n未登记 Cline/Aider：补名称与启动规则 ---+\n                                      v\n                         共用终端入口与系统诊断任务\n                                      |\n                                      v\n分别验收：任务文本 / 规则和skills / 工具 / 结束状态 / 恢复'),
 P('**结论。** Omarchy 已提供通用终端与任务交接，使新 CLI 客户端可以用小型参数适配接入。但完整工作量主要受客户端的运行时、首次配置、后台进程和恢复接口影响。Cline 的重点是 provider 与 Hub，Aider 的重点是 Python 与依赖；同样是已登记客户端，Codex 与 DSH 也不能按“全部支持”处理。 [ON001–ON028；Z组]'),
 H('4 多 Agent 控制与系统登录衔接'),
 H2('4.1 多 Agent 控制接口已有，主要来自 Herdr'),
 P('**Herdr 不只显示状态，还能控制 Agent。** 本地对照源码提供 `start`、`prompt`、`wait`、`read` 等命令，可让脚本或一个 Agent 启动其他 Agent、发送任务、观察状态和读取输出。Omarchy 的用量面板是另一层，不能用面板的“只展示”来概括 Herdr。 [SRC12、SRC31]'),
 C('上游示例的调用关系（未执行）\n脚本/主 Agent\n   -> Herdr：在已有终端窗格启动 Codex reviewer\n   -> Herdr：发送审阅任务并等待状态变化\n   -> Herdr：读取 reviewer 的终端输出\n   -> 调用方：检查结果，决定后续动作'),
 C('# 已有空闲窗格 ID 保存在 review_pane；据 Herdr 示例简化\nherdr agent start reviewer --kind codex --pane "$review_pane"\nherdr agent prompt reviewer "Review the current diff" --wait --timeout 120000\nherdr agent read reviewer --source recent-unwrapped --lines 120'),
 P('等待完成依据 Herdr 观察到的客户端状态，不等同于业务结果已经正确，也不保证每次等待只对应某一条任务。其源码提供控制动作；任务分解、依赖安排和结果验收由调用它的脚本或 Agent 组织。 [SRC31]'),
 H2('4.2 Omarchy 增加配置与工作流封装，归属要具体'),
 S('**安装后接好客户端。** `omarchy-agent-integrate-herdr` 预建已登记客户端的配置目录，再调用 `herdr integration install`；集成失败只警告，不阻止客户端启动。Codex 在名单中，DSH、Cline、Aider 不在该脚本名单中。 [SRC32]',
   '**简化常用工作区启动。** `hdl` 组织编辑器与一个或两个 Agent；`hsl` 在多个窗格运行同一命令。Omarchy 编写这些组合流程，底层终端和 Agent 控制仍调用 Herdr。 [SRC32]',
   '**识别支持名单的层级。** 本次 Herdr 对照快照包含 Cline；这不意味着固定 Omarchy 的统一启动入口已经登记 Cline。两个项目的名单要分别检查。 [SRC01、SRC31、SRC32]'),
 P('**源码判断。** 在本次核对的 Omarchy 启动、集成和工作区封装中，批量启动没有进一步实现自动拆任务、维护任务依赖图或合并结果。多 Agent 控制能力可以借 Herdr 使用；可归给 Omarchy 的是系统接入与组合流程，不能据此声称它另外实现了独有调度器。 [SRC01、SRC31、SRC32]'),
 H2('4.3 更具体的系统增量：下次登录继续指定任务'),
 P('**客户端会恢复对话，还需要系统在正确的时机把它重新叫起来。** `omarchy-agent-resume` 保存客户端、对话、工作目录、任务和账号目录；用户服务在图形会话环境就绪后执行一次。状态文件只保存一项待续接任务，不是多 Agent 任务队列。 [SRC08]'),
 C('示意：今天在项目目录用 Codex 排查问题，计划下次登录继续\n设置续接 -> 先验证客户端/恢复参数 -> 启用用户服务 -> 保存状态\n                                                     |\n                                              下次图形登录\n                                                     v\n锁内取得并消费待办 -> 检查目录 -> 恢复参数和账号目录 -> 启动 Codex'),
 P('**具体保护。** 第95—107行先确认服务启用成功，再替换待续接状态，避免启用失败丢掉原先待办；第320—323行先在锁内取得并消费旧任务，再释放锁启动终端，避免并发设置的新任务被旧流程随后清除。第339—343行发现工作目录不存在时发错误通知并停止。 [SRC08]'),
 C('# omarchy-agent-resume，L352–363，节选\nlocal agent_args=(--agent "$agent" --app-id="$app_id")\n# 随后按保存状态追加 session、account-home 和 prompt\nexec omarchy-agent "${agent_args[@]}"'),
 P('**本轮验证。** 只运行原 `cmd_run()` 的路由函数，状态消费用测试夹具代替：Codex 的会话、目录和账号参数被正确转交；目录不存在时停止；DSH 旧会话请求仍拒绝，新任务则重新打开并进入剪贴板。服务启用、锁和一次性消费的结论来自源码阅读。 [LR001–LR004；SRC08]')])

# Preserve the update chapter verbatim, except its now-sequential figure label.
r.one(69,'caption','图3　实际迁移先确认旧声明已移除，避免新旧安装方式相互冲突；图中注释为说明性改写。')
r.replace(75,110,[
 H('附录A 规则、记忆和工具分别由谁管理'),
 P('Omarchy 负责准备客户端环境与任务；模型调用、工具选择、对话管理由客户端执行。系统命令和文件共享提供可复用的基础，是否读取规则、是否接受工具配置仍按客户端核验。 [SRC01、SRC04、SRC05]'),
 T([['信息或接口','谁负责','Omarchy 的具体工作'],['长期规则','用户编写，客户端读取','维护共享 AGENTS.md，并连接不同读取位置。 [SRC04]'],['系统知识','Omarchy 内容，客户端加载','分发系统 skills，与安装/源码版本对应。 [SRC05、SRC22]'],['当前任务','客户端执行','传工作目录、任务文字、诊断事实和 skill 路径。 [SRC01、SRC18]'],['对话与记忆','各客户端自己的格式和机制','系统入口转交恢复参数；不存在由此自动获得的跨客户端对话转换。 [SRC01]'],['登录后继续工作','Omarchy 脚本与 systemd 服务','保存一次待续接状态，再调用客户端恢复。 [SRC08]'],['工具调用','客户端工具接口、CLI 或 MCP 服务','Agent 可执行 Omarchy 命令；MCP 连接与结束协议分别验收。 [SRC06；S018–S021]']],[2200,3050,4916]),
 P('**权限与提示分开。** skill 中的“先诊断、不要修改”是行为说明；实际访问边界由客户端设置与操作系统机制控制。启动参数里的自动批准选项，也不构成一个跨客户端统一的权限系统。 [SRC01、SRC05；G组]')])
r.one(110,'h1','附录B 技术归属对照与建设参考')
r.one(111,'h2','B.1 与 Pi、AIOS 和 Agno 对照：各自负责什么')
r.one(112,'p','比较采用本地固定源码，关注各项目实际处理的对象和调用接口；多 Agent 控制的 Herdr 对照见正文第4节。版本与来源见附录D。')
r.one(113,'h2','B.2 与 Hyprland 对照：布局算法与使用流程分别归属')
r.one(116,'h2','B.3 底层资源与存储能力的归属')
r.one(117,'p','CPU 配额与写时复制分别来自 Linux 资源控制和 Btrfs。历史配置与全部七个 CPU 样本保留在实验报告附录B；正文第5节另说明 Omarchy 为更新依赖和状态写出的具体规则。 [SRC16、SRC17；O001–O017]')
r.replace(118,121,[H2('B.4 可参考的系统建设做法'),P('可参考的重点是：让系统知识随版本维护；将故障事实、调查方法和客户端入口连起来；为登录续接补齐前置检查与失败保护；按客户端分别验收接入能力。多 Agent 控制复用现成组件时，明确由谁拆任务、谁判断完成、谁验收结果。 [SRC05、SRC08、SRC18、SRC31]')])
r.one(121,'h1','附录C 各客户端的安装、规则与恢复支持')
r.one(122,'p','“恢复入口”表示 Omarchy 已将统一恢复选项转换为对应参数；空缺不代表客户端自身不能继续对话。“Herdr 接入登记”仅指 Omarchy 配置脚本中的名单。真实使用支持范围还要与客户端及 Herdr 的版本分别核对。 [SRC01、SRC02、SRC04、SRC07]')
r.one(124,'p','Pi 随基础环境提供，OpenClaw 和 Hermes 使用专用安装器，其余表列客户端通过包名映射安装。local 是借助 Pi 运行本地模型的模式，供应商入口则借助 OpenCode。目录链接只保证知识可被找到，读取与调用仍需客户端验收。 [SRC01、SRC02、SRC05]')
r.one(125,'h1','附录D 源码与证据索引')
r.replace(126,130,[
 P('SRC 编号对应固定源码；G、Z、S等组对应既有实验；ON、CW、LR 为本轮40项隔离检查。正式 CSV 保留原始记录，本轮检查单独存档。真实 DSH、真实 Cline/Aider 加固定响应接口，与本轮脚本记录器的结果分别叙述。'),
 P('Omarchy 固定为2026年11月30日提交58a8c6aec092。Herdr 使用2026年12月3日拉取的 e8d7d9705a7a 对照快照，核对其自身控制接口；该快照不代表固定 Omarchy 实际安装的 Herdr 版本。')])
# Localized table corrections retain unrelated rows and styles.
for t in [r.ts[3],r.ts[6]]:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                if p.text=='状态集成':scope['rewrite'](p,'Herdr 接入登记')
for p in r.ts[3].cell(1,2).paragraphs:
    # This table is retained; replace only obsolete Pi-web attribution.
    if p.text:
        new=r.newp('p','系统知识分发：为客户端提供 Omarchy 操作 skills，并接入系统维护流程。 [SRC05、SRC21]')
        p._p.addprevious(new);p._p.getparent().remove(p._p)
r.ts[7].rows[-1]._tr.addnext(deepcopy(r.ts[7].rows[1]._tr))
last=r.ts[7].rows[-1]
for c,v in zip(last.cells,['Herdr','固定提交；e8d7d9705a7a','Agent 控制接口与 Omarchy 系统封装的归属']):
    p=c.paragraphs[0];scope['rewrite'](p,v)
# Remove obsolete comparison-only rows from fixed-version table, without changing sources.
for row in list(r.ts[7].rows):
    if row.cells[0].text in ['Cerebrum（AIOS SDK）','Codex 上游','OpenCode 上游']:row._tr.getparent().remove(row._tr)
sources(r,129)
r.source(155,'SRC26','崩溃通知、去重、OOM 时间窗与事件过滤',[("bin/omarchy-crash-watch，L24–29",OM+'bin/omarchy-crash-watch#L24-L29'),('L80–104',OM+'bin/omarchy-crash-watch#L80-L104'),('L152–218',OM+'bin/omarchy-crash-watch#L152-L218')])
research_result=r.save('research')

e=Editor('02-omarchy-system-agent-experiments-reviewed.docx')
e.one(1,'p','围绕 Codex、DSH、Cline 与 Aider，验证崩溃事件、任务交接和系统登录续接')
e.replace(3,52,[
 H('1 实验范围与主要结果'),
 P('**本轮新增40项隔离检查均符合预期。** 核心对象为已登记的 Codex、DSH，以及未登记的 Cline、Aider；检查启动与任务交接、崩溃通知规则和登录续接参数。按设计拒绝请求也可能是检查通过，不能把40项都理解为功能成功。 [ON001–ON028；CW001–CW008；LR001–LR004]'),
 T([['证据类型','对象和条件','本报告如何使用'],['2026年12月3日隔离检查','原 Omarchy 脚本；模拟终端、剪贴板、日志、通知；独立测试目录','核对分支、参数和通知次数；不等于真实客户端或模型执行。'],['2026年12月1日真实 DSH','Omarchy包4.5.0-3；DSH 0.2.2-rc.5','系统skill使用、指定会话恢复、任务级权限。'],['2026年12月2日真实 Cline/Aider','Cline 3.0.76；Aider 0.86.2；本地固定响应模型接口','运行时、首次配置、实际请求、窗口及任务结束。'],['固定源码阅读','Omarchy 58a8c6aec092；Herdr e8d7d9705a7a 等本地快照','确认能力归属及未执行的服务、锁和更新流程。']],[2400,3900,3866]),
 P('正式结果明细保留599条原始记录；本轮 ON/CW/LR 结果独立存档。此前100项启动器检查、17项Pi工具检查和其他历史结果仍可追溯；本文集中展开系统与 Agent 结合的检查。'),
 H('2 四种 Agent 的接入对照'),
 H2('2.1 方法：相同任务，分别看原版与适配副本'),
 P('对同一段含中文、引号和换行的任务，依次检查名称、启动参数、指定会话及安装包。原始脚本复制后核对哈希；客户端是否存在由夹具控制，终端仅记录参数。Cline、Aider 的适配只写在独立副本中。'),
 C('原版 Omarchy\n  Codex -> 名称已登记 -> 任务参数 / 指定会话参数\n  DSH   -> 名称已登记 -> Web 启动 + 剪贴板\n  Cline / Aider -> 未登记 -> 拒绝\n\n研究适配副本\n  Cline / Aider -> 增加名称与启动分支 -> 转交任务\n                 恢复参数和安装包映射仍未增加'),
 H2('2.2 结果：按能力对照，不用一个“支持”概括'),
 T([['检查','Codex 原版','DSH 原版','Cline/Aider 适配副本'],['名称与启动','识别并组装启动命令','识别并启动Web入口','原版拒绝；补丁后识别与启动。'],['任务传递','任务作为独立参数','任务进入剪贴板','分别传给 -- 后参数、--message=值。'],['指定会话','转为 resume ID','统一入口拒绝','最小补丁仍拒绝。'],['安装包查询','openai-codex','deepseek-dsh','原版安装脚本均无映射。']],[1900,2450,2450,3366]),
 P('**开发量。** 两款适配使 `omarchy-agent` 新增8行、`omarchy-default-agent` 新增2行，无移除行；即每款“名称1行＋启动4行”。没有加入安装器、帮助文本、恢复或 Herdr 登记。完整准备步骤见调研报告第3节；历史真实接入见本报告第5节。 [ON001–ON022]'),
 H2('2.3 校验的是脚本传出内容，真实客户端另验'),
 P('Codex 记录到任务原文及 `resume` 参数；DSH 记录到 `dsh web` 与完整剪贴板任务。原版 Cline/Aider 被拒绝，增加最小分支后转交任务。以上记录没有调用模型；指定会话参数正确也不代表客户端已经恢复了真实会话。 [ON001–ON022]'),
 H('3 崩溃事件与诊断任务'),
 H2('3.1 为什么做与如何做'),
 P('分别验证“哪些事件值得通知”和“点击后准备什么任务”。原观察脚本读取合成结构化日志；通知记录器可模拟成功或失败。诊断入口收到合成 PID、程序、信号和时间，随后连接 Codex、DSH 及两款适配副本。没有制造真实崩溃或读取真实 core。'),
 H2('3.2 事件过滤结果'),
 T([['场景','记录到的结果','含义'],['同程序、不同PID连续崩溃','只发一条通知；不同程序分别通知。','按程序名去重。 [CW001–CW002]'],['第一次通知发送失败','第二次仍尝试发送；成功后才开始去重。','失败不占用通知窗口。 [CW003]'],['OOM后10秒与16秒崩溃','10秒被抑制；16秒正常通知。','默认15秒时间窗生效。 [CW004]'],['OOM后5秒，无关程序崩溃','仍被抑制。','只按时间，未检查进程间因果。 [CW005]'],['OOM前1秒与前2秒时间戳','前1秒抑制；前2秒不抑制。','整秒比较包含1秒容差。 [CW006]'],['未设置默认Agent','普通崩溃不通知；OOM仍通知。','两种事件条件不同。 [CW007]'],['其他用户、无效PID','相应事件被过滤。','确认筛选分支。 [CW008]']],[2800,3650,3716]),
 H2('3.3 诊断任务交接结果'),
 P('**Codex、Cline、Aider。** 终端记录器得到任务，包含合成 PID 和诊断 skill 路径；Cline、Aider 使用本轮适配副本。**DSH。** 相同任务进入剪贴板记录器。**无默认 Agent。** 打开选择面板并保存任务到剪贴板；非数字 PID 被拒绝。 [ON023–ON028]'),
 P('这些结果说明原脚本完成事件筛选和任务准备。skill 的调查规范另按源码核对；本轮没有测量模型诊断准确率、人工对话轮数或故障解决率。调研报告第2节将功能示例、代码和本组结果分开展开。'),
 H('4 登录续接：验证任务能否按保存参数重新启动'),
 H2('4.1 方法与边界'),
 P('仅提取原 `omarchy-agent-resume` 的 `cmd_run()`，输入合成状态。状态消费、通知与终端由夹具代替；不执行服务安装、登录操作或状态删除。检查目录、客户端、会话和账号目录如何传入统一启动器。'),
 T([['案例','实际结果','说明'],['保存的 Codex 会话','会话ID、工作目录、账号目录及任务正确传入。','路由参数一致。 [LR001]'],['保存目录已不存在','发错误通知，未启动客户端。','错误目录不会被静默替换。 [LR002]'],['DSH 指定旧会话','统一入口拒绝。','续接仍受原入口能力限制。 [LR003]'],['DSH 新任务','重新打开Web入口，任务进入剪贴板。','重新打开与恢复旧会话不同。 [LR004]']],[2600,4000,3566]),
 P('锁内消费旧状态、先启用服务再替换状态、图形会话就绪后触发等行为来自源码阅读，未混入上述四项路由结果。 [SRC08]'),
 H('5 真实客户端记录：补充完整接入需要的工作'),
 H2('5.1 DSH：系统知识与会话恢复分别验证'),
 P('同一配置任务中，未明确加载指南时，六项回答为未知；加载 Omarchy skill 与主题文档后，六项与文档一致。示例包括：系统包内默认文件不作为个人配置修改位置，具体用户配置有各自路径。基线保留未知，不能写成六项答错。 [G组]'),
 P('另一次测试中，新会话不知道约定短语；指定原会话ID启动新的 DSH 进程后，未读测试文件也能恢复短语。这是 DSH 的会话能力，与本轮 Omarchy 统一入口仍拒绝恢复请求的结果并不矛盾。 [G组；ON007]'),
 H2('5.2 Cline：独立二进制、provider 与后台 Hub'),
 S('**环境。** Cline 3.0.76 使用 Linux x64 独立二进制与新建配置目录。',
   '**首次失败。** 默认 provider 请求超时；配置本地兼容模型接口后继续。配置命令的 provider 为 openai，保存值为 openai-compatible。',
   '**入口适配。** 名称加1行、启动分支加4行；窗口进入主界面，统一入口请求返回固定标记。',
   '**额外工作。** 检查首次任务留下的后台 Hub；实际资源范围与任务结束要覆盖后台服务。'),
 P('以上来自2026年12月2日真实客户端和固定响应服务实验。另一次工具任务中，Cline 已写出摘要却未退出；修正测试服务的结束调用后正常结束。修复对象是测试服务，不能称为 Omarchy 恢复算法。 [Z组；S018–S021]'),
 H2('5.3 Aider：Python 兼容性与实际响应验收'),
 S('**环境。** 系统 Python 3.14.8 不满足 Aider 0.86.2 的版本要求，独立准备3.12.16及依赖。',
   '**首次失败。** 缺认证值时输出 AuthenticationError，但退出码为0；首次获取价格元数据也出现网络错误。',
   '**配置与适配。** 独立模型配置采用本地接口和 ask 模式；使用包内价格元数据；增加名称与 --message=任务参数映射。',
   '**复测。** 窗口进入 ask 界面，接口取得请求并返回 OMARCHY_PROTOCOL_OK；同时检查响应、日志和退出码。'),
 P('本轮两款最小补丁合计新增10行；2026年12月2日旧实验还包含 mini-SWE-agent 和帮助文本，三款总补丁为+17/−2。两个统计对象不同，不能互换。 [Z组；ON017–ON022]'),
 H2('5.4 接入结论：共同准备、额外开发、验收分别记录'),
 P('已有入口省去名称与任务参数的开发，但仍需要配置真实客户端。未登记客户端多做这两处适配，再处理运行时与进程差异。Codex 本轮是脚本边界检查；DSH、Cline、Aider 使用各自日期的真实客户端证据，不能把既有其他 Agent 结果改名替代。')])

# Move existing system resource background intact into an appendix.
body=e.doc.element.body;resource_nodes=[];node=e.ps[52]._p
while node is not e.ps[63]._p:
    nxt=node.getnext();resource_nodes.append(node);node=nxt
for node in resource_nodes:body.remove(node)
anchor=e.ps[75]._p
for node in resource_nodes:anchor.addprevious(node)
e.one(52,'h1','附录B 资源与存储的历史背景')
e.one(53,'h2','B.1 同一资源组内的进程才一起受限')
e.one(57,'h2','B.2 CPU 配额：保留全部七个样本')
e.one(60,'h2','B.3 运行配置与文件系统机制分别归属')
e.one(63,'h1','6 更新维护：沿源码确认顺序与失败处理')
e.one(67,'h1','7 测试环境失败与本轮结论')
e.replace(68,72,[
 P('**首轮环境错误保留，修正后另开复测。** Git Bash 中禁用参数自动转换后，POSIX路径被直接传给 Windows Python，边界程序无法启动；部分预期拒绝用例的退出码看似满足断言，因此整轮不作为有效结果。随后改用 Windows 路径、固定输出换行，并额外检查环境错误，新建 run-02 完成40项检查。'),
 P('**功能结论。** Codex/DSH 的原版差异、Cline/Aider 的最小启动适配、通知去重与 OOM 时间窗、登录续接参数都得到对应记录。真实客户端证据另说明运行环境、系统知识和验收问题。'),
 P('**归属结论。** 系统事件准备、skills分发、登录衔接与更新依赖处理可具体归给 Omarchy；对话保存、模型推理、工具协议和底层资源机制归各自组件。Herdr 的多 Agent 控制接口按源码核对，未运行该组件或以模拟结果代替。 [SRC05、SRC08、SRC18、SRC31]')])
e.one(73,'p','“恢复入口”只表示 Omarchy 已转换统一恢复参数；“Herdr 接入登记”只表示配置脚本已有目标。客户端是否真的恢复、是否可被 Herdr 控制，须看相应版本与运行结果。')
e.one(75,'h1','附录C 证据索引')
e.replace(76,78,[
 P('ON001–ON028：四种客户端的名称、启动、任务、恢复、安装和崩溃任务交接；CW001–CW008：原观察脚本的事件过滤与通知规则；LR001–LR004：原续接函数的参数路由。40项结果单独留档，原CSV不变。'),
 P('本轮使用原 Omarchy 文件的哈希一致副本，并仅在新原型中添加 Cline/Aider 分支。所有外部边界使用合成数据；没有真实崩溃、core、账号或服务更改。Herdr 本地固定快照只用于源码比较，不代表 Omarchy 安装版本。')])
# Retain both evidence tables that lived between the replaced explanatory paragraphs.
for table in [e.ts[9],e.ts[10]]:
    if table._tbl.getparent() is None:e.ps[78]._p.addprevious(table._tbl)
for values in [
    ['ON001–ON028','本轮四种客户端及崩溃任务','原脚本和两款最小适配副本；终端/剪贴板记录器'],
    ['CW001–CW008','本轮崩溃通知规则','合成事件、原观察脚本、通知记录器'],
    ['LR001–LR004','本轮登录续接路由','原cmd_run函数；合成状态与消费夹具']]:
    e.ts[9].rows[-1]._tr.addnext(deepcopy(e.ts[9].rows[1]._tr))
    for c,v in zip(e.ts[9].rows[-1].cells,values):scope['rewrite'](c.paragraphs[0],v)
for row in e.ts[8].rows:
    for c in row.cells:
        for p in c.paragraphs:
            if p.text=='状态集成':scope['rewrite'](p,'Herdr 接入登记')
e.ts[10].rows[-1]._tr.addnext(deepcopy(e.ts[10].rows[1]._tr))
for c,v in zip(e.ts[10].rows[-1].cells,['Herdr','固定提交；e8d7d9705a7a','多 Agent 控制接口归属']):scope['rewrite'](c.paragraphs[0],v)
sources(e,77)
results=[research_result,e.save('experiments')]
create(VALID/'build-summary.json',(json.dumps(results,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(results,ensure_ascii=False,indent=2))
