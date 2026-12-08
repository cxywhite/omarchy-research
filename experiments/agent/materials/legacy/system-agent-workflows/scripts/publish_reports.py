from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from lxml import etree
from docx import Document
import json, sys

sys.stdout.reconfigure(encoding='utf-8')
root = Path(r'/workspace\deliverables\2026-12-03')
stage = root / 'tmp/system-agent-workflows'
baseline = json.loads((stage / 'baseline.json').read_text(encoding='utf-8'))
expected_candidates = {
    '01-omarchy-system-agent-research-reviewed.docx': '7e65d0bc3dca8c52d2fa0b5fb31ef97963113cc6da4507a58c3bed7dab1eb386',
    '02-omarchy-system-agent-experiments-reviewed.docx': '3576da91ac19a104e511fa04f078ca8295380c8745c86fc942d219e772623aa6',
    'README.md': '39a262aad5afc15f551a49972cd2d7061000c5a9dab067842a64df9e02b03ecd',
}
manifest_path = stage / 'validation/publication.json'
assert not manifest_path.exists(), 'Publication already recorded; do not replay.'
for name, expected in baseline.items():
    assert sha256((root / name).read_bytes()).hexdigest() == expected, f'Current file drift: {name}'
    assert sha256((stage / 'before' / name).read_bytes()).hexdigest() == expected, f'Backup mismatch: {name}'
visual = json.loads((stage / 'validation/visual-review.json').read_text(encoding='utf-8'))
assert visual['research']['pages'] == 15 and visual['experiments']['pages'] == 9
tests = json.loads((stage / 'tests/run-02/results.json').read_text(encoding='utf-8'))
assert tests['total'] == tests['passed'] == 40
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
payloads = {}
checks = {}
for name, expected in expected_candidates.items():
    data = (stage / 'drafts/final-v3' / name).read_bytes()
    assert sha256(data).hexdigest() == expected
    assert len(data) > 1000
    if name.endswith('.docx'):
        with ZipFile(BytesIO(data)) as z, ZipFile(stage / 'before' / name) as before:
            assert z.testzip() is None
            assert z.namelist() == before.namelist()
            changed = [p for p in z.namelist() if z.read(p) != before.read(p)]
            assert set(changed) <= {'word/document.xml', 'word/numbering.xml'}
            x = etree.fromstring(z.read('word/document.xml'))
            old = etree.fromstring(before.read('word/document.xml'))
            assert [etree.tostring(e) for e in x.xpath('//w:sectPr', namespaces=ns)] == [etree.tostring(e) for e in old.xpath('//w:sectPr', namespaces=ns)]
            anchors = x.xpath('//w:hyperlink/@w:anchor', namespaces=ns)
            bookmarks = set(x.xpath('//w:bookmarkStart/@w:name', namespaces=ns))
            assert not set(anchors) - bookmarks
        doc = Document(BytesIO(data))
        checks[name] = {'paragraphs': len(doc.paragraphs), 'native_tables': len(doc.tables), 'changed_package_parts': changed, 'zip_valid': True, 'internal_links_valid': True, 'section_geometry_preserved': True}
    payloads[name] = data

published = []
for name, data in payloads.items():
    target = root / name
    assert target.parent == root and target.is_file()
    assert sha256(target.read_bytes()).hexdigest() == baseline[name], f'File changed before save: {name}'
    target.write_bytes(data)
    reread = target.read_bytes()
    assert reread == data
    if name.endswith('.docx'):
        with ZipFile(BytesIO(reread)) as z:
            assert z.testzip() is None
        Document(BytesIO(reread))
    published.append({'file': name, 'before_sha256': baseline[name], 'after_sha256': sha256(reread).hexdigest(), 'backup': 'before/' + name, 'readback_verified': True})

csv_name = '03-omarchy-system-agent-results.csv'
assert sha256((root / csv_name).read_bytes()).hexdigest() == baseline[csv_name]
for name, expected in baseline.items():
    assert sha256((stage / 'before' / name).read_bytes()).hexdigest() == expected
report = {'status': 'published_and_readback_verified', 'published': published, 'document_checks': checks, 'research_pages': 15, 'experiments_pages': 9, 'isolated_checks_passed': 40, 'csv_unchanged': {'file': csv_name, 'sha256': baseline[csv_name]}, 'all_baseline_backups_preserved': True, 'deleted_or_moved_files': 0, 'system_configuration_changed': False}
with manifest_path.open('x', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
assert json.loads(manifest_path.read_text(encoding='utf-8')) == report
print(json.dumps(report, ensure_ascii=False))
