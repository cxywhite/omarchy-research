"""Inspect and exercise the actual local AgentOS HTTP service; no model API."""
import argparse
import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from workload import execute

BASE='http://127.0.0.1:7777'
def request(path,data=None):
    headers={}
    if data is not None:
        data=urllib.parse.urlencode(data).encode()
        headers['Content-Type']='application/x-www-form-urlencoded'
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE+path,data=data,headers=headers),timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError({'status':error.code,'body':error.read().decode('utf8','replace')}) from error

p=argparse.ArgumentParser()
p.add_argument('mode',choices=['schema','run'])
p.add_argument('--state',default='/mnt/cross-system-volume/agentos-session-01')
a=p.parse_args()
state=pathlib.Path(a.state)
assert state.is_dir() and str(state).startswith('/mnt/cross-system-volume/agentos-session-')
os.chdir(state)
os.sched_setaffinity(0,{0})
schema=request('/openapi.json')
paths={k:v for k,v in schema.get('paths',{}).items() if 'workflow' in k or k in ['/health','/config']}
if a.mode=='schema':
    print(json.dumps({'paths':paths,'schemas':{k:v for k,v in schema.get('components',{}).get('schemas',{}).items() if 'workflow' in k.lower() or k.startswith('Body_') and 'run' in k.lower()}},indent=2))
else:
    records=[]
    for kind,job in [('cpu',{'kind':'cpu','iterations':250000}),('memory',{'kind':'memory','mib':16}),('file',{'kind':'file'}),('inspect',{'kind':'inspect'})]:
        for index in range(4):
            start=time.perf_counter()
            direct=execute(job)
            direct_wall=time.perf_counter()-start
            start=time.perf_counter()
            served=request('/workflows/bounded-system-task/runs',{'message':json.dumps(job),'stream':'false','session_id':'comparison-'+kind+'-'+str(index),'user_id':'lab-test'})
            elapsed=time.perf_counter()-start
            records.append({'kind':kind,'index':index,'warmup':index==0,'direct':direct,'direct_call_wall_s':direct_wall,'http_wall_s':elapsed,'served':served})
    print(json.dumps({'python':sys.version,'workload_sha256':hashlib.sha256(pathlib.Path('/opt/cross-system-assets/workload.py').read_bytes()).hexdigest(),'records':records},separators=(',',':')))
