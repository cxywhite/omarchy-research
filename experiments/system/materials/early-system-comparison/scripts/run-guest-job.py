"""One-use loopback relay; new guest/host files only; no credentials stored."""
from pathlib import Path
import base64, json, secrets, socket, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[1]
job = Path(sys.argv[1]).resolve()
if job.parent != ROOT / 'scripts' or not job.name.startswith('guest-'):
    raise ValueError('Only explicit task-local guest scripts are accepted')
output = ROOT / 'evidence' / (job.stem + '-output.txt')
if output.exists():
    raise FileExistsError(output)
nonce = secrets.token_hex(16)
guest_root = '/var/tmp/omarchy-system-research-2026-12-04'
target = guest_root + '/' + job.name
bootstrap = "import pathlib,base64; p=pathlib.Path(%r); p.parent.mkdir(parents=True,exist_ok=True); f=p.open('xb'); f.write(base64.b64decode(%r)); f.close()" % (target, base64.b64encode(job.read_bytes()).decode())
payload = "set -eu\npython3 -B - <<'OMR_TRANSFER'\n" + bootstrap + "\nOMR_TRANSFER\npython3 -B '" + target + "'\nprintf '\\nGUEST_JOB_COMPLETE\\n'\nexit\n"
vbox = r'D:\App\VirtualBox\VBoxManage.exe'
with socket.socket() as server, output.open('xb') as log:
    server.bind(('127.0.0.1', 4457))
    server.listen(1)
    server.settimeout(25)
    command = "exec 3<>/dev/tcp/192.0.2.10/4457; echo " + nonce + " >&3; bash <&3 >&3 2>&3; exec 3<&-"
    subprocess.run([vbox,'controlvm','Omarchy','keyboardputstring',command],check=True,capture_output=True,creationflags=0x08000000)
    time.sleep(.5)
    subprocess.run([vbox,'controlvm','Omarchy','keyboardputscancode','1c','9c'],check=True,capture_output=True,creationflags=0x08000000)
    conn, _ = server.accept()
    with conn:
        conn.settimeout(180)
        handshake = b''
        while not handshake.endswith(b'\n') and len(handshake)<100:
            handshake += conn.recv(1)
        if handshake.strip().decode() != nonce:
            raise RuntimeError('Unexpected relay peer')
        conn.sendall(payload.encode())
        conn.shutdown(socket.SHUT_WR)
        while True:
            data = conn.recv(65536)
            if not data: break
            log.write(data); log.flush()
raw=output.read_text(encoding='utf-8',errors='replace')
print(raw)
if 'GUEST_JOB_COMPLETE' not in raw:
    raise RuntimeError('Guest job did not complete; inspect saved output before rerunning')
