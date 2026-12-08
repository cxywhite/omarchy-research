import pathlib,sys,json,subprocess
R=pathlib.Path('/tmp/omarchy-agent-onboarding-20261202-01')
sys.path.insert(0,str(R))
from desktop_test import context
from lab import run,write
p,e,s=context('cline')
r=run('visual-current-clients',['hyprctl','clients','-j'],e,p/'work')
windows=json.loads(r['stdout'])
for w in windows:
 if w['address'] not in s['baseline_addresses']:
  f=pathlib.Path('/proc')/str(w['pid'])/'cmdline'
  cmd=f.read_bytes().replace(b'\0',b' ').decode(errors='replace') if f.exists() else ''
  print('NEW_WINDOW_IDENTITY',json.dumps({'address':w['address'],'pid':w['pid'],'class':w['class'],'workspace':w['workspace']['id'],'own_fixture':str(R) in cmd,'program':cmd.split(' ')[0]}))
a=json.loads((p/'desktop-launch.json').read_text())['windows'][0]['address']
run('focus-cline-specific',['hyprctl','eval','hl.dispatch(hl.dsp.focus({window="address:'+a+'"}))'],e,p/'work')
run('focus-cline-verification',['hyprctl','activewindow','-j'],e,p/'work')
