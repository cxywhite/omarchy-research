import pathlib,subprocess
paths=[line.split(" ",1)[1].strip() for line in subprocess.check_output(["pacman","-Ql","omarchy"],text=True).splitlines()]
count=0
for item in paths:
    p=pathlib.Path(item)
    if ("hypr" in item and p.suffix in [".lua",".conf"]) or p.suffix==".jsonc":
        if p.is_file() and p.stat().st_size<150000:
            text=p.read_text(errors="replace")
            if any(s in text for s in ["hl.dispatch","hl.dsp.workspace","setup.default.agent"]):
                print("REFERENCE_FILE",item)
                lines=text.splitlines()
                for i,line in enumerate(lines):
                    if any(s in line for s in ["workspace","hl.dispatch","setup.default.agent"]):
                        for j in range(max(0,i-1),min(len(lines),i+2)):print(str(j+1)+": "+lines[j])
                        count+=1
                        if count>=50:break
    if count>=50:break
for item in paths:
    if ".jsonc" in item and "menu" in item:print("MENU_JSONC_PATH",item)
