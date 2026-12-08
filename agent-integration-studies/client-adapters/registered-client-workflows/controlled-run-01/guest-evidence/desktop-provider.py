import sys,json,time,os,signal
from pathlib import Path
from mock_provider import MockProvider
root=Path(__file__).resolve().parent
running=True
def stop(*args):
    global running
    running=False
signal.signal(signal.SIGTERM,stop)
signal.signal(signal.SIGINT,stop)
with MockProvider() as provider:
    obj={"pid":os.getpid(),"url":provider.url}
    with (root/"provider-state.json").open("x") as f:json.dump(obj,f)
    seen=0
    with (root/"provider-events.jsonl").open("x") as audit:
        while running:
            if len(provider.events)>seen:
                for event in provider.events[seen:]:
                    audit.write(json.dumps(event)+"\n")
                seen=len(provider.events);audit.flush()
            time.sleep(0.2)
        audit.write(json.dumps({"action":"service_stopped"})+"\n")
        audit.flush()
