from pathlib import Path
from io import BytesIO
from copy import copy
from zipfile import ZipFile
import hashlib, json, sys
from lxml import etree as E
from docx import Document

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(r'/workspace')
DEL = ROOT / 'deliverables/2026-12-03'
WORK = DEL / 'analysis/skills-comparison'
def sha(b):
    return hashlib.sha256(b).hexdigest()
def create(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(data)
    assert path.read_bytes() == data

candidate = WORK / 'drafts/research-candidate.docx'
raw = candidate.read_bytes()
assert sha(raw) == 'e3d1b80adfa3550aa41f05020646016aaaffcffa4e5a2d10b5596825532d92e1'
assert sha((DEL / '01-omarchy-system-agent-research-reviewed.docx').read_bytes()) == 'ac33e06ae16a2b28f0e687b3a832c990eac2576232be567f536ceb237947b95c'
doc = Document(BytesIO(raw))
helper = DEL / 'supporting-materials/clarity-review-2026-12-03/build_clarified_reports.py'
scope = {}
exec(compile(helper.read_text(encoding='utf-8').split('\nbaseline=json.loads', 1)[0], str(helper), 'exec'), scope)
edits = []

old = '本轮读取了上述五个本地源码工作树。新增四份对照仓库采用浅克隆，固定提交与读取文件哈希另存内部证据；未构建项目或启动其服务。Pi 对照快照为12月3日提交，用于确认客户端职责，不作为11月30日 Omarchy 包的依赖锁定版本。'
new = '表列项目均依据本地固定源码快照核对，提交与读取文件哈希另存证据。Pi 对照快照为12月3日提交，用于确认客户端职责，不作为11月30日 Omarchy 包的依赖锁定版本。'
matches = [p for p in doc.paragraphs if p.text == old]
assert len(matches) == 1
scope['rewrite'](matches[0], new)
edits.append({'before': old, 'after': new})

old = '系统操作 skills与用量显示'
new = '系统操作 skills 与用量显示'
nodes = [n for n in doc.element.body.xpath('.//w:t') if old in (n.text or '')]
assert len(nodes) == 1
nodes[0].text = nodes[0].text.replace(old, new)
edits.append({'before': old, 'after': new})

old = '普通用户：更新后补齐新增 skills。 迁移脚本记录了旧问题：只在首次登录时建链接，后来新增的 skill 没有进入已有安装。系统更新执行对应迁移时，重新建立目录链接，让这些客户端可以发现新增内容。 [SRC22]'
new = '**普通用户：更新后补齐系统新增的 skills。** 迁移脚本记录了旧问题：只在首次登录时建链接，后来随系统新增的 skill 没有进入已有安装。系统更新执行对应迁移时，补齐目录链接，让客户端在扫描技能目录时能找到新增内容。这一处修复的是已有安装缺少入口的问题，skill 的发现和加载仍由客户端负责。 [SRC22]'
matches = [p for p in doc.paragraphs if p.text == old]
assert len(matches) == 1
scope['rewrite'](matches[0], new)
edits.append({'before': old, 'after': matches[0].text})

xml = E.tostring(doc.element, encoding='UTF-8', xml_declaration=True, standalone=True)
buf = BytesIO()
with ZipFile(BytesIO(raw)) as src, ZipFile(buf, 'w') as dst:
    for info in src.infolist():
        dst.writestr(copy(info), xml if info.filename == 'word/document.xml' else src.read(info.filename))
final = buf.getvalue()
with ZipFile(BytesIO(raw)) as a, ZipFile(BytesIO(final)) as b:
    assert a.namelist() == b.namelist()
    changed = [name for name in a.namelist() if a.read(name) != b.read(name)]
    assert changed == ['word/document.xml']
    before = E.fromstring(a.read('word/document.xml'))
    after = E.fromstring(b.read('word/document.xml'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    for part in ['bookmarkStart', 'bookmarkEnd', 'instrText', 'sectPr']:
        assert [E.tostring(x) for x in before.findall('.//w:' + part, ns)] == [E.tostring(x) for x in after.findall('.//w:' + part, ns)], part
out = WORK / 'drafts/final-candidate.docx'
create(out, final)
check = Document(out)
assert len(check.paragraphs) == 144 and len(check.tables) == 8
text = '\n'.join(p.text for p in check.paragraphs)
assert '上述五个本地源码工作树' not in text
assert 'skills与' not in text
assert '这一处修复的是已有安装缺少入口的问题' in text
create(WORK / 'validation/final-candidate.json', json.dumps({'candidate_sha256': sha(final), 'previous_candidate_sha256': sha(raw), 'paragraphs': len(check.paragraphs), 'tables': len(check.tables), 'package_parts_changed': changed, 'edits': edits, 'readback': 'passed', 'render': 'pending'}, ensure_ascii=False, indent=2).encode('utf-8'))
create(WORK / 'analysis/final-report.md', scope['export_markdown'](check).encode('utf-8'))

result = json.loads((WORK / 'evidence/agno-reload/results-without-validation.json').read_text(encoding='utf-8'))
assert len(result['cases']) == 4 and all(c['result'] == 'pass' for c in result['cases'])
index = {'result_file': 'agno-reload/results-without-validation.json', 'scope': result['scope'], 'validation_enabled': False, 'tests': [{'id': f'SK{i:03d}', **case} for i, case in enumerate(result['cases'], 1)]}
create(WORK / 'evidence/test-index.json', json.dumps(index, ensure_ascii=False, indent=2).encode('utf-8'))

render = (DEL / 'analysis/summary-led-structure/render_final.ps1').read_text(encoding='utf-8')
old_root = r"$root='/workspace\deliverables\2026-12-03\analysis\summary-led-structure'"
assert render.count(old_root) == 1
render = render.replace(old_root, r"$root='/workspace\deliverables\2026-12-03\analysis\skills-comparison'")
create(WORK / 'scripts/render_final.ps1', render.encode('utf-8'))
print(json.dumps({'final_candidate': str(out), 'sha256': sha(final), 'edits': len(edits), 'test_index': str(WORK / 'evidence/test-index.json'), 'render_script': str(WORK / 'scripts/render_final.ps1')}, ensure_ascii=False))
