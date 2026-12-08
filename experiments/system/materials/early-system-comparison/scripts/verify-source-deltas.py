from pathlib import Path
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[1];S=ROOT/'sources'
OLD=ROOT.parents[1]/'2026-12-03/omarchy-system-attribution/tmp/sources'
P=OLD/'omarchy-packages/pkgbuilds/linux-omarchy'
def patch_hunks(text):
 lines=text.splitlines();i=0;current=None
 while i<len(lines):
  if lines[i].startswith('+++ '):current=lines[i][4:].split('/',1)[-1]
  m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',lines[i])
  if not m:i+=1;continue
  a=int(m.group(2) or 1);b=int(m.group(4) or 1);old=[];new=[];i+=1
  while len(old)<a or len(new)<b:
   x=lines[i];i+=1
   if x.startswith(' '):old.append(x[1:]);new.append(x[1:])
   elif x.startswith('-'):old.append(x[1:])
   elif x.startswith('+'):new.append(x[1:])
   elif x.startswith('\\'):continue
   else:raise ValueError('Malformed hunk')
  assert len(old)==a and len(new)==b
  yield current,old,new,int(m.group(1))

data=(S/'linux-7.3.6/kernel/sched/fair.c').read_text().splitlines();steps=[];all_ok=True
names=list(dict.fromkeys(re.findall(r'^\s+([\w.-]+\.patch)\{,\.sig\}',(P/'PKGBUILD').read_text(),re.M)))
for name in names:
 text=(P/name).read_text()
 if 'kernel/sched/fair.c' not in text:continue
 hs=[x for x in patch_hunks(text) if x[0]=='kernel/sched/fair.c']
 if not hs:continue
 copied=S/'omarchy-packages/pkgbuilds/linux-omarchy'/name
 if not copied.exists():
  with copied.open('xb') as f:f.write((P/name).read_bytes())
 item={'patch':name,'hunks':len(hs),'matched':0}
 for _,a,b,line in hs:
  candidates=[i for i in range(len(data)-len(a)+1) if data[i:i+len(a)]==a]
  if len(candidates)!=1:
   item['error']={'context_matches':len(candidates),'nominal_old_line':line};all_ok=False;break
  i=candidates[0];data[i:i+len(a)]=b;item['matched']+=1
 steps.append(item)
 if not all_ok:break
if all_ok:
 target=S/'derived-kernel/kernel/sched/fair.c';target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as f:f.write('\n'.join(data)+'\n')
out={'baseline':'Linux 7.3.6','method':'Sequential unique exact-context application in memory; original inputs preserved','all_hunks_match':all_ok,'steps':steps,'total_hunks':sum(x['matched'] for x in steps)}
with (ROOT/'evidence/cpu-scheduler-patch-check.json').open('x') as f:json.dump(out,f,indent=2)

core=[]
def additions(p,filename):
 text=p.read_text().splitlines();active=False;result=[]
 for l in text:
  if l.startswith('+++ '):active=l[4:].split('/',1)[-1]==filename
  elif active and l.startswith('+'):result.append(l[1:])
 return '\n'.join(result)+'\n'
for label,pack,up,filename in [('BORE','0110-bore-7.0.1.patch','bore/patches/testing/0001-linux7.3-rc2-bore-7.0.1.patch','kernel/sched/bore.c'),('ADIOS','0150-adios-3.3.0r2.patch','adios/patches/stable/0001-linux7.3-rc1-ADIOS-3.3.0r3.patch','block/adios.c')]:
 a=additions(P/pack,filename);b=additions(S/up,filename);assert a==b
 core.append({'component':label,'core_file':filename,'identical':True,'lines':len(a.splitlines()),'sha256':hashlib.sha256(a.encode()).hexdigest()})
with (ROOT/'evidence/core-upstream-comparison.json').open('x') as f:json.dump(core,f,indent=2)
for name in ['etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf']:
 dst=S/'omarchy'/name;dst.parent.mkdir(parents=True,exist_ok=True)
 with dst.open('xb') as f:f.write((OLD/'omarchy'/name).read_bytes())
print(json.dumps({'scheduler':out,'upstream_cores':core},indent=2))
