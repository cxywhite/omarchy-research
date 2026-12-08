"""Read installed graphics capabilities and an existing session without changing it."""
import ctypes,ctypes.util,json,os,pathlib,shutil,subprocess
def run(cmd):
 try:
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=20);return {'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
 except Exception as e:return {'error':repr(e)}
result={'executables':{x:shutil.which(x) for x in ['hyprctl','glxinfo','eglinfo','glmark2','vulkaninfo']},'packages':run(['pacman','-Q','mesa','hyprland','vulkan-swrast','libglvnd']),'shared_mount':run(['findmnt','/opt/cross-system-assets']),'shared_assets':pathlib.Path('/opt/cross-system-assets/community-cpu-model-2026-12-04/qwen2.5-0.5b-instruct-q4-k-m.gguf').is_file(),'dri_devices':[p.name for p in pathlib.Path('/dev/dri').glob('*')] if pathlib.Path('/dev/dri').exists() else [],'sessions':run(['loginctl','list-sessions','--no-legend'])}
result['egl_library']=ctypes.util.find_library('EGL');result['gl_library']=ctypes.util.find_library('GL')
if shutil.which('hyprctl'):
 for name,args in [('instances',['instances','-j']),('systeminfo',['systeminfo']),('monitors',['monitors','-j'])]:
  result[name]=run(['sudo','-n','-u','wt','env','XDG_RUNTIME_DIR=/run/user/1000','hyprctl']+args)
print(json.dumps(result))
