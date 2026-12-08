"""Read retained AgentOS fixtures, then request the lab service's normal exit."""
import json
import pathlib
import re
import sqlite3
import subprocess
import time

def run(args):
    result=subprocess.run(args,capture_output=True,text=True,timeout=15)
    return {'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr}

record={'before':run(['systemctl','show','crossagent-agno-02','-p','ActiveState','-p','MainPID','-p','MemoryCurrent','-p','CPUUsageNSec','-p','AllowedCPUs','-p','MemoryMax','-p','MemorySwapMax'])}
assert 'ActiveState=active' in record['before']['stdout']
assert 'MainPID=5839' in record['before']['stdout']
record['databases']=[]
for suffix in ['01','02']:
    state=pathlib.Path('/mnt/cross-system-volume/agentos-session-'+suffix)
    db=state/'runs.db'
    item={'session':suffix,'database_exists':db.is_file()}
    if db.is_file():
        with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as conn:
            item['integrity']=conn.execute('PRAGMA quick_check').fetchone()[0]
            item['tables']={}
            for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                assert re.fullmatch(r'[A-Za-z0-9_]+',name)
                item['tables'][name]={'rows':conn.execute('SELECT COUNT(*) FROM "'+name+'"').fetchone()[0],
                                     'columns':[r[1] for r in conn.execute('PRAGMA table_info("'+name+'")')]}
    record['databases'].append(item)
finish=pathlib.Path('/mnt/cross-system-volume/agentos-session-02/finish.signal')
with finish.open('x') as output:
    output.write('Requested normal completion after comparative benchmarks.\n')
for _ in range(30):
    after=run(['systemctl','show','crossagent-agno-02','-p','ActiveState','-p','MainPID','-p','ExecMainStatus'])
    if 'ActiveState=inactive' in after['stdout']:
        break
    time.sleep(1)
record['after']=after
record['listener_after']=run(['ss','-ltn','sport = :7777'])
record['journal']=run(['journalctl','-u','crossagent-agno-02','-n','10','--no-pager'])
print(json.dumps(record,indent=2))
assert 'ActiveState=inactive' in after['stdout'] and 'MainPID=0' in after['stdout']
assert '127.0.0.1:7777' not in record['listener_after']['stdout']
