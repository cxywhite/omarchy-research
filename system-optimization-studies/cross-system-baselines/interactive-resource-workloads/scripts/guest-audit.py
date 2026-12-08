"""Read current guest capabilities and record bounded timing checks."""
import hashlib,json,os,pathlib,platform,resource,shutil,subprocess,time
def read(p):
    try:return pathlib.Path(p).read_text()
    except OSError as e:return str(e)
def run(args):
    r=subprocess.run(args,capture_output=True,text=True,timeout=15)
    return {'command':args,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
d={'kernel':platform.release(),'python':platform.python_version(),'euid':os.geteuid(),'cpu_count':os.cpu_count(),'affinity':sorted(os.sched_getaffinity(0)),
   'files':{p:read(p) for p in ['/proc/meminfo','/proc/pressure/cpu','/proc/pressure/memory','/proc/pressure/io','/sys/devices/system/clocksource/clocksource0/current_clocksource','/proc/sys/kernel/sched_bore','/proc/sys/vm/swappiness','/proc/self/cgroup']},
   'executables':{k:shutil.which(k) for k in ['gcc','cc','perf','zstd','gzip','glmark2','glxinfo','eglinfo','llama-bench','llama-cli','systemd-run','coredumpctl']}}
d['units']={u:run(['systemctl','show',u,'-p','AllowedCPUs','-p','CPUWeight','-p','MemoryHigh','-p','MemoryMax','-p','MemoryCurrent','-p','TasksCurrent']) for u in ['system.slice','user.slice','app.slice','app-models.slice','session.slice']}
d['packages']=run(['pacman','-Q','linux','linux-omarchy','systemd','glibc','mesa','hyprland','python','gzip','zstd','gdb'])
d['swap']=run(['swapon','--show','--bytes'])
d['mounts']=run(['findmnt','-rn','-o','TARGET,SOURCE,FSTYPE,OPTIONS'])
d['sessions']=run(['loginctl','list-sessions','--no-legend'])
d['services']=run(['systemctl','list-units','--type=service','--state=running','--no-legend','--plain'])
d['gpu']=run(['sh','-c','ls -l /dev/dri 2>/dev/null; command -v lspci >/dev/null && lspci -k | sed -n "/VGA compatible/,+4p"'])
d['runtime_binary_sha256']=hashlib.sha256(pathlib.Path(os.readlink('/proc/self/exe')).read_bytes()).hexdigest()
original=os.sched_getaffinity(0); d['clock_samples']=[]
try:
    for cpu in sorted(original):
        os.sched_setaffinity(0,{cpu})
        t=time.monotonic();c=time.process_time();count=0
        data=b'x'*65536
        while time.monotonic()-t<.25:
            hashlib.sha256(data).digest();count+=1
        d['clock_samples'].append({'cpu':cpu,'wall_s':time.monotonic()-t,'cpu_s':time.process_time()-c,'operations':count})
finally:os.sched_setaffinity(0,original)
print(json.dumps(d,ensure_ascii=False,indent=2))
