import json,os,subprocess,sys,time
os.sched_setaffinity(0,{0})
WORKER="\nimport json,os,resource,sys,time\nfrom pathlib import Path\nos.sched_setaffinity(0,{2})\ncg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')\nweight=int((cg/'cpu.weight').read_text());nice=os.getpriority(os.PRIO_PROCESS,0)\nassert weight==int(os.environ['EXPECTED_WEIGHT']) and nice==int(os.environ['EXPECTED_NICE'])\nassert int((cg/'memory.max').read_text())==128*2**20\nprint('ready',flush=True);start=float(sys.stdin.readline())\nwhile time.monotonic()<start:pass\nactual_start=time.monotonic();x=1;blocks=0;marks=[]\ndef mark():\n r=resource.getrusage(resource.RUSAGE_SELF)\n return dict(timestamp=time.monotonic(),blocks=blocks,cpu=r.ru_utime+r.ru_stime,\n             schedstat=list(map(int,Path('/proc/self/schedstat').read_text().split())))\nwhile time.monotonic()<start+11:\n for _ in range(5000):x=(1664525*x+1013904223)&0xffffffff\n blocks+=1\n if not marks and time.monotonic()>=start+2:marks.append(mark())\n if len(marks)==1 and time.monotonic()>=start+10:marks.append(mark())\nassert len(marks)==2\na,b=marks\nprint(json.dumps(dict(pid=os.getpid(),cgroup=str(cg),weight=weight,nice=nice,affinity=sorted(os.sched_getaffinity(0)),\n                     total_blocks=blocks,iterations=blocks*5000,checksum=x,start_lateness_ms=(actual_start-start)*1000,\n                     planned_window=[start+2,start+10],marks=marks,window_seconds=b['timestamp']-a['timestamp'],\n                     window_blocks=b['blocks']-a['blocks'],cpu_seconds=b['cpu']-a['cpu'],\n                     schedstat_delta=[y-z for z,y in zip(a['schedstat'],b['schedstat'])],\n                     boundary_error_ms=[(a['timestamp']-start-2)*1000,(b['timestamp']-start-10)*1000])),flush=True)\n"
BACKGROUND="\nimport json,subprocess,sys\nworker=sys.argv[1]\nchildren=[subprocess.Popen([sys.executable,'-B','-c',worker],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]\nfor p in children:assert p.stdout.readline().strip()=='ready'\nprint('ready',flush=True);start=sys.stdin.readline()\nfor p in children:p.stdin.write(start);p.stdin.flush()\nrows=[]\nfor p in children:\n p.stdin.close();rows.append(json.loads(p.stdout.readline()));p.wait(timeout=10);assert p.returncode==0,p.stderr.read()\nprint(json.dumps(rows))\n"
def launch(weight,nice,bg):
    code=BACKGROUND if bg else WORKER
    cmd=['systemd-run','--user','--scope','-p',f'CPUWeight={weight}','-p','MemoryMax=128M','-p','TasksMax=16',
         '--','/usr/bin/env',f'EXPECTED_WEIGHT={weight}',f'EXPECTED_NICE={nice}',
         '/usr/bin/nice','-n',str(nice),sys.executable,'-B','-c',code]
    if bg:cmd.append(WORKER)
    return subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

def expected_checksum(count):
    # Compose x -> a*x+c in logarithmic time, independent of the worker loop.
    a,c=1664525,1013904223;result_a,result_c=1,0
    while count:
        if count&1:result_a,result_c=(a*result_a)&0xffffffff,(a*result_c+c)&0xffffffff
        a,c=(a*a)&0xffffffff,(a*c+c)&0xffffffff
        count>>=1
    return (result_a+result_c)&0xffffffff

rows=[]
for weight,nice in [(100,0),(20,10),(20,10),(100,0)]:
 fg=launch(100,0,False);bg=launch(weight,nice,True)
 for p in (fg,bg):assert p.stdout.readline().strip()=='ready'
 start=time.monotonic()+.2
 for p in (fg,bg):p.stdin.write(str(start)+'\n');p.stdin.flush();p.stdin.close()
 foreground=json.loads(fg.stdout.readline());background=json.loads(bg.stdout.readline())
 for p in (fg,bg):p.wait(timeout=10);assert p.returncode==0,p.stderr.read()
 for r in [foreground,*background]:assert r['checksum']==expected_checksum(r['iterations'])
 assert foreground['cgroup']!=background[0]['cgroup']==background[1]['cgroup']
 rows.append(dict(background_weight=weight,background_nice=nice,foreground=foreground,background=background))
print(json.dumps(rows))
