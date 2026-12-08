"""Start one real, bounded AgentOS service in an exclusive lab fixture."""
import argparse
import json
import pathlib
import socket
import subprocess
import time
import urllib.request

parser=argparse.ArgumentParser()
parser.add_argument('--session',required=True,type=int)
args=parser.parse_args()
assert 2 <= args.session <= 99
suffix=f'{args.session:02d}'
with socket.socket() as probe:
    probe.settimeout(2)
    if probe.connect_ex(('127.0.0.1',7777)) == 0:
        raise RuntimeError('Preserve the already-running service; wait for normal exit')
state=pathlib.Path('/mnt/cross-system-volume/agentos-session-'+suffix)
state.mkdir()
unit='crossagent-agno-'+suffix
args=['systemd-run','--quiet','--unit='+unit,
      '-p','WorkingDirectory='+str(state),'-p','AllowedCPUs=0','-p','MemoryMax=512M','-p','MemorySwapMax=0',
      '-p','TasksMax=128','-p','NoNewPrivileges=yes','-p','ProtectHome=yes','-p','ProtectSystem=strict',
      '-p','ReadWritePaths='+str(state),'-p','CapabilityBoundingSet=',
      '-p','IPAddressDeny=any','-p','IPAddressAllow=localhost',
      '--setenv=AGNO_TELEMETRY=false','/usr/bin/python','-B','/opt/cross-system-assets/agentos-lifecycle.py']
result=subprocess.run(args,capture_output=True,text=True,timeout=20)
record={'start_exit_code':result.returncode,'start_stderr':result.stderr,'unit':unit}
healthy=False
if result.returncode==0:
    for attempt in range(120):
        try:
            with urllib.request.urlopen('http://127.0.0.1:7777/openapi.json',timeout=2) as response:
                schema=json.load(response)
            record['api_title']=schema.get('info',{}).get('title')
            record['workflow_routes']=[p for p in schema.get('paths',{}) if 'workflow' in p]
            healthy=True
            break
        except Exception as error:
            record['last_probe_error']=str(error)
            time.sleep(1)
record['healthy']=healthy
record['unit_properties']=subprocess.run(['systemctl','show',unit,'-p','ActiveState','-p','MainPID','-p','MemoryCurrent','-p','IPAddressDeny','-p','IPAddressAllow','-p','NoNewPrivileges','-p','ReadWritePaths'],capture_output=True,text=True,timeout=10).stdout
record['listener']=subprocess.run(['ss','-ltnp','sport = :7777'],capture_output=True,text=True,timeout=10).stdout
record['journal']=subprocess.run(['journalctl','-u',unit,'-n','25','--no-pager'],capture_output=True,text=True,timeout=10).stdout
print(json.dumps(record,indent=2))
raise SystemExit(0 if healthy else 1)
