from pathlib import Path
import argparse,json,shlex,sys
sys.stdout.reconfigure(encoding="utf-8")
root=Path(__file__).resolve().parent.parent/"guest-evidence/evidence"
parser=argparse.ArgumentParser(description="Read saved experimental command output without rerunning it.")
parser.add_argument("name",nargs="?")
parser.add_argument("--list",action="store_true")
args=parser.parse_args()
if args.list:
    for path in sorted(root.glob("*.json")):
        value=json.loads(path.read_text(encoding="utf-8"))
        if isinstance(value,dict) and isinstance(value.get("command"),list):print(path.name)
else:
    if not args.name or Path(args.name).name!=args.name:parser.error("Provide an evidence JSON filename.")
    value=json.loads((root/args.name).read_text(encoding="utf-8"))
    if not isinstance(value,dict) or "command" not in value:parser.error("This file is a summary; choose a command record.")
    print("$ "+shlex.join(str(x) for x in value["command"]))
    print("CWD: "+value.get("cwd",""))
    print("STDOUT:\n"+value.get("stdout",""))
    print("STDERR:\n"+value.get("stderr",""))
    print("EXIT_CODE: "+str(value.get("exit_code")))
    print("SECONDS: "+str(value.get("elapsed_seconds")))
