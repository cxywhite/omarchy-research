"""Read-only final check of the explicitly owned experiment artifacts."""
from pathlib import Path
import hashlib, json, subprocess, time
base=Path(__file__).resolve().parent
def run(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=12)
    return {'rc':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
retained={n:(base/n).is_dir() for n in ['resource-fixtures-v2','supplement-fixtures-v1','migration-recovery-fixtures-v1','migration-recovery-fixtures-v2']}
results={
 'checked_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
 'running_test_units':run(['systemctl','--user','list-units','--type=service','--state=running','--no-legend','omr-*','omr2-*','omr3-*']),
 'research_slice':run(['systemctl','--user','show','omarchy-research.slice','-p','TasksCurrent','-p','MemoryCurrent','-p','ManagedOOMSwap','-p','ManagedOOMMemoryPressure']),
 'new_oomd_actions':run(['journalctl','-u','systemd-oomd','--since','2026-12-04 01:00:45','--no-pager','-o','cat']),
 'fixture_directories_retained':retained,
 'result_hashes':{n:hashlib.sha256((base/n/'results.json').read_bytes()).hexdigest() for n in ['supplement-fixtures-v1','migration-recovery-fixtures-v1','migration-recovery-fixtures-v2']},
 'memory_available_kib':int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:'))),
}
print(json.dumps(results,indent=2),flush=True)
assert all(retained.values())
assert results['running_test_units']['rc']==0 and not results['running_test_units']['stdout']
assert 'TasksCurrent=0' in results['research_slice']['stdout']
