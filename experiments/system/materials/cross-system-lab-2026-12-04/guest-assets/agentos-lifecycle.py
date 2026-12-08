"""Actual Agno AgentOS, localhost only, graceful finite lab lifetime."""
import os
import pathlib
import runpy
import sys
import threading
import time

sys.path.insert(0,'/opt/cross-system-assets/agno-py314')
os.environ['AGNO_TELEMETRY']='false'
import uvicorn

state=pathlib.Path.cwd()
assert state.name.startswith('agentos-session-') and str(state).startswith('/mnt/cross-system-volume/')
namespace=runpy.run_path('/opt/cross-system-assets/agno-server.py',run_name='lab_agentos')
server=uvicorn.Server(uvicorn.Config(namespace['app'],host='127.0.0.1',port=7777,log_level='warning'))
def finish_when_requested():
    deadline=time.monotonic()+600
    while time.monotonic()<deadline and not (state/'finish.signal').exists():
        time.sleep(1)
    server.should_exit=True
threading.Thread(target=finish_when_requested,daemon=True).start()
server.run()
print('AgentOS lab server exited gracefully.',flush=True)
