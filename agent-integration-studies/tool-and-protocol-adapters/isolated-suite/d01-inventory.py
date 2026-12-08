import pathlib,subprocess,json,hashlib,os
R=pathlib.Path('/var/tmp/omarchy-agent-supplement-20261202-02')
print('NEW_ROOT_EXISTS',R.exists())
for args in [['/usr/bin/pacman','-Q','omarchy'],['/usr/bin/df','-h','/var/tmp'],['/usr/bin/findmnt','-T','/var/tmp']]:
 q=subprocess.run(args,capture_output=True,text=True,timeout=10);print('$',args,'\nSTDOUT',q.stdout,'STDERR',q.stderr,'EXIT',q.returncode)
for name in ['omarchy-agent','omarchy-default-agent','omarchy-agent-prompt','omarchy-agent-crash','omarchy-launch-tui']:
 p=pathlib.Path('/usr/bin')/name;print('SYSTEM_HASH',name,hashlib.sha256(p.read_bytes()).hexdigest())
print('SAFE_SESSION_ENV',json.dumps({k:os.environ[k] for k in ['WAYLAND_DISPLAY','XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS','HYPRLAND_INSTANCE_SIGNATURE','DISPLAY','TERM','OMARCHY_PATH'] if k in os.environ}))
