"""Check the four content files, retained hashes, required explanations and local links."""
import hashlib,json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT.parents[1]/'deliverables/2026-12-04/community-system-results'
dest=ROOT/'validation/public-content-validation-01.json';assert not dest.exists()
manifest=json.loads((OUT/'content-manifest-final-01.json').read_text(encoding='utf-8'))
assert len(manifest)==4
private=re.compile(r'[A-Z]:[\\/]|/var/lib/|/home/|127\.0\.0\.1|host-user|\bwt@|cs-(?:arch|omarchy)4g|22417|22418')
rows=[]
for item in manifest:
    p=OUT/'reports'/item['file'];data=p.read_bytes();s=data.decode('utf-8')
    assert hashlib.sha256(data).hexdigest()==item['sha256'] and len(data)==item['bytes']
    assert not private.search(s),p.name
    assert '\ufffd' not in s and s.count('```')%2==0
    assert s.startswith('# ') and len(s)>500
    assert all(word not in s for word in ['待测试','待确定','尚不能证明','不保证','不能说明'])
    rows.append({'file':item['file'],'characters':len(s),'code_blocks':s.count('```')//2,'sha256':item['sha256']})
experiment=(OUT/'reports/experimental-report.md').read_text(encoding='utf-8')
assert all(experiment.count('**'+word+'。**')==5 for word in ['目的','做法','结果','结论'])
links=[]
files=[OUT/'README.md']+[OUT/'internal'/n for n in ['evidence-index.md','completion-and-selection.md','report-integration.md']]
for p in files:
    s=p.read_text(encoding='utf-8')
    for match in re.finditer(r'\[[^\]]+\]\(([^)]+)\)',s):
        value=match.group(1)
        if value.startswith(('https://','http://','#')):continue
        target=(p.parent/value.split('#',1)[0]).resolve()
        assert target.exists(),(p.name,value)
        links.append({'from':p.name,'target':value})
result={'public_documents':rows,'privacy_patterns_found':0,'experiment_explanations':5,'internal_links_checked':len(links),'local_links':links,'passed':True}
with dest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert json.loads(dest.read_text(encoding='utf-8'))==result
print(json.dumps({'documents':len(rows),'internal_links':len(links),'passed':True}))
