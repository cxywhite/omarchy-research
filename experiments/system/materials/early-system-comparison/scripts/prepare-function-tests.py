from pathlib import Path
import base64, json
ROOT=Path(__file__).resolve().parents[1]
sources={
 'agno':ROOT/'sources/agno/libs/agno/agno/run/concurrency.py',
 'rr':ROOT/'sources/aios/aios/scheduler/rr_scheduler.py',
 'base':ROOT/'sources/aios/aios/scheduler/base.py',
 'models':ROOT/'sources/omarchy-local-ai/agent_local.py',
}
encoded={k:base64.b64encode(p.read_bytes()).decode() for k,p in sources.items()}
body=r'''
import ast, asyncio, base64, json, logging, os, threading, time, traceback
from contextlib import asynccontextmanager, suppress
from types import SimpleNamespace
from typing import Any, AsyncIterator, Dict, List, Optional, Callable
from weakref import WeakKeyDictionary
from pathlib import Path

results=[]
def extract(key,names,classname=None):
    tree=ast.parse(base64.b64decode(SOURCE_B64[key]).decode())
    nodes=tree.body if classname is None else next(x.body for x in tree.body if isinstance(x,ast.ClassDef) and x.name==classname)
    return ast.Module(body=[n for n in nodes if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and n.name in names],type_ignores=[])
def add(name,result):
    results.append({'test':name,**result});print(json.dumps(results[-1]),flush=True)

scope={'asyncio':asyncio,'asynccontextmanager':asynccontextmanager,'Optional':Optional,'AsyncIterator':AsyncIterator,'suppress':suppress,'_configured_limit':2,'_semaphores':WeakKeyDictionary()}
exec(compile(extract('agno',{'get_background_max_concurrency','background_run_slot'}),'agno-original-functions','exec'),scope)
async def scenario(limit,fail=False):
    scope['_configured_limit']=limit
    state={'active':0,'peak':0,'finished':0,'handled_errors':0}
    async def task(i):
        try:
            async with scope['background_run_slot']():
                state['active']+=1;state['peak']=max(state['peak'],state['active'])
                try:
                    await asyncio.sleep(.025)
                    if fail and i==0:raise ValueError('fixture')
                finally:state['active']-=1;state['finished']+=1
        except ValueError:state['handled_errors']+=1
    await asyncio.gather(*(task(i) for i in range(5)))
    return state
for limit,fail in [(1,False),(2,False),(0,False),(2,True)]:
    result=asyncio.run(scenario(limit,fail));add('agno-slots',{'input':{'limit':limit,'jobs':5,'fail_one':fail},'actual':result,'passed':result['peak']==(5 if limit==0 else limit) and result['finished']==5 and result['active']==0})

scope['_configured_limit']=2
shared={'active':0,'peak':0,'finished':0};lock=threading.Lock();barrier=threading.Barrier(2)
async def loop_jobs():
    async def task():
        async with scope['background_run_slot']():
            with lock:shared['active']+=1;shared['peak']=max(shared['peak'],shared['active'])
            await asyncio.sleep(.12)
            with lock:shared['active']-=1;shared['finished']+=1
    await asyncio.gather(*(task() for _ in range(4)))
def run_loop():barrier.wait();asyncio.run(loop_jobs())
ts=[threading.Thread(target=run_loop) for _ in range(2)]
for t in ts:t.start()
for t in ts:t.join()
add('agno-two-event-loops',{'input':{'limit_per_loop':2,'loops':2,'jobs_per_loop':4},'actual':shared,'passed':shared['peak']==4 and shared['finished']==8})

ns={'Any':Any,'List':List,'Dict':Dict,'Optional':Optional,'time':time,'logger':logging.getLogger('fixture'),'traceback':traceback}
exec(compile(extract('rr',{'_execute_batch_syscalls'},'RRScheduler'),'aios-original-rr-method','exec'),ns)
class Request:
    agent_name='synthetic-task'
    def set_status(self,v):self.status=v
    def set_time_limit(self,v):self.time_limit=v
    def set_start_time(self,v):self.start_time=v
    def get_pid(self):return 1
req=Request();scheduler=SimpleNamespace(time_slice=.025)
def executor(batch):
    start=time.monotonic()
    while time.monotonic()-start<.12:pass
    return ['completed']
start=time.monotonic();ns['_execute_batch_syscalls'](scheduler,[req],executor,'LLM');elapsed=time.monotonic()-start
add('aios-rr-executor-duration',{'input':{'time_slice_s':.025,'executor_wall_target_s':.12},'actual':{'forwarded_time_limit':req.time_limit,'elapsed_s':elapsed},'passed':req.time_limit==.025 and elapsed>=.12})

ns={'Thread':threading.Thread,'List':List,'Callable':Callable}
exec(compile(extract('base',{'start_processing_threads','stop_processing_threads'},'BaseScheduler'),'aios-original-thread-methods','exec'),ns)
stop=threading.Event();ready=threading.Barrier(3);ids=[]
def llm_worker():ids.append(threading.get_native_id());ready.wait();stop.wait(3)
def memory_worker():ids.append(threading.get_native_id());ready.wait();stop.wait(3)
s=SimpleNamespace(processing_threads={});before=len(list(Path('/proc/self/task').iterdir()))
ns['start_processing_threads'](s,[llm_worker,memory_worker]);ready.wait()
after=len(list(Path('/proc/self/task').iterdir()));stop.set();ns['stop_processing_threads'](s)
add('aios-native-worker-threads',{'actual':{'before':before,'during':after,'after':len(list(Path('/proc/self/task').iterdir())),'workers':len(ids),'unique_native_thread_ids':len(set(ids))},'passed':after-before==2 and len(set(ids))==2})

tree=ast.parse(base64.b64decode(SOURCE_B64['models']).decode());names={'LocalError','fits','pick_variant','gpu_memory_ceiling_gib','start_needs_gib','_pick_to_stop'}
nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
for n in tree.body:
    if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in {'RESERVE_GIB','INTEL_MEMORY_SHARE'} for t in n.targets):ast.literal_eval(n.value);nodes.append(n)
ns={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'omarchy-original-functions','exec'),ns)
recipe={'variant':[{'ctx':65536,'peak_ram_gib':40,'peak_gpu_gib':16},{'ctx':32768,'peak_ram_gib':20,'peak_gpu_gib':12}]}
for ram in [32,64]:
    x=ns['pick_variant'](recipe,{'ram_gib':ram},{'memory_gib':16})
    add('omarchy-context-selection',{'input':{'ram_gib':ram,'gpu_gib':16},'actual':x[0]['ctx'],'passed':x[0]['ctx']==(32768 if ram==32 else 65536)})
for demand in [24,24.01]:
    x=ns['fits']({'peak_ram_gib':demand,'peak_gpu_gib':16},{'ram_gib':32},{'memory_gib':16})
    add('omarchy-admission-boundary',{'input':{'ram_gib':32,'model_ram_gib':demand,'reserve_gib':8},'actual':x[0],'passed':x[0]==(demand==24)})
for gap,expected in [(10,['medium']),(26,['large','medium']),(50,[])]:
    x=ns['_pick_to_stop']({'small':8,'medium':12,'large':24},gap)
    add('omarchy-release-selection',{'input':{'model_gib':[8,12,24],'gap_gib':gap},'actual':x,'passed':x==expected})
assert all(x['passed'] for x in results)
print(json.dumps({'function_tests':len(results),'all_passed':True}),flush=True)
'''
code='SOURCE_B64='+repr(encoded)+'\n'+body
compile(code,'guest-function-tests.py','exec')
p=ROOT/'scripts/guest-function-tests.py'
with p.open('x') as f:f.write(code)
assert p.read_text()==code
print(json.dumps({'prepared':p.name,'bytes':p.stat().st_size,'original_function_sources':list(sources)}))
