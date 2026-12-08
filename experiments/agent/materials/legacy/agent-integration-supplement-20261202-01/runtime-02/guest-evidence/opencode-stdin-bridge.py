#!/usr/bin/python3
import os,sys
assert len(sys.argv)==2
r,w=os.pipe()
payload=sys.argv[1].encode("utf-8")
assert len(payload)<4096
assert os.write(w,payload)==len(payload)
os.close(w);os.dup2(r,0);os.close(r)
exe='/var/tmp/omarchy-agent-supplement-20261202-02/portable/opencode/opencode'
os.execv(exe,[exe,"--pure","run","--format","json","--model","fixture/fixture-model","--title","Omarchy stdin fixture"])
