"""Observe each existing session and host VM process; no service changes."""
import argparse,json,pathlib,psutil,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[1];OLD=ROOT.parent/'cross-system-lab-2026-12-04'
p=argparse.ArgumentParser();p.add_argument('machine',choices=['omarchy4g','arch4g']);a=p.parse_args()
ledger=ROOT/'evidence'/f'matrix-{a.machine}-idle-a.jsonl';assert not ledger.exists()
candidates=[v for v in psutil.process_iter(['pid','name','memory_info']) if v.info['name'].lower() in ['vboxheadless.exe','virtualboxvm.exe'] and v.info['memory_info'].rss>256*2**20]
assert len(candidates)==1,'Expected one actual VM worker';vm=candidates[0];birth=vm.create_time()
def sample():
 assert vm.create_time()==birth
 return {'time':time.monotonic(),'cpu':vm.cpu_times()._asdict(),'memory':vm.memory_info()._asdict(),'io':vm.io_counters()._asdict(),'threads':vm.num_threads()}
with ledger.open('x',encoding='utf-8') as journal:
 port,user,alias=(22417,'wt',22407) if a.machine=='omarchy4g' else (22418,'lab',22408)
 ssh=['ssh.exe','-F','none','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=[127.0.0.1]:'+str(alias),'-o','UserKnownHostsFile='+str(OLD/'access/known-hosts'),'-o','ConnectTimeout=8','-i',str(OLD/'access/arch-lab-ed25519'),'-p',str(port),user+'@127.0.0.1']
 calibration=subprocess.run(ssh+['/opt/cross-system-native311/bin/python3.11 -B -c "import os,json;print(json.dumps(dict(clock_ticks=os.sysconf(\'SC_CLK_TCK\'),page_size=os.sysconf(\'SC_PAGE_SIZE\'))))"'],capture_output=True,text=True,timeout=20)
 assert calibration.returncode==0,calibration.stderr
 units=json.loads(calibration.stdout)
 settle=[]
 for _ in range(60):settle.append(sample());time.sleep(1)
 journal.write(json.dumps({'settle':settle,'vm_pid':vm.pid,'created':birth,'units':units,'host_logical_cpus':psutil.cpu_count(),'guest_session':'existing desktop' if a.machine=='omarchy4g' else 'existing CLI'})+'\n');journal.flush()
 for round_id in [1,2,3]:
  label=f'cs-{a.machine}-idle-a-r{round_id}';assert not (ROOT/'evidence'/(label+'.json')).exists()
  cmd=[sys.executable,'-B',str(ROOT/'scripts/scenario-runner.py'),'run',label,'--machine',a.machine,'--mode','activity','--seconds','120','--gate-policy','pressure-v2','--preflight-seconds','5']
  child=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);samples=[]
  while child.poll() is None:samples.append(sample());time.sleep(1)
  out,err=child.communicate();record={'label':label,'exit_code':child.returncode,'stdout':out,'stderr':err,'host_vm_samples':samples}
  journal.write(json.dumps(record)+'\n');journal.flush();print(json.dumps({'round':round_id,'status':child.returncode}),flush=True)
  if child.returncode:raise SystemExit(child.returncode)
  cmd=[sys.executable,'-B',str(ROOT/'scripts/scenario-runner.py'),'get-result',label+'-export','--machine',a.machine,'--result-label',label]
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=45);journal.write(json.dumps({'export':label,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr})+'\n');journal.flush();assert r.returncode==0
