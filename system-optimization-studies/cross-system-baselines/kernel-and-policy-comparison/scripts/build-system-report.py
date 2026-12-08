from pathlib import Path
from copy import deepcopy
from io import BytesIO
import ast, hashlib, json, re, zipfile, argparse
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT=Path(__file__).resolve().parents[1];WORK=ROOT
parser=argparse.ArgumentParser();parser.add_argument('--version',default='v1');v=parser.parse_args().version
assert re.fullmatch(r'v[1-9][0-9]*',v)
OUT=ROOT/'drafts'/('candidate-'+v)
if OUT.exists():raise FileExistsError(OUT)
OUT.mkdir()
om='https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/'
pk='https://github.com/omacom/omarchy-pkgs/blob/339f9b9c91fe15fe0c257a47834ae6b4134cb564/pkgbuilds/linux-omarchy/'
ai='https://github.com/agiresearch/AIOS/blob/292d98f78c835499df18cdb6de6325bba1895862/'
ag='https://github.com/agno-agi/agno/blob/2a536810bb49ee76ec7484fa8acf28e68c07086a/'
linux='https://github.com/gregkh/linux/blob/1a0388846138eda9f6eb4258ff227a223afc2f52/'
arch='https://gitlab.archlinux.org/archlinux/packaging/packages/linux/-/blob/20c6d386a067862dd293062ac4d7086fe2310969/'
prior=ROOT.parents[1]/'2026-12-03/supporting-materials/two-track-consolidation'
oldrefs=json.loads((prior/'analysis/reference-catalog-resolved-v5.json').read_text(encoding='utf-8-sig'))
catalog={
 'arch':('Arch 同版本内核打包配方与配置',[arch+'PKGBUILD',arch+'config.x86_64']),
 'kernel':('Omarchy 内核打包配方与配置',[pk+'PKGBUILD',pk+'config.x86_64']),
 'bore':('包内 BORE 补丁与对应上游版本',[pk+'0110-bore-7.0.1.patch',*oldrefs['SYS:bore-upstream']['urls']]),
 'adios':('包内 ADIOS 补丁与对应上游版本',[pk+'0150-adios-3.3.0r2.patch',*oldrefs['SYS:adios-upstream']['urls']]),
 'cpu-weight':('公平调度中当前任务的权重更新',[pk+'0152-sched-fair-reweight-current-task-only-for-a-common-cgroup.patch',pk+'0153-sched-fair-reweight-current-task-at-dequeue-and-weight-change.patch']),
 'cpu-protect':('重新赋权时的虚拟保护状态修正',[pk+'0151-sched-eevdf-fix-vprot-across-reweighting.patch']),
 'cpu-wakeup':('延迟唤醒任务的正向 lag 上限',[pk+'0154-sched-fair-limit-positive-lag-of-delayed-wakeup.patch']),
 'xe-hint':('Xe 识别可回退回收提示',[pk+'8209-xe-shrinker-use-opportunistic-hint.patch']),
 'xe-active':('Xe 活跃窗口、大小阈值与回收失败后的退路',[pk+'8211-xe-shrinker-skip-active-vm.patch',pk+'8225-xe-shrinker-active-vm-ram-divisor.patch',pk+'8218-xe-shrinker-protect-active-vms-until-kswapd-fails.patch']),
 'xe-repeat':('Xe 受保护对象的重复遍历处理',[pk+'8226-xe-shrinker-skip-repeat-walks-when-all-kept.patch']),
 'mm-origin':('回收提示基础补丁与原始投稿',[pk+'8204-mm-opportunistic-compaction.patch',*oldrefs['SYS:mm-mail']['urls']]),
 'mm-order':('原始申请阶数、原子传递和大页分类',[pk+'8205-mm-hint-uses-allocation-order.patch',pk+'8206-mm-carry-order-and-hint-in-one-word.patch',pk+'8207-mm-classify-huge-page-allocations-as-failable.patch']),
 'swap':('同步交换写缺页中的 LRU 批处理',[pk+'8230-mm-swap-in-lru-drain-for-synchronous-swap.patch']),
 'zram':('Omarchy 压缩交换设备运行配置',[om+'default/systemd/zram-generator.conf.d/90-omarchy.conf']),
 'vm-policy':('Omarchy 交换、回收水位和脏页参数',[om+'etc/sysctl.d/99-omarchy-sysctl.conf']),
 'cgroup':('Linux cgroup 控制器与 systemd 资源接口',['https://github.com/gregkh/linux/blob/497791a0a96b866d90add64041c47acdff49cae6/Documentation/admin-guide/cgroup-v2.rst','https://github.com/systemd/systemd/blob/2a622db7ddbed091ee73ca9afd3eba598299ccb0/man/systemd.resource-control.xml']),
 'btrfs':('Btrfs 直接解压补丁、同版本基线与外部投稿',[pk+'0302-btrfs-zstd-decompress-direct-to-page.patch',linux+'fs/btrfs/zstd.c',*oldrefs['SYS:btrfs-mail']['urls']]),
 'reflink':('Linux Btrfs 文件克隆实现',['https://github.com/gregkh/linux/blob/497791a0a96b866d90add64041c47acdff49cae6/fs/btrfs/reflink.c']),
 'io-rule':('Omarchy 普通磁盘调度器选择规则',[om+'etc/udev/rules.d/60-omarchy-io-scheduler.rules']),
 'recovery':('快照与启动镜像绑定、快照临时写入层',[om+'bin/omarchy-boot-sync#L303-L345',om+'default/initcpio/hooks/omarchy-snapshot-overlay']),
 'restore-scope':('Omarchy 官方快照与恢复范围说明',[om+'manual/47-system-snapshots.md']),
 'session':('Omarchy 桌面会话资源保护',[om+'etc/systemd/user/session.slice.d/10-omarchy.conf']),
 'model-policy':('Omarchy 模型资源组与进程优先级',[om+'etc/systemd/user/app-models.slice',om+'etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf']),
 'high-memory':('高内存机器的图形应用硬上限',[om+'bin/omarchy-apply-high-memory#L1-L52']),
 'oomd':('Omarchy 应用组的 OOM 候选范围',[om+'default/systemd/user/app.slice.d/10-oomd.conf']),
 'local-model':('Omarchy 模型容量、配置选择与停止计划',[*oldrefs['SYS:fits']['urls'],*oldrefs['SYS:model-stop-plan']['urls']]),
 'aios-rr':('AIOS 请求时间片、调用链与合作式中断',[ai+'aios/scheduler/rr_scheduler.py#L116-L163',ai+'aios/llm_core/adapter.py#L835-L855',ai+'aios/context/simple_context.py#L116-L148']),
 'aios-thread':('AIOS 请求线程与处理线程',[ai+'aios/syscall/__init__.py#L1-L40',ai+'aios/scheduler/base.py#L109-L145']),
 'aios-memory':('AIOS 内容记忆的字段与请求处理',[ai+'aios/memory/manager.py#L168-L223']),
 'aios-storage':('AIOS LSFS 文件版本与索引',[ai+'aios/storage/filesystem/lsfs.py#L34-L138']),
 'aios-gpu':('AIOS 本地模型参数及服务端点分支',[ai+'aios/llm_core/adapter.py#L220-L253']),
 'agno':('Agno 后台并发限制与事件循环作用域',[ag+'libs/agno/agno/run/concurrency.py#L1-L141']),
}
refs={k:{'description':desc,'urls':urls} for k,(desc,urls) in catalog.items()}
with (OUT/'reference-catalog.json').open('x',encoding='utf-8') as f:json.dump(refs,f,ensure_ascii=False,indent=2)

