"""Read-only verification of this research archive. No network or experiments."""
from pathlib import Path
import argparse,csv,hashlib,html,json,re,sys,unicodedata,urllib.parse
ROOT=Path(__file__).resolve().parents[1]
MD=re.compile(r'(?P<label>!?\[(?:[^\[\]\n]|\[[^\]\n]*\])*\])\((?P<target><[^>\n]+>|[^)\n]+)\)')
HTML=re.compile(r'\b(?:href|src)\s*=\s*["\']([^"\']+)["\']',re.I)
EXCLUDED=set()
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def files():
 return sorted(p for p in ROOT.rglob('*') if p.is_file() and p.relative_to(ROOT).as_posix() not in EXCLUDED and '__pycache__' not in p.parts and '.git' not in p.parts and not p.is_relative_to(ROOT/'external') and not p.is_relative_to(ROOT/'reproduction-output'))
def prose(t):
 return re.sub(r'(?ms)^(```|~~~)[^\n]*\n.*?^\1[^\n]*$', '',t)
def slug(s):
 s=re.sub(r'<[^>]+>','',s)
 s=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',s)
 s=s.replace('`','').lower().strip()
 return ''.join(c for c in s if c in ' -_' or unicodedata.category(c)[0] in 'LN').replace(' ','-')
ANCHORS={}
def anchors(p):
 if p in ANCHORS:return ANCHORS[p]
 t=p.read_text(encoding='utf-8-sig',errors='replace');a=set(re.findall(r'(?:id|name)=["\']([^"\']+)["\']',t));seen={}
 if p.suffix=='.md':
  for h in re.findall(r'^#{1,6}\s+(.+?)\s*#*$',prose(t),re.M):
   s=slug(h);n=seen.get(s,0);seen[s]=n+1;a.add(s+('-'+str(n) if n else ''))
 ANCHORS[p]=a;return a

def check(no_hashes=False):
 fs=files();issues=[];checks={'files':len(fs),'json_files':0,'hashes':0,'documents':0,'local_links':0,'anchors':0,'source_line_ranges':0}
 mf=ROOT/'repository-validation/file-inventory/repository-files.json'
 if not no_hashes:
  if not mf.exists():issues.append({'check':'manifest','file':str(mf.relative_to(ROOT)),'reason':'missing'})
  else:
   rows=json.loads(mf.read_text(encoding='utf-8'));expected={r['path'] for r in rows}
   for row in rows:
    p=(ROOT/row['path']).resolve()
    if not p.is_relative_to(ROOT) or not p.is_file():issues.append({'check':'hash','file':row['path'],'reason':'missing'});continue
    if digest(p)!=row['sha256']:issues.append({'check':'hash','file':row['path'],'reason':'mismatch'})
    checks['hashes']+=1
   actual={p.relative_to(ROOT).as_posix() for p in fs if p!=mf}
   for path in sorted(actual-expected):issues.append({'check':'manifest','file':path,'reason':'not listed'})
 for p in fs:
  rel=p.relative_to(ROOT).as_posix()
  if p.is_symlink():issues.append({'check':'symlink','file':rel,'reason':'external dependency'})
  if not rel.isascii():issues.append({'check':'filename','file':rel,'reason':'non ASCII'})
  if p.stat().st_size>50*1024*1024:issues.append({'check':'size','file':rel,'reason':'over 50 MiB'})
  if p.suffix.lower()=='.json':
   try:json.loads(p.read_text(encoding='utf-8-sig'));checks['json_files']+=1
   except (ValueError,UnicodeError):issues.append({'check':'json','file':rel,'reason':'parse failure'})
 nav=ROOT/'repository-validation/check-results/navigation-files.json'
 docnames=set(json.loads(nav.read_text(encoding='utf-8'))) if nav.exists() else set()
 for directory in ['research-reports','reproduction-guides']:
  docnames.update(p.relative_to(ROOT).as_posix() for p in (ROOT/directory).rglob('*.md'))
 docnames.update(p.relative_to(ROOT).as_posix() for p in ROOT.rglob('README.md') if '.git' not in p.parts and not (p.is_relative_to(ROOT/'source-snapshots') and p.parent!=ROOT/'source-snapshots'))
 docnames.update(['README.md','THIRD_PARTY_NOTICES.md','SECURITY.md','source-snapshots/README.md','source-snapshots/agent-source-index.md','source-snapshots/origin-and-license-notes.md','agent-integration-studies/README.md','reproduction-guides/agent-model-tests/environment-setup.md','system-optimization-studies/README.md','reproduction-guides/system-benchmarks/environment-setup.md'])
 for rel in sorted(docnames):
  p=ROOT/rel
  if not p.is_file():issues.append({'check':'document','file':rel,'reason':'missing'});continue
  t=p.read_text(encoding='utf-8-sig',errors='replace');checks['documents']+=1
  ts=[m['target'] for m in MD.finditer(prose(t))] if p.suffix=='.md' else HTML.findall(t)
  for raw in ts:
   raw=html.unescape(raw.strip().strip('<>'));raw=re.sub(r'\s+"[^"\n]*"$','',raw)
   if raw.startswith(('http://','https://','mailto:','data:','javascript:')):continue
   base,sep,frag=raw.partition('#');base=urllib.parse.unquote(base);frag=urllib.parse.unquote(frag)
   q=(p.parent/base).resolve() if base else p.resolve();checks['local_links']+=1
   if not q.is_relative_to(ROOT) or not q.exists():issues.append({'check':'link','file':rel,'target':raw,'reason':'outside or missing'});continue
   if frag and q.is_file():
    checks['anchors']+=1
    ln=re.fullmatch(r'L(\d+)(?:-L?(\d+))?',frag)
    if ln:
     checks['source_line_ranges']+=1
     count=len(q.read_bytes().splitlines())
     if int(ln[1])<1 or int(ln[2] or ln[1])>count:issues.append({'check':'line','file':rel,'target':raw,'reason':'out of range'})
    elif q.suffix.lower() in {'.md','.html','.htm'} and frag not in anchors(q):issues.append({'check':'anchor','file':rel,'target':raw,'reason':'missing'})
 return {'status':'pass' if not issues else 'fail','checks':checks,'issues':issues}
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--no-hashes',action='store_true');parser.add_argument('--details',action='store_true');a=parser.parse_args();result=check(a.no_hashes)
 print(json.dumps(result if a.details else {'status':result['status'],'checks':result['checks'],'issue_count':len(result['issues'])},ensure_ascii=False,indent=2))
 raise SystemExit(bool(result['issues']))
