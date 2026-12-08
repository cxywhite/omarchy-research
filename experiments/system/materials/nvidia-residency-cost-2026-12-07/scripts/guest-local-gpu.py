import argparse,ctypes,json,os,struct,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('mib',type=int,choices=[32,128]);p.add_argument('mode',choices=['resident','roundtrip']);a=p.parse_args()
class Memory(ctypes.Structure):
 _fields_=[('length',ctypes.c_ulong),('load_percent',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ['physical_total','physical_available','page_total','page_available','virtual_total','virtual_available','extended_available']]
def host():
 m=Memory();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return int(m.physical_available)
def gpu():
 r=subprocess.run(['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True)
 parts=[s.strip() for s in r.stdout.strip().split(',')];assert len(parts)==7
 return dict(name=parts[0],driver=parts[1],total_mib=int(parts[2]),used_mib=int(parts[3]),free_mib=int(parts[4]),utilization=int(parts[5]),temperature=int(parts[6]))
checks=[]
for i in range(2):
 v=gpu();v['host_available']=host();checks.append(v)
 assert v['free_mib']>4096 and v['host_available']>4*2**30 and v['utilization']<=15 and v['temperature']<75,checks
 if i==0:time.sleep(.6)
import torch
assert torch.cuda.is_available() and torch.cuda.device_count()==1
torch.cuda.init();torch.cuda.synchronize()
baseline_allocated=torch.cuda.memory_allocated();baseline_reserved=torch.cuda.memory_reserved();baseline_host_available=host()
assert baseline_host_available>4*2**30
n=a.mib*2**20//4;x=torch.full((n,),.25,dtype=torch.float32,device='cuda');x[::2].fill_(.75)
h=torch.empty(n,dtype=torch.float32,pin_memory=True)
# Warm the exact compute and copy operations, then restore identical input.
x.mul_(1.0001);x.add_(.0001);h.copy_(x,non_blocking=True);x.copy_(h,non_blocking=True);torch.cuda.synchronize()
x.fill_(.25);x[::2].fill_(.75);torch.cuda.synchronize()
events=[(torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)) for _ in range(8)]
start,end=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
t0=time.perf_counter();start.record()
for step,(first,last) in enumerate(events):
 first.record();x.mul_(1.0001);x.add_(.0001);last.record()
 if a.mode=='roundtrip' and step<7:h.copy_(x,non_blocking=True);x.copy_(h,non_blocking=True)
end.record();end.synchronize();wall=time.perf_counter()-t0
span=start.elapsed_time(end);compute=sum(first.elapsed_time(last) for first,last in events)
# Validate the complete even/odd subsets outside timing.
ref=torch.tensor([.75,.25],dtype=torch.float32)
for _ in range(8):ref.mul_(1.0001);ref.add_(.0001)
actual=[[x[::2].min().item(),x[::2].max().item()],[x[1::2].min().item(),x[1::2].max().item()]]
expected=ref.tolist();valid=all(abs(value-expected[i])<1e-6 for i,vals in enumerate(actual) for value in vals)
peak=torch.cuda.max_memory_allocated();assert peak-baseline_allocated<=512*2**20
post=gpu();post['host_available']=host()
result=dict(mib=a.mib,mode=a.mode,steps=8,iterations=n*8,torch=torch.__version__,cuda_runtime=torch.version.cuda,preflight=checks,postflight=post,wall_ms=wall*1000,cuda_stream_ms=span,compute_event_ms=compute,explicit_d2h_bytes=a.mib*2**20*7 if a.mode=='roundtrip' else 0,explicit_h2d_bytes=a.mib*2**20*7 if a.mode=='roundtrip' else 0,expected=expected,actual_min_max=actual,correct=valid,baseline_gpu_allocated=baseline_allocated,baseline_gpu_reserved=baseline_reserved,peak_gpu_allocated=peak,test_owned_pinned_bytes=n*4,baseline_host_available=baseline_host_available,within_one_second=wall<1,temperature_ok=post['temperature']<75)
print(json.dumps(result),flush=True)
assert valid and wall<1 and result['temperature_ok']
