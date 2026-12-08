import hashlib
import json
import os
import pathlib
import platform
import resource
import subprocess
import time

def command(*args):
    r = subprocess.run(args, capture_output=True, text=True, timeout=20)
    return {"exit_code": r.returncode, "stdout": r.stdout, "stderr": r.stderr}

results = {"os_release": pathlib.Path("/etc/os-release").read_text(), "kernel": platform.release(), "python": platform.python_version(), "meminfo": pathlib.Path("/proc/meminfo").read_text(), "cgroup_controllers": pathlib.Path("/sys/fs/cgroup/cgroup.controllers").read_text(), "cpu_count": os.cpu_count(), "affinity": sorted(os.sched_getaffinity(0)), "mount": command("findmnt", "-no", "FSTYPE,OPTIONS", "/"), "packages": command("pacman", "-Q"), "services": command("systemctl", "list-units", "--type=service", "--state=running", "--no-pager"), "oomd": command("systemctl", "is-active", "systemd-oomd"), "swap": command("swapon", "--show", "--bytes"), "schedulers": command("sh", "-c", "cat /sys/block/sda/queue/scheduler; cat /proc/sys/kernel/sched_autogroup_enabled")}
samples = []
for trial in range(3):
    wall, cpu = time.perf_counter(), time.process_time()
    value = b"cross-system-baseline"
    for _ in range(250000):
        value = hashlib.sha256(value).digest()
    samples.append({"trial": trial + 1, "iterations": 250000, "cpu_seconds": time.process_time()-cpu, "wall_seconds": time.perf_counter()-wall, "output_sha256": value.hex()})
results["cpu_accounting_probe"] = samples
results["max_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(json.dumps(results, indent=2))
