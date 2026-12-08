from pathlib import Path
import json,subprocess,time
def run(args):
 p=subprocess.run(args,capture_output=True,text=True,timeout=10)
 return {'rc':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
r={'checked_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
r['running_test_units']=run(['systemctl','--user','list-units','--state=running','--no-legend','--plain','omr-20261204-*','omr2-20261204-*'])
r['research_slice']=run(['systemctl','--user','show','omarchy-research.slice','-p','ControlGroup','-p','MemoryCurrent','-p','TasksCurrent','-p','ManagedOOMMemoryPressure','-p','ManagedOOMSwap'])
r['latest_oomd_events']=run(['journalctl','-b','-u','systemd-oomd','-n','5','--no-pager','-o','short-iso'])
r['memory']='\n'.join(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith(('MemAvailable:','MemTotal:')))
r['fixture_files']=[p.name for p in (Path(__file__).resolve().parent/'resource-fixtures-v2').iterdir() if p.is_file()]
print(json.dumps(r,indent=2))
