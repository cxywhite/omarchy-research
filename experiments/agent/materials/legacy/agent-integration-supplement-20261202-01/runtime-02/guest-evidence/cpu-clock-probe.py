import os,time,pathlib,json,hashlib
cg=pathlib.Path('/proc/self/cgroup').read_text().strip().split('::',1)[1];base=pathlib.Path('/sys/fs/cgroup'+cg)
def sample():
    return {'monotonic':time.monotonic(),'raw':time.clock_gettime(time.CLOCK_MONOTONIC_RAW),'boottime':time.clock_gettime(time.CLOCK_BOOTTIME),'realtime':time.time(),'cpu':time.process_time(),'cpu_stat':{k:int(v) for k,v in [line.split() for line in (base/'cpu.stat').read_text().splitlines()]}}
before=sample();count=0;data=b'x'*65536
while time.clock_gettime(time.CLOCK_MONOTONIC_RAW)-before['raw']<10:
    hashlib.sha256(data).digest();count+=1
after=sample();deltas={k:after[k]-before[k] for k in ['monotonic','raw','boottime','realtime','cpu']}
print(json.dumps({'pid':os.getpid(),'cgroup':cg,'cpu_max':(base/'cpu.max').read_text().strip(),'clock_deltas':deltas,'cpu_ratio_raw':deltas['cpu']/deltas['raw'],'cpu_stat_delta':{k:after['cpu_stat'][k]-before['cpu_stat'][k] for k in before['cpu_stat']},'iterations':count}))
