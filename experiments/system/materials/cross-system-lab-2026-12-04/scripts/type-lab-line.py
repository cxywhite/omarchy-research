"""Type a verified ASCII line with paced atomic scancodes; never execute it."""
import argparse
import pathlib
import subprocess
import time
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("label")
p.add_argument("line")
a=p.parse_args()
if not a.label.replace("-","").isalnum() or len(a.line)>1000:
    raise ValueError("Invalid bounded input")
target=ROOT/"evidence"/(a.label+".png")
if target.exists():
    raise FileExistsError("Preserving previous input verification")
keys={}
for text,start in (("1234567890",0x02),("qwertyuiop",0x10),("asdfghjkl",0x1e),("zxcvbnm",0x2c)):
    for index,char in enumerate(text):
        keys[char]=(start+index,False)
        if char.isalpha(): keys[char.upper()]=(start+index,True)
for low,high,scan in (("-","_",0x0c),("=","+",0x0d),("[","{",0x1a),("]","}",0x1b),(";",":",0x27),("'",'"',0x28),("`","~",0x29),("\\","|",0x2b),(",","<",0x33),(".",">",0x34),("/","?",0x35)):
    keys[low]=(scan,False); keys[high]=(scan,True)
for char,scan in zip("!@#$%^&*()",range(0x02,0x0c)):
    keys[char]=(scan,True)
keys[" "]=(0x39,False)
if any(char not in keys for char in a.line):
    raise ValueError("Unsupported character")
base=[r"D:\App\VirtualBox\VBoxManage.exe","controlvm","Omarchy-Resume-Comparison-20261204"]
def send(scans):
    subprocess.run(base+["keyboardputscancode"]+[f"{scan:02x}" for scan in scans],check=True,capture_output=True)
send([0x9d,0xb8,0xaa,0xb6,0xe0,0x9d,0xe0,0xb8,0xe0,0xdb])
send([0x1d,0x2e,0xae,0x9d])
time.sleep(.4)
for index,char in enumerate(a.line):
    scan,shift=keys[char]
    send(([0x2a] if shift else [])+[scan,scan|0x80]+([0xaa] if shift else []))
    time.sleep(.08)
    if (index+1)%40==0: print(f"Typed {index+1} characters",flush=True)
time.sleep(.4)
subprocess.run(base+["screenshotpng",str(target)],check=True,capture_output=True)
print("Line staged without Enter: "+str(target),flush=True)