# Reuse the previously accepted report's native document conventions, without executing its generation pipeline.
tree=ast.parse((prior/'scripts/build_reports.py').read_text(encoding='utf-8-sig'))
names={'font_config','set_fonts','style_font','shade','hyperlink','splitrow','Builder'}
nodes=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'accepted-report-format','exec'),globals())
text=(ROOT/'drafts/system-report.md').read_text(encoding='utf-8')
builder=Builder('system');doc=builder.build(text)
doc.core_properties.title='Omarchy 系统层优化与对比调研报告'
doc.sections[0].header.paragraphs[0].text='Omarchy 调研　系统层优化与对比'
mem=BytesIO();doc.save(mem);raw=mem.getvalue()
path=OUT/'02-omarchy-system-comparison-report.docx'
with path.open('xb') as f:f.write(raw)
assert path.read_bytes()==raw
check=Document(path);visible='\n'.join(check.element.body.xpath('.//w:t/text()'))
patterns=[r'[A-Za-z]:[\\/]',r'(?i)host-user',r'(?i)codex-clipboard',r'(?i)/home/\w+',r'(?i)/var/tmp',r'\[\[',r'\{\{',r'(?i)\b[^\s/]+\.(?:docx|ps1|json|md)\b',r'�']
issues=[p for p in patterns if re.search(p,visible)]
assert not issues,issues
urls=[str(x.target_ref) for x in check.part.rels.values() if x.is_external]
assert urls and all(x.startswith('https://') for x in urls)
assert not check.core_properties.author and not check.core_properties.last_modified_by
with zipfile.ZipFile(path) as z:assert z.testzip() is None
out={'candidate':v,'document':path.name,'sha256':hashlib.sha256(raw).hexdigest(),'characters':len(visible),'tables':len(check.tables),'ascii_diagrams':8,'references':len(builder.used),'external_links':len(urls),'privacy_issues':issues,'zip_valid':True}
with (ROOT/'validation'/('candidate-'+v+'.json')).open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
print(json.dumps(out,ensure_ascii=False))
