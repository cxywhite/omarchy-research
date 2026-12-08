"""Paced input only to the verified fresh shell in the isolated Omarchy VM."""
import argparse
import pathlib
import subprocess
import time
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("label")
p.add_argument("command")
a=p.parse_args()
if not a.label.replace("-","").isalnum() or not a.command.isascii() or len(a.command)>2000:
    raise ValueError("Use a simple label and bounded ASCII command")
image=ROOT/"evidence"/(a.label+".png")
if image.exists():
    raise FileExistsError("Preserving existing screenshot; do not repeat command")
base=[r"D:\App\VirtualBox\VBoxManage.exe","controlvm","Omarchy-Resume-Comparison-20261204"]
def invoke(*args):
    subprocess.run(base+list(args),check=True,capture_output=True)
invoke("keyboardputstring"," ")
time.sleep(.2)
for start in range(0,len(a.command),10):
    invoke("keyboardputstring",a.command[start:start+10])
    time.sleep(.08)
invoke("keyboardputscancode","1c")
time.sleep(.06)
invoke("keyboardputscancode","9c")
time.sleep(1)
invoke("screenshotpng",str(image))
print(str(image))
