"""Compile unchanged Snapper selection methods with in-memory metadata adapters."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
TASK = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'deliverables/2026-12-03/omarchy-system-attribution/tmp/sources/snapper/client/cleanup.cc'
OUT = TASK/'evidence/snapper-original-01'
OUT.mkdir(exist_ok=False)
text = SOURCE.read_text(encoding='utf-8')
filters = text[text.index('void\nCleaner::filter('):text.index('void\nCleaner::remove(')]
number_class = text[text.index('class NumberCleaner :'):text.index('void\nCleanupOperation::do_cleanup_number(')]
assert 'delete_snapshots' not in filters+number_class
assert 'ret.push_front(it)' in number_class and 'filter_pre_post' in filters
header = r'''
#include <algorithm>
#include <ctime>
#include <iostream>
#include <list>
#include <map>
#include <string>
#include <vector>
using namespace std;
enum SnapshotType { SINGLE, PRE, POST };
struct Snapshot {
 unsigned num, pair; time_t date; string cleanup; SnapshotType type;
 map<string,string> userdata;
 unsigned getNum() const { return num; }
 time_t getDate() const { return date; }
 const string& getCleanup() const { return cleanup; }
 SnapshotType getType() const { return type; }
 const map<string,string>& getUserdata() const { return userdata; }
};
struct ProxySnapshots {
 vector<Snapshot> rows;
 using iterator=vector<Snapshot>::iterator;
 using const_iterator=iterator;
 unsigned default_id=0,active_id=0;
 iterator begin(){return rows.begin();} iterator end(){return rows.end();}
 iterator by_id(unsigned id){return find_if(begin(),end(),[id](const Snapshot&s){return s.num==id;});}
 iterator getDefault(){return by_id(default_id);}
 iterator getActive(){return by_id(active_id);}
 iterator findPost(iterator it){return by_id(it->pair);}
 iterator findPre(iterator it){return by_id(it->pair);}
};
struct Range { enum Value{MIN,MAX}; unsigned n; unsigned value(Value)const{return n;} };
struct Parameters {time_t min_age=0; virtual ~Parameters()=default;};
struct NumberParameters: Parameters {Range limit,limit_important;};
struct ProxyCleanable {};
class Cleaner {
public:
 Cleaner(ProxyCleanable&,bool,const Parameters&p):parameters(p){}
 virtual ~Cleaner()=default;
 virtual list<ProxySnapshots::iterator> calculate_candidates(ProxySnapshots&,const Range::Value&)=0;
 list<ProxySnapshots::iterator> run(ProxySnapshots&s){auto r=calculate_candidates(s,Range::MAX);filter(s,r);return r;}
protected:
 struct younger_than {
  younger_than(time_t t):t(t){}
  bool operator()(ProxySnapshots::const_iterator it){return it->getDate()>t;}
  const time_t t;
 };
 void filter(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 void filter_undeletables(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 void filter_min_age(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 void filter_pre_post(ProxySnapshots&,list<ProxySnapshots::iterator>&)const;
 const Parameters& parameters;
};
static time_t fixture_now;
#define time(ptr) fixture_now
'''
main = r'''
#undef time
int main(){
 unsigned count; NumberParameters p; ProxySnapshots s; ProxyCleanable c;
 if(!(cin>>count>>p.limit.n>>p.limit_important.n>>p.min_age>>fixture_now>>s.default_id>>s.active_id))return 2;
 for(unsigned i=0;i<count;i++){
  Snapshot x; int important,type;
  if(!(cin>>x.num>>x.date>>x.cleanup>>important>>type>>x.pair))return 3;
  x.type=static_cast<SnapshotType>(type);
  if(important)x.userdata["important"]="yes";
  s.rows.push_back(x);
 }
 NumberCleaner cleaner(c,false,p);
 auto result=cleaner.run(s);
 cout<<"["; bool first=true;
 for(auto it:result){if(!first)cout<<",";first=false;cout<<it->getNum();}
 cout<<"]\n";
 return 0;
}
'''
(OUT/'original-selector.cpp').write_text(header+filters+number_class+main,encoding='utf-8')
(OUT/'extracted-original.cpp').write_text(filters+number_class,encoding='utf-8')

# Restrict this compiler process and inherited children to at most two host CPUs.
k32=ctypes.windll.kernel32
k32.GetCurrentProcess.restype=ctypes.c_void_p
handle=k32.GetCurrentProcess()
allowed,system=ctypes.c_size_t(),ctypes.c_size_t()
k32.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
k32.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
assert k32.GetProcessAffinityMask(handle,ctypes.byref(allowed),ctypes.byref(system))
bits=[1<<i for i in range(64) if allowed.value & (1<<i)]
mask=sum(bits[:2])
assert k32.SetProcessAffinityMask(handle,mask)
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe'
exe=OUT/'original-selector.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),
         ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
command=[str(zig),'c++','-target','x86_64-windows-gnu','-std=c++17','-O1','-o',str(exe),str(OUT/'original-selector.cpp')]
build=subprocess.run(command,capture_output=True,text=True,env=env)
build_record=dict(command=command,exit_code=build.returncode,stdout=build.stdout,stderr=build.stderr,host_cpu_mask=mask)
(OUT/'build.json').write_text(json.dumps(build_record,indent=2),encoding='utf-8')
assert build.returncode==0,build.stderr
prior=json.loads((TASK/'evidence/snapshot-replay-01.json').read_text(encoding='utf-8'))
cases=[]
def run(name,rows,policy,now,expected,default=0,active=0):
    lines=[f"{len(rows)} {policy['NUMBER_LIMIT']} {policy['NUMBER_LIMIT_IMPORTANT']} {policy['NUMBER_MIN_AGE']} {now} {default} {active}"]
    for r in rows:
        pair=r.get('pair',0)
        kind=0 if not pair else (1 if pair>r['id'] else 2)
        lines.append(f"{r['id']} {r['time']} {r['cleanup']} {int(r['important'])} {kind} {pair}")
    data='\n'.join(lines)+'\n'
    result=subprocess.run([str(exe)],input=data,capture_output=True,text=True)
    actual=json.loads(result.stdout) if result.returncode==0 else None
    cases.append(dict(id=name,input=data,expected=expected,actual=actual,exit_code=result.returncode,stderr=result.stderr,match=actual==expected))
now=prior['input']['now']
for i,case in enumerate(prior['cases']):
    rows=prior['input']['initial'] + (prior['input']['pairs'] if case['scene']=='after-three-pairs' else [])
    run(f'SN{i+1:02}',rows,prior['input']['policies'][case['policy']],now,case['proposed_delete'])
policy=dict(NUMBER_LIMIT='0',NUMBER_LIMIT_IMPORTANT='0',NUMBER_MIN_AGE='7200')
rows=[dict(id=i,time=now-age,cleanup='number',important=False) for i,age in [(30,7200),(31,7199)]]
run('SN09-age-boundary',rows,policy,now,[30])
run('SN10-active-default',rows,{**policy,'NUMBER_MIN_AGE':'0'},now,[],default=30,active=31)
rows=[dict(id=40,time=now-8000,cleanup='number',important=False,pair=41),dict(id=41,time=now-8000,cleanup='number',important=False,pair=40)]
run('SN11-pair-split',rows,{**policy,'NUMBER_LIMIT':'1'},now,[])
run('SN12-pair-together',rows,policy,now,[40,41])
rows=[dict(id=50,time=now-8000,cleanup='timeline',important=False),dict(id=51,time=now-8000,cleanup='none',important=False)]
run('SN13-other-algorithm',rows,policy,now,[])
# A fresh pre-upgrade snapshot displaced by six later number snapshots.
rows=[dict(id=i,time=now-60+(i-60)*2,cleanup='number',important=False) for i in range(60,67)]
new=prior['input']['policies']['omarchy']
run('SN14-fresh-zero-age',rows,new,now,[60,61])
run('SN15-fresh-two-hour-age',rows,{**new,'NUMBER_MIN_AGE':'7200'},now,[])
record=dict(source=str(SOURCE.relative_to(ROOT)),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            extraction='Unchanged NumberCleaner class and Cleaner filter method bodies; in-memory metadata, single numeric Range, deterministic time, no deletion backend',
            executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),cases=cases,all_match=all(c['match'] for c in cases))
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert json.loads((OUT/'results.json').read_text(encoding='utf-8'))==record
print(json.dumps(record,indent=2))
assert record['all_match']
