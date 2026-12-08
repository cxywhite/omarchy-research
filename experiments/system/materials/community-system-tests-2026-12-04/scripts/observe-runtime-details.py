"""Read exact installed package source, scheduler configuration and renderer."""
import ctypes,ctypes.util,gzip,hashlib,json,os,pathlib,shutil,subprocess
def read(p):
 try:return pathlib.Path(p).read_text()
 except OSError as e:return str(e)
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=20);return {'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
result={'kernel':os.uname().release,'clock_ticks':os.sysconf('SC_CLK_TCK'),'page_size':os.sysconf('SC_PAGE_SIZE'),'clocksource':read('/sys/devices/system/clocksource/clocksource0/current_clocksource'),'bore':read('/proc/sys/kernel/sched_bore'),'preempt':read('/sys/kernel/debug/sched/preempt'),'packages':run(['pacman','-Q','omarchy','systemd','mesa','hyprland','libglvnd']),'graphics':{},'installed_diagnose':[]}
if pathlib.Path('/proc/config.gz').exists():
 config=gzip.decompress(pathlib.Path('/proc/config.gz').read_bytes()).decode();result['kernel_config']=[l for l in config.splitlines() if any(x in l for x in ['CONFIG_HZ','CONFIG_PREEMPT','CONFIG_NO_HZ','CONFIG_SCHED_BORE','CONFIG_X86_TSC','CONFIG_KVM_GUEST','CONFIG_HYPERV'])]
listing=run(['pacman','-Ql','omarchy'])
if listing['exit_code']==0:
 for line in listing['stdout'].splitlines():
  parts=line.split(maxsplit=1)
  if len(parts)==2 and parts[1].endswith('/omarchy-diagnose-crash/SKILL.md'):
   p=pathlib.Path(parts[1]);data=p.read_bytes();result['installed_diagnose'].append({'path':str(p),'sha256':hashlib.sha256(data).hexdigest(),'source':data.decode()})
if shutil.which('hyprctl'):
 prefix=['sudo','-n','-u','wt','env','XDG_RUNTIME_DIR=/run/user/1000'];instances=run(prefix+['hyprctl','instances','-j']);result['graphics']['instances']=instances
 if instances['exit_code']==0:
  for inst in json.loads(instances['stdout']):
   for what in ['systeminfo','monitors']:
    result['graphics'][what]=run(prefix+['HYPRLAND_INSTANCE_SIGNATURE='+inst['instance'],'hyprctl',what]+(['-j'] if what=='monitors' else []))
os.environ['MESA_SHADER_CACHE_DISABLE']='true'
try:
 library=ctypes.util.find_library('EGL');assert library,'No installed EGL library'
 egl=ctypes.CDLL(library);void=ctypes.c_void_p;integer=ctypes.c_int
 egl.eglGetPlatformDisplay.argtypes=[ctypes.c_uint,void,ctypes.POINTER(integer)];egl.eglGetPlatformDisplay.restype=void
 egl.eglInitialize.argtypes=[void,ctypes.POINTER(integer),ctypes.POINTER(integer)];egl.eglInitialize.restype=ctypes.c_uint
 display=egl.eglGetPlatformDisplay(0x31DD,None,None);major=integer();minor=integer();assert egl.eglInitialize(display,ctypes.byref(major),ctypes.byref(minor))
 egl.eglQueryString.argtypes=[void,integer];egl.eglQueryString.restype=ctypes.c_char_p
 egl.eglBindAPI.argtypes=[ctypes.c_uint];assert egl.eglBindAPI(0x30A2)
 egl.eglChooseConfig.argtypes=[void,ctypes.POINTER(integer),ctypes.POINTER(void),integer,ctypes.POINTER(integer)]
 attrs=(integer*5)(0x3033,1,0x3040,8,0x3038);config=void();count=integer();assert egl.eglChooseConfig(display,attrs,ctypes.byref(config),1,ctypes.byref(count)) and count.value
 egl.eglCreateContext.argtypes=[void,void,void,ctypes.POINTER(integer)];egl.eglCreateContext.restype=void
 context=egl.eglCreateContext(display,config,None,(integer*1)(0x3038));assert context
 egl.eglCreatePbufferSurface.argtypes=[void,void,ctypes.POINTER(integer)];egl.eglCreatePbufferSurface.restype=void
 surface=egl.eglCreatePbufferSurface(display,config,(integer*5)(0x3057,1,0x3056,1,0x3038));assert surface
 egl.eglMakeCurrent.argtypes=[void,void,void,void];assert egl.eglMakeCurrent(display,surface,surface,context)
 gl=ctypes.CDLL(ctypes.util.find_library('GL'));gl.glGetString.argtypes=[ctypes.c_uint];gl.glGetString.restype=ctypes.c_char_p
 result['graphics']['surfaceless_probe']={'egl_version':f'{major.value}.{minor.value}','egl_vendor':egl.eglQueryString(display,0x3053).decode(),'gl_vendor':gl.glGetString(0x1F00).decode(),'gl_renderer':gl.glGetString(0x1F01).decode(),'gl_version':gl.glGetString(0x1F02).decode()}
except Exception as e:result['graphics']['surfaceless_probe']={'error':repr(e)}
print(json.dumps(result))
