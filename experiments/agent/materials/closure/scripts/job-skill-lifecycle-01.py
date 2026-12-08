from pathlib import Path
import base64, hashlib, json, os, subprocess

SCRIPT_B64="IyEvYmluL2Jhc2gNCg0KIyBvbWFyY2h5OnN1bW1hcnk9TGluayBPbWFyY2h5J3MgYWdlbnQgc2tpbGxzIGludG8gZXZlcnkgYWdlbnQgaGFybmVzcw0KIyBvbWFyY2h5OmFyZ3M9W29tYXJjaHktcm9vdF0NCiMgb21hcmNoeTpoaWRkZW49dHJ1ZQ0KDQojIEVhY2ggaGFybmVzcyByZWFkcyBza2lsbHMgZnJvbSBhIGRpcmVjdG9yeSBvZiBpdHMgb3duLCBzbyBldmVyeSBza2lsbA0KIyBPbWFyY2h5IHNoaXBzIGlzIGxpbmtlZCBpbnRvIGVhY2ggb2YgdGhlbSwgZnJvbSBvbmUgT21hcmNoeSB0cmVlOiB0aGUNCiMgcGFja2FnZSwgb3IgdGhlIGNoZWNrb3V0IGBvbWFyY2h5IGRldiBsaW5rYCBwb2ludHMgYXQsIHNvIGFnZW50cyByZWFkIHRoZQ0KIyBza2lsbHMgb2YgdGhlIGNvZGUgdGhleSBydW4uIEEgbGluayBpbnRvIGFub3RoZXIgT21hcmNoeSB0cmVlIGlzIG1vdmVkIHRvDQojIHRoaXMgb25lLCBvciByZW1vdmVkIHdoZW4gdGhpcyB0cmVlIGhhcyBubyBzdWNoIHNraWxsLiBMaW5rcyB0byBza2lsbHMgZnJvbQ0KIyBhbnl3aGVyZSBlbHNlIGFyZSB0aGUgdXNlcidzLCBhbmQgc3RheS4NCg0Kc2V0IC1ldW8gcGlwZWZhaWwNCg0Kcm9vdD0kezE6LSRPTUFSQ0hZX1BBVEh9DQpza2lsbHM9IiRyb290L2RlZmF1bHQvYWdlbnRzL3NraWxscyINCmlmIFtbICEgLWQgJHNraWxscyBdXTsgdGhlbg0KICBlY2hvICJObyBhZ2VudCBza2lsbHMgaW4gJHJvb3QiID4mMg0KICBleGl0IDENCmZpDQoNCmRpcnM9KH4vLmFnZW50cy9za2lsbHMgfi8uY2xhdWRlL3NraWxscyB+Ly5jb2RleC9za2lsbHMgfi8ucGkvYWdlbnQvc2tpbGxzIH4vLmdlbWluaS9jb25maWcvc2tpbGxzIH4vLmhlcm1lcy9za2lsbHMpDQpmb3IgcHJvZmlsZSBpbiB+Ly5oZXJtZXMvcHJvZmlsZXMvKi87IGRvDQogIFtbIC1kICRwcm9maWxlIF1dICYmIGRpcnMrPSgiJHtwcm9maWxlJS99L3NraWxscyIpDQpkb25lDQoNCmZvciBkaXIgaW4gIiR7ZGlyc1tAXX0iOyBkbw0KICBta2RpciAtcCAiJGRpciINCiAgZm9yIGxpbmsgaW4gIiRkaXIiLyo7IGRvDQogICAgW1sgLUwgJGxpbmsgXV0gfHwgY29udGludWUNCiAgICB0YXJnZXQ9JChyZWFkbGluayAiJGxpbmsiKQ0KICAgIGlmIFtbICR0YXJnZXQgPT0gKi9kZWZhdWx0L2FnZW50cy9za2lsbHMvKiAmJiAhIC1kICRza2lsbHMvJHtsaW5rIyMqL30gXV07IHRoZW4NCiAgICAgIHJtICIkbGluayINCiAgICBmaQ0KICBkb25lDQogIHBlbmRpbmc9KCkNCiAgZm9yIHNraWxsIGluICIkc2tpbGxzIi8qLzsgZG8NCiAgICBza2lsbD0ke3NraWxsJS99DQogICAgbGluaz0iJGRpci8ke3NraWxsIyMqL30iDQogICAgIyBBIGZvbGRlciBvciBhIGxpbmsgb2YgdGhlIHVzZXIncyBvd24gYnkgdGhlIHNhbWUgbmFtZSB3aW5zLg0KICAgIGlmIFtbIC1lICRsaW5rIHx8IC1MICRsaW5rIF1dICYmICEgW1sgLUwgJGxpbmsgJiYgJChyZWFkbGluayAiJGxpbmsiKSA9PSAqL2RlZmF1bHQvYWdlbnRzL3NraWxscy8qIF1dOyB0aGVuDQogICAgICBjb250aW51ZQ0KICAgIGZpDQogICAgcGVuZGluZys9KCIkc2tpbGwiKQ0KICBkb25lDQogIGlmICgoICR7I3BlbmRpbmdbQF19ID4gMCApKTsgdGhlbg0KICAgIGxuIC1zZm4gLXQgIiRkaXIiIC0tICIke3BlbmRpbmdbQF19Ig0KICBmaQ0KZG9uZQ0K"
base=Path.home()/".local/state/omarchy/experiments/agent-closure-2026-12-08/skill-lifecycle-01"
base.mkdir(parents=True,exist_ok=False)
home=base/"home"
package_v1=base/"package-v1"
package_v2=base/"package-v2"
dev_tree=base/"dev-tree"
script=base/"omarchy-agent-skills-link"
bin_dir=base/"guard-bin"
for p in (home,package_v1,package_v2,dev_tree,bin_dir): p.mkdir(parents=True,exist_ok=False)
script.write_bytes(base64.b64decode(SCRIPT_B64)); script.chmod(0o755)
# Guard against any unexpected stale-link deletion path.
rm_guard=bin_dir/"rm"
rm_guard.write_text('#!/bin/bash\nprintf "DELETE_BLOCKED %s\\n" "$*" >&2\nexit 91\n',encoding='utf-8'); rm_guard.chmod(0o755)

