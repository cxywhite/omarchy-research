from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from hashlib import sha256
import json
from lxml import etree
from docx import Document
from docx.shared import Pt

stage = Path(r'/workspace\deliverables\2026-12-03\tmp\system-agent-workflows')
names = {
    '01-omarchy-system-agent-research-reviewed.docx': '7e65d0bc3dca8c52d2fa0b5fb31ef97963113cc6da4507a58c3bed7dab1eb386',
    '02-omarchy-system-agent-experiments-reviewed.docx': 'fafa4ee6e01579f7675cb70c10a3510760a6daa1588aed9473f70a989c26cead',
}
out = stage / 'drafts/final-v3'
assert not out.exists()
out.mkdir()
results = []
for name, expected in names.items():
    data = (stage / 'drafts/final-v2' / name).read_bytes()
    assert sha256(data).hexdigest() == expected
    changed = []
    if name.startswith('02-'):
        doc = Document(BytesIO(data))
        table = doc.tables[-1]
        assert len(table.rows) == 7
        assert [c.text for c in table.rows[0].cells] == ['对象', '固定版本／提交', '对照用途']
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_after = Pt(0)
                    paragraph.paragraph_format.line_spacing = 1.0
        refs = doc.paragraphs[-6:]
        assert [p.text[:5] for p in refs] == ['SRC05', 'SRC08', 'SRC13', 'SRC14', 'SRC18', 'SRC31']
        for paragraph in refs:
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.line_spacing = 1.0
        xml = etree.tostring(doc.element, encoding='UTF-8', xml_declaration=True, standalone=True)
        result = BytesIO()
        with ZipFile(BytesIO(data)) as source, ZipFile(result, 'w') as dest:
            for entry in source.infolist():
                dest.writestr(entry, xml if entry.filename == 'word/document.xml' else source.read(entry.filename))
        updated = result.getvalue()
        with ZipFile(BytesIO(data)) as old, ZipFile(BytesIO(updated)) as new:
            assert old.namelist() == new.namelist()
            changed = [part for part in old.namelist() if old.read(part) != new.read(part)]
            assert changed == ['word/document.xml']
            ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            trees = [etree.fromstring(z.read('word/document.xml')) for z in [old, new]]
            assert trees[0].xpath('//w:t/text()', namespaces=ns) == trees[1].xpath('//w:t/text()', namespaces=ns)
            for tree in trees:
                for spacing in tree.xpath('//w:spacing', namespaces=ns):
                    spacing.getparent().remove(spacing)
            assert etree.tostring(trees[0]) == etree.tostring(trees[1])
    else:
        updated = data
    target = out / name
    with target.open('xb') as f:
        f.write(updated)
    assert target.read_bytes() == updated
    with ZipFile(target) as z:
        assert z.testzip() is None
    Document(target)
    results.append({'file': name, 'sha256': sha256(updated).hexdigest(), 'source_sha256': expected, 'changed_parts': changed, 'text_unchanged': True, 'change': 'Only source-version table and six source paragraphs have tighter spacing.' if changed else 'Unchanged copy.'})
manifest = stage / 'validation/layout-v3.json'
with manifest.open('x', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
assert json.loads(manifest.read_text(encoding='utf-8')) == results
print(json.dumps(results, ensure_ascii=False))
