"""One-use loopback transfer with paced terminal input; all outputs exclusive."""
from pathlib import Path
import base64, socket, secrets, subprocess, sys, time

ROOT=Path(__file__).resolve().parents[1]
job=Path(sys.argv[1]).resolve()
if job.parent!=ROOT/'scripts' or not job.name.startswith('guest-'):
    raise ValueError('Expected explicit task-local guest script')
output=ROOT/'evidence'/(job.stem+'-relay-v3-output.txt')
if output.exists():raise FileExistsError(output)
target='/var/tmp/omarchy-system-research-2026-12-04/'+job.name
bootstrap="import pathlib,base64; p=pathlib.Path(%r); p.parent.mkdir(parents=True,exist_ok=True); f=p.open('xb'); f.write(base64.b64decode(%r)); f.close()"%(target,base64.b64encode(job.read_bytes()).decode())
payload="set -eu\npython3 -B - <<'OMR_TRANSFER'\n"+bootstrap+"\nOMR_TRANSFER\npython3 -B '"+target+"'\nprintf '\\nGUEST_JOB_COMPLETE\\n'\nexit\n"
vbox=r'D:\App\VirtualBox\VBoxManage.exe'
def keyboard(kind,*args):
    subprocess.run([vbox,'controlvm','Omarchy',kind,*args],check=True,capture_output=True,creationflags=0x08000000)
nonce=secrets.token_hex(16)
with socket.socket() as server,output.open('xb') as log:
    server.bind(('127.0.0.1',4457));server.listen(1);server.settimeout(30)
    # Slow make/break events avoid the observed loss in keyboardputstring.
    codes=dict(zip('qwertyuiop',range(0x10,0x1a)))
    codes.update(dict(zip('asdfghjkl',range(0x1e,0x27))))
    codes.update(dict(zip('zxcvbnm',range(0x2c,0x33))))
    codes.update(dict(zip('1234567890',range(0x02,0x0c))))
    codes.update({' ':0x39,'/':0x35,'.':0x34,';':0x27,'-':0x0c})
    shifted={':':0x27,'<':0x33,'>':0x34,'&':0x08}
    command='exec 3<>/dev/tcp/192.0.2.10/4457; echo '+nonce+' >&3; bash <&3 >&3 2>&3; exec 3<&-'
    for char in command:
        shift=char in shifted
        code=shifted[char] if shift else codes[char]
        keyboard('keyboardputscancode',*(['2a'] if shift else []),format(code,'02x'))
        time.sleep(.1)
        keyboard('keyboardputscancode',format(code+0x80,'02x'),*(['aa'] if shift else []))
        time.sleep(.1)
    keyboard('keyboardputscancode','1c');time.sleep(.1);keyboard('keyboardputscancode','9c')
    conn,_=server.accept()
    with conn:
        conn.settimeout(120);handshake=b''
        while not handshake.endswith(b'\n') and len(handshake)<100:handshake+=conn.recv(1)
        if handshake.strip().decode()!=nonce:raise RuntimeError('Unexpected peer')
        conn.sendall(payload.encode());conn.shutdown(socket.SHUT_WR)
        while True:
            data=conn.recv(65536)
            if not data:break
            log.write(data);log.flush()
raw=output.read_text(encoding='utf-8',errors='replace')
print(raw)
if 'GUEST_JOB_COMPLETE' not in raw:raise RuntimeError('Incomplete guest job; inspect evidence')