def skill(root,name,marker):
    d=root/"default/agents/skills"/name
    d.mkdir(parents=True)
    (d/"SKILL.md").write_text(marker+"\n",encoding="utf-8")

def prepare(root,label,names):
    for name in names: skill(root,name,f"{label}:{name}")

prepare(package_v1,"package-v1",["alpha","stable"])
prepare(package_v2,"package-v2",["alpha","stable","beta"])
prepare(dev_tree,"dev-tree",["alpha","stable","beta"])
# Existing Hermes profile is included; a user-owned same-name directory and an external link must win.
(home/".hermes/profiles/work").mkdir(parents=True)
user_alpha=home/".codex/skills/alpha"
user_alpha.mkdir(parents=True)
(user_alpha/"USER_MARKER.txt").write_text("keep-user-alpha\n",encoding="utf-8")
external_target=base/"external-skill"
external_target.mkdir()
(external_target/"SKILL.md").write_text("external\n",encoding="utf-8")
(home/".claude/skills").mkdir(parents=True)
(home/".claude/skills/external").symlink_to(external_target,target_is_directory=True)

env={**os.environ,"HOME":str(home),"PATH":str(bin_dir)+os.pathsep+os.environ.get("PATH","")}
clients=[
    ".agents/skills",".claude/skills",".codex/skills",".pi/agent/skills",
    ".gemini/config/skills",".hermes/skills",".hermes/profiles/work/skills"
]

def snapshot(label):
    rows=[]
    for rel in clients:
        d=home/rel
        entries=[]
        if d.is_dir():
            for p in sorted(d.iterdir(),key=lambda x:x.name):
                if p.is_symlink(): entries.append({"name":p.name,"kind":"symlink","target":os.readlink(p)})
                elif p.is_dir(): entries.append({"name":p.name,"kind":"directory","marker":(p/"USER_MARKER.txt").read_text().strip() if (p/"USER_MARKER.txt").is_file() else ""})
                else: entries.append({"name":p.name,"kind":"file"})
        rows.append({"client":rel,"entries":entries})
    return {"label":label,"clients":rows}

def run_stage(label,root):
    p=subprocess.run(["bash",str(script),str(root)],env=env,text=True,capture_output=True,timeout=30)
    snap=snapshot(label)
    snap.update({"returncode":p.returncode,"stdout":p.stdout,"stderr":p.stderr,"root":str(root)})
    if p.returncode!=0: raise RuntimeError(f"{label} failed: {p.stderr}")
    if "DELETE_BLOCKED" in p.stderr: raise RuntimeError(f"{label} reached deletion guard")
    return snap

stages=[]
stages.append(run_stage("initial-package-v1",package_v1))
stages.append(run_stage("upgrade-package-v2-add-beta",package_v2))
stages.append(run_stage("switch-to-dev-tree",dev_tree))
stages.append(run_stage("switch-back-to-package-v2",package_v2))

def entry(stage,client,name):
    row=next(x for x in stage["clients"] if x["client"]==client)
    return next((x for x in row["entries"] if x["name"]==name),None)

checks={}
checks["initial_links_all_supported_clients"] = all(entry(stages[0],c,"stable") and entry(stages[0],c,"stable")["kind"]=="symlink" for c in clients)
checks["new_beta_discovered_without_script_change"] = all(entry(stages[1],c,"beta") and entry(stages[1],c,"beta")["kind"]=="symlink" for c in clients)
checks["dev_switch_retargets_alpha"] = all((entry(stages[2],c,"alpha") or {}).get("target","").startswith(str(dev_tree)) for c in clients if c!=".codex/skills")
checks["package_switch_back_retargets_alpha"] = all((entry(stages[3],c,"alpha") or {}).get("target","").startswith(str(package_v2)) for c in clients if c!=".codex/skills")
checks["user_same_name_directory_preserved"] = all((entry(s,".codex/skills","alpha") or {}).get("kind")=="directory" and (entry(s,".codex/skills","alpha") or {}).get("marker")=="keep-user-alpha" for s in stages)
checks["external_skill_link_preserved"] = all((entry(s,".claude/skills","external") or {}).get("target")==str(external_target) for s in stages)
checks["no_deletion_branch_reached"] = all("DELETE_BLOCKED" not in s["stderr"] for s in stages)
checks["all_checks_pass"] = all(checks.values())
record={
  "case":"skill-lifecycle-01",
  "source_sha256":hashlib.sha256(script.read_bytes()).hexdigest(),
  "isolated_home":str(home),
  "stages":stages,
  "checks":checks
}
text=json.dumps(record,ensure_ascii=False,indent=2)
(base/"result.json").write_text(text,encoding="utf-8")
upload_file("skill-lifecycle-01","result.json",text)
print(text)
if not checks["all_checks_pass"]: raise RuntimeError("one or more lifecycle checks failed")