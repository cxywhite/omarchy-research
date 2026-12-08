import sys
sys.path.insert(0,'/var/tmp/omarchy-agent-supplement-20261202-02')
from agent_setup_v2 import *
p,env=case('clock-host-calibration')
unit='omarchy-lab-r02-clock-calibration'
pre=run('clock-calibration-preflight',['systemctl','--user','show',unit+'.scope','-p','LoadState'],env,p/'work');assert 'LoadState=not-found' in pre['stdout']
start={'monotonic':time.monotonic(),'time':time.time()}
r=run('clock-calibration-quota',['systemd-run','--user','--scope','--unit='+unit,'-p','CPUQuota=50%','-p','MemoryMax=128M','-p','TasksMax=16','/usr/bin/python3','-B',str(ROOT/'cpu-clock-probe.py')],env,p/'work',timeout=35)
end={'monotonic':time.monotonic(),'time':time.time()}
item={'start':start,'end':end,'elapsed_guest':end['monotonic']-start['monotonic'],'probe':json.loads(r['stdout'].strip().splitlines()[-1]),'clocksource':pathlib.Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip(),'available_clocksource':pathlib.Path('/sys/devices/system/clocksource/clocksource0/available_clocksource').read_text().strip()}
write(ROOT/'evidence/clock-calibration-result.json',json.dumps(item,indent=2));print('CLOCK_CALIBRATION_RESULT',json.dumps(item))
source=(ROOT/'os-sources/omarchy-update').read_text();startline=source.index('  omarchy-update-stay-awake start');package=source.index('  omarchy-update-system-pkgs');stop=source.index('  omarchy-update-stay-awake stop',package)
item={'start_offset':startline,'system_packages_offset':package,'normal_stop_offset':stop,'covers_packages':startline<package<stop,'earlier_stop_occurrence_is_cleanup_handler':source.index('  omarchy-update-stay-awake stop')<source.index('if [[ ${1:-} == "-y" ]]')}
write(ROOT/'evidence/update-chain-source-check-corrected.json',json.dumps(item,indent=2));print('UPDATE_SOURCE_CHECK_CORRECTED',json.dumps(item))
