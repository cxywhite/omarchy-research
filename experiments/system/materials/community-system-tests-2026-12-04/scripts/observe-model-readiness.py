"""Read process names and memory accounting without user command lines or private files."""
import json, pathlib, time
def read(p):
    try: return pathlib.Path(p).read_text()
    except OSError: return ''
processes=[]
for p in pathlib.Path('/proc').iterdir():
    if not p.name.isdigit(): continue
    status={l.split(':',1)[0]:l.split(':',1)[1].strip() for l in read(p/'status').splitlines() if ':' in l}
    if not status: continue
    processes.append({'pid':int(p.name),'name':status.get('Name'),'ppid':status.get('PPid'),'rss_kib':int(status.get('VmRSS','0 kB').split()[0]),'anon_kib':int(status.get('RssAnon','0 kB').split()[0]),'file_kib':int(status.get('RssFile','0 kB').split()[0]),'swap_kib':int(status.get('VmSwap','0 kB').split()[0]),'cgroup':read(p/'cgroup').strip()})
samples=[]
for i in range(5):
    samples.append({'time':time.monotonic(),'meminfo':read('/proc/meminfo'),'pressure':read('/proc/pressure/memory'),'vmstat':read('/proc/vmstat')})
    if i<4:time.sleep(1)
print(json.dumps({'largest_processes':sorted(processes,key=lambda v:v['rss_kib'],reverse=True)[:20],'samples':samples}))
