import argparse,ctypes as C,json,os,struct,subprocess,time
from pathlib import Path
os.environ['CUDA_CACHE_DISABLE']='1'
p=argparse.ArgumentParser();p.add_argument('mib',type=int,choices=[32,128]);p.add_argument('mode',choices=['resident','roundtrip','context']);a=p.parse_args()
class Memory(C.Structure):
 _fields_=[('length',C.c_ulong),('load_percent',C.c_ulong)]+[(k,C.c_ulonglong) for k in ['physical_total','physical_available','page_total','page_available','virtual_total','virtual_available','extended_available']]
def host():
 m=Memory();m.length=C.sizeof(m);assert C.windll.kernel32.GlobalMemoryStatusEx(C.byref(m));return int(m.physical_available)
def gpu():
 s=subprocess.run(['nvidia-smi','--query-gpu=name,driver_version,memory.free,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True).stdout.strip().split(',')
 return dict(name=s[0].strip(),driver=s[1].strip(),free_mib=int(s[2]),utilization=int(s[3]),temperature=int(s[4]))
checks=[]
for i in range(2):
 v=gpu();v['host_available']=host();checks.append(v)
 assert v['free_mib']>4096 and v['host_available']>4*2**30 and v['utilization']<=15 and v['temperature']<75,checks
 if not i:time.sleep(.6)
cuda=C.WinDLL('C:/Windows/System32/nvcuda.dll')
def bind(lib,name,args):
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=C.c_int;return fn
def call(fn,*args):
 code=fn(*args)
 if code:raise RuntimeError(fn.__name__+' status '+str(code))
V=C.c_void_p;P=C.POINTER;U=C.c_uint;I=C.c_int;SZ=C.c_size_t;D=C.c_uint64
init=bind(cuda,'cuInit',[U]);devget=bind(cuda,'cuDeviceGet',[P(I),I]);ctxcreate=bind(cuda,'cuCtxCreate_v2',[P(V),U,I]);sync=bind(cuda,'cuCtxSynchronize',[])
call(init,0);device=I();call(devget,C.byref(device),0);context=V();call(ctxcreate,C.byref(context),0,device);call(sync)
context_free=host();result=dict(mode=a.mode,mib=a.mib,preflight=checks,context_host_available=context_free,cache_disabled=True)
if a.mode=='context':print(json.dumps(result));raise SystemExit(0)
assert context_free>4*2**30,result
libdir=Path('C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v12.9/bin');dllpath=os.add_dll_directory(str(libdir));nvrtc=C.WinDLL(str(libdir/'nvrtc64_120_0.dll'))
create=bind(nvrtc,'nvrtcCreateProgram',[P(V),C.c_char_p,C.c_char_p,I,P(C.c_char_p),P(C.c_char_p)]);compile=bind(nvrtc,'nvrtcCompileProgram',[V,I,P(C.c_char_p)]);getsize=bind(nvrtc,'nvrtcGetPTXSize',[V,P(SZ)]);getptx=bind(nvrtc,'nvrtcGetPTX',[V,V])
source=b'extern "C" __global__ void init_data(float* x,unsigned int n){unsigned int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)x[i]=(i&1)?0.25f:0.75f;}\nextern "C" __global__ void step(float* x,unsigned int n){unsigned int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)x[i]=x[i]*1.0001f+0.0001f;}'
program=V();call(create,C.byref(program),source,b'residency.cu',0,None,None)
opts=(C.c_char_p*3)(b'--gpu-architecture=compute_89',b'--std=c++14',b'--fmad=false');status=compile(program,3,opts)
if status:
 gs=bind(nvrtc,'nvrtcGetProgramLogSize',[V,P(SZ)]);gl=bind(nvrtc,'nvrtcGetProgramLog',[V,V]);ls=SZ();call(gs,program,C.byref(ls));buf=C.create_string_buffer(ls.value);call(gl,program,buf);raise RuntimeError(buf.value.decode())
ptxsize=SZ();call(getsize,program,C.byref(ptxsize));ptx=C.create_string_buffer(ptxsize.value);call(getptx,program,ptx)
moduleload=bind(cuda,'cuModuleLoadData',[P(V),V]);getfn=bind(cuda,'cuModuleGetFunction',[P(V),V,C.c_char_p]);alloc=bind(cuda,'cuMemAlloc_v2',[P(D),SZ]);hostalloc=bind(cuda,'cuMemAllocHost_v2',[P(V),SZ]);streamcreate=bind(cuda,'cuStreamCreate',[P(V),U])
eventcreate=bind(cuda,'cuEventCreate',[P(V),U]);record=bind(cuda,'cuEventRecord',[V,V]);elapsed=bind(cuda,'cuEventElapsedTime',[P(C.c_float),V,V]);eventsync=bind(cuda,'cuEventSynchronize',[V]);launch=bind(cuda,'cuLaunchKernel',[V,U,U,U,U,U,U,U,V,P(V),P(V)])
d2h=bind(cuda,'cuMemcpyDtoHAsync_v2',[V,D,SZ,V]);h2d=bind(cuda,'cuMemcpyHtoDAsync_v2',[D,V,SZ,V])
module=V();call(moduleload,C.byref(module),ptx);initializer=V();step=V();call(getfn,C.byref(initializer),module,b'init_data');call(getfn,C.byref(step),module,b'step')
compiled_free=host();assert compiled_free>4*2**30,{'post_compile_free':compiled_free}
size=a.mib*2**20;n=U(size//4);ptr=D();hp=V();call(alloc,C.byref(ptr),size);call(hostalloc,C.byref(hp),size);stream=V();call(streamcreate,C.byref(stream),1)
args=(V*2)(C.cast(C.byref(ptr),V),C.cast(C.byref(n),V));grid=(n.value+255)//256
def kernel(fn):call(launch,fn,grid,1,1,256,1,1,0,stream,args,None)
def event():
 e=V();call(eventcreate,C.byref(e),0);return e
def ms(x,y):
 value=C.c_float();call(elapsed,C.byref(value),x,y);return value.value
kernel(initializer);kernel(step);call(d2h,hp,ptr,size,stream);call(h2d,ptr,hp,size,stream);call(sync);kernel(initializer);call(sync)
events=[(event(),event()) for _ in range(8)];start=event();end=event()
# Prime events before timing; the same set is reused in both modes.
for first,last in events:call(record,first,stream);call(record,last,stream)
call(record,start,stream);call(record,end,stream);call(eventsync,end)
ready_free=host();assert ready_free>4*2**30,{'ready_host_free':ready_free,'test_bytes':size}
t0=time.perf_counter();call(record,start,stream)
for i,(first,last) in enumerate(events):
 call(record,first,stream);kernel(step);call(record,last,stream)
 if a.mode=='roundtrip' and i<7:call(d2h,hp,ptr,size,stream);call(h2d,ptr,hp,size,stream)
call(record,end,stream);call(eventsync,end);wall=time.perf_counter()-t0
span=ms(start,end);compute=sum(ms(first,last) for first,last in events)
# Final transfer is identical for both modes and excluded from timing.
call(d2h,hp,ptr,size,stream);call(sync)
def f32(v):return struct.unpack('f',struct.pack('f',v))[0]
expected=[f32(.75),f32(.25)]
for _ in range(8):expected=[f32(f32(v*f32(1.0001))+f32(.0001)) for v in expected]
pattern=struct.pack('ff',*expected);block=pattern*8192;correct=True
for offset in range(0,size,len(block)):
 length=min(len(block),size-offset)
 if C.string_at(hp.value+offset,length)!=block[:length]:correct=False;break
post=gpu();post['host_available']=host()
result.update(steps=8,roundtrips=7 if a.mode=='roundtrip' else 0,elements=n.value,operations='mul-add-fmad-disabled',wall_ms=wall*1000,cuda_stream_ms=span,compute_event_ms=compute,explicit_d2h_bytes=size*7 if a.mode=='roundtrip' else 0,explicit_h2d_bytes=size*7 if a.mode=='roundtrip' else 0,correct=correct,expected=expected,test_gpu_bytes=size,test_pinned_host_bytes=size,post_compile_host_available=compiled_free,ready_host_available=ready_free,postflight=post,within_one_second=wall<1,temperature_ok=post['temperature']<75)
print(json.dumps(result),flush=True);assert correct and wall<1 and result['temperature_ok']
