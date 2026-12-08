"""Read host capacity over a bounded 30-second window; preserve every sample."""
import argparse, ctypes, datetime, json, pathlib, time

class Memory(ctypes.Structure):
    _fields_ = [('length', ctypes.c_ulong), ('load_percent', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ['physical_total','physical_available','page_total','page_available','virtual_total','virtual_available','extended_available']]

def sample():
    idle, kernel, user = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
    assert ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user))
    m=Memory();m.length=ctypes.sizeof(m)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {'monotonic':time.monotonic(),'idle_ticks':idle.value,'total_ticks':kernel.value+user.value,'available_bytes':m.physical_available,'total_bytes':m.physical_total}

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args()
    assert a.label.replace('-','').isalnum()
    path=pathlib.Path(__file__).resolve().parents[1]/'evidence'/(a.label+'.json')
    assert not path.exists()
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    samples=[sample()]
    for _ in range(30):
        time.sleep(1);samples.append(sample())
    first,last=samples[0],samples[-1]
    busy=1-(last['idle_ticks']-first['idle_ticks'])/(last['total_ticks']-first['total_ticks'])
    minimum=min(s['available_bytes'] for s in samples)
    result={'started_utc':started,'samples':samples,'average_cpu_percent':busy*100,'minimum_available_gib':minimum/2**30,'passed':busy<=.1 and minimum>=4*2**30}
    with path.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    assert json.loads(path.read_text(encoding='utf-8'))==result
    print(json.dumps({k:v for k,v in result.items() if k!='samples'}))
