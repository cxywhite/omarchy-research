from pathlib import Path
import base64, hashlib, json, os, subprocess

SCRIPT_B64="IyEvYmluL2Jhc2gKCiMgb21hcmNoeTpzdW1tYXJ5PUxpbmsgT21hcmNoeSdzIGFnZW50IHNraWxscyBpbnRvIGV2ZXJ5IGFnZW50IGhhcm5lc3MKIyBvbWFyY2h5OmFyZ3M9W29tYXJjaHktcm9vdF0KIyBvbWFyY2h5OmhpZGRlbj10cnVlCgojIEVhY2ggaGFybmVzcyByZWFkcyBza2lsbHMgZnJvbSBhIGRpcmVjdG9yeSBvZiBpdHMgb3duLCBzbyBldmVyeSBza2lsbAojIE9tYXJjaHkgc2hpcHMgaXMgbGlua2VkIGludG8gZWFjaCBvZiB0aGVtLCBmcm9tIG9uZSBPbWFyY2h5IHRyZWU6IHRoZQojIHBhY2thZ2UsIG9yIHRoZSBjaGVja291dCBgb21hcmNoeSBkZXYgbGlua2AgcG9pbnRzIGF0LCBzbyBhZ2VudHMgcmVhZCB0aGUKIyBza2lsbHMgb2YgdGhlIGNvZGUgdGhleSBydW4uIEEgbGluayBpbnRvIGFub3RoZXIgT21hcmNoeSB0cmVlIGlzIG1vdmVkIHRvCiMgdGhpcyBvbmUsIG9yIHJlbW92ZWQgd2hlbiB0aGlzIHRyZWUgaGFzIG5vIHN1Y2ggc2tpbGwuIExpbmtzIHRvIHNraWxscyBmcm9tCiMgYW55d2hlcmUgZWxzZSBhcmUgdGhlIHVzZXIncywgYW5kIHN0YXkuCgpzZXQgLWV1byBwaXBlZmFpbAoKcm9vdD0kezE6LSRPTUFSQ0hZX1BBVEh9CnNraWxscz0iJHJvb3QvZGVmYXVsdC9hZ2VudHMvc2tpbGxzIgppZiBbWyAhIC1kICRza2lsbHMgXV07IHRoZW4KICBlY2hvICJObyBhZ2VudCBza2lsbHMgaW4gJHJvb3QiID4mMgogIGV4aXQgMQpmaQoKZGlycz0ofi8uYWdlbnRzL3NraWxscyB+Ly5jbGF1ZGUvc2tpbGxzIH4vLmNvZGV4L3NraWxscyB+Ly5waS9hZ2VudC9za2lsbHMgfi8uZ2VtaW5pL2NvbmZpZy9za2lsbHMgfi8uaGVybWVzL3NraWxscykKZm9yIHByb2ZpbGUgaW4gfi8uaGVybWVzL3Byb2ZpbGVzLyovOyBkbwogIFtbIC1kICRwcm9maWxlIF1dICYmIGRpcnMrPSgiJHtwcm9maWxlJS99L3NraWxscyIpCmRvbmUKCmZvciBkaXIgaW4gIiR7ZGlyc1tAXX0iOyBkbwogIG1rZGlyIC1wICIkZGlyIgogIGZvciBsaW5rIGluICIkZGlyIi8qOyBkbwogICAgW1sgLUwgJGxpbmsgXV0gfHwgY29udGludWUKICAgIHRhcmdldD0kKHJlYWRsaW5rICIkbGluayIpCiAgICBpZiBbWyAkdGFyZ2V0ID09ICovZGVmYXVsdC9hZ2VudHMvc2tpbGxzLyogJiYgISAtZCAkc2tpbGxzLyR7bGluayMjKi99IF1dOyB0aGVuCiAgICAgIHJtICIkbGluayIKICAgIGZpCiAgZG9uZQogIHBlbmRpbmc9KCkKICBmb3Igc2tpbGwgaW4gIiRza2lsbHMiLyovOyBkbwogICAgc2tpbGw9JHtza2lsbCUvfQogICAgbGluaz0iJGRpci8ke3NraWxsIyMqL30iCiAgICAjIEEgZm9sZGVyIG9yIGEgbGluayBvZiB0aGUgdXNlcidzIG93biBieSB0aGUgc2FtZSBuYW1lIHdpbnMuCiAgICBpZiBbWyAtZSAkbGluayB8fCAtTCAkbGluayBdXSAmJiAhIFtbIC1MICRsaW5rICYmICQocmVhZGxpbmsgIiRsaW5rIikgPT0gKi9kZWZhdWx0L2FnZW50cy9za2lsbHMvKiBdXTsgdGhlbgogICAgICBjb250aW51ZQogICAgZmkKICAgIHBlbmRpbmcrPSgiJHNraWxsIikKICBkb25lCiAgaWYgKCggJHsjcGVuZGluZ1tAXX0gPiAwICkpOyB0aGVuCiAgICBsbiAtc2ZuIC10ICIkZGlyIiAtLSAiJHtwZW5kaW5nW0BdfSIKICBmaQpkb25lCg=="
ORIGINAL_SHA256="53a1259f7337a8de889375a7fac820a331e6b6d225bde7b00677dd780bce188f"
NORMALIZED_SHA256="cdaeba2e692f4c13a6128a41da239d1f381216b4966ef1dfe9e2ed49f2c67d5d"
base=Path.home()/".local/state/omarchy/experiments/agent-closure-2026-12-08/skill-lifecycle-02"
base.mkdir(parents=True,exist_ok=False)
home=base/"home"
package_v1=base/"package-v1"
package_v2=base/"package-v2"
dev_tree=base/"dev-tree"
script=base/"omarchy-agent-skills-link"
bin_dir=base/"guard-bin"
for p in (home,package_v1,package_v2,dev_tree,bin_dir): p.mkdir(parents=True,exist_ok=False)
script.write_bytes(base64.b64decode(SCRIPT_B64)); script.chmod(0o755)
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
checks["normalized_source_hash_matches"] = hashlib.sha256(script.read_bytes()).hexdigest()==NORMALIZED_SHA256
checks["initial_links_all_supported_clients"] = all(entry(stages[0],c,"stable") and entry(stages[0],c,"stable")["kind"]=="symlink" for c in clients)
checks["new_beta_discovered_without_script_change"] = all(entry(stages[1],c,"beta") and entry(stages[1],c,"beta")["kind"]=="symlink" for c in clients)
checks["dev_switch_retargets_alpha"] = all((entry(stages[2],c,"alpha") or {}).get("target","").startswith(str(dev_tree)) for c in clients if c!=".codex/skills")
checks["package_switch_back_retargets_alpha"] = all((entry(stages[3],c,"alpha") or {}).get("target","").startswith(str(package_v2)) for c in clients if c!=".codex/skills")
checks["user_same_name_directory_preserved"] = all((entry(s,".codex/skills","alpha") or {}).get("kind")=="directory" and (entry(s,".codex/skills","alpha") or {}).get("marker")=="keep-user-alpha" for s in stages)
checks["external_skill_link_preserved"] = all((entry(s,".claude/skills","external") or {}).get("target")==str(external_target) for s in stages)
checks["no_deletion_branch_reached"] = all("DELETE_BLOCKED" not in s["stderr"] for s in stages)
checks["all_checks_pass"] = all(checks.values())
record={
  "case":"skill-lifecycle-02",
  "source_original_sha256":ORIGINAL_SHA256,
  "source_lf_normalized_sha256":NORMALIZED_SHA256,
  "isolated_home":str(home),
  "stages":stages,
  "checks":checks
}
text=json.dumps(record,ensure_ascii=False,indent=2)
(base/"result.json").write_text(text,encoding="utf-8")
upload_file("skill-lifecycle-02","result.json",text)
print(text)
if not checks["all_checks_pass"]: raise RuntimeError("one or more lifecycle checks failed")