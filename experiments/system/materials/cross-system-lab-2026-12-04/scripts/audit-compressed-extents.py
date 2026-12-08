"""Inspect committed Btrfs extents for the newly created compression fixtures."""
import argparse
import json
import pathlib
import re
import subprocess

p=argparse.ArgumentParser()
p.add_argument('--system',choices=['arch','omarchy'],required=True)
a=p.parse_args()
base=pathlib.Path('/mnt/cross-system-volume')
fixture=base/'cross-system-fixtures'/(a.system+'-policy-final-compression')
assert fixture.is_dir()
files=sorted(fixture.glob('sample-*/zstd-*.bin'))
assert len(files)==12
mount=subprocess.run(['findmnt','-n','-o','SOURCE,UUID','--mountpoint',str(base)],capture_output=True,text=True,check=True).stdout.strip()
assert mount=='/dev/sdb3 e5de3c25-4c5e-aea9-4d0a-69c9098a2bd5',mount
subprocess.run(['btrfs','filesystem','sync',str(base)],capture_output=True,text=True,check=True,timeout=30)
result=subprocess.run(['btrfs','inspect-internal','dump-tree','--noscan','-t','5','/dev/sdb3'],capture_output=True,text=True,check=True,timeout=60)
inodes={p.stat().st_ino:p for p in files}
entries={inode:[] for inode in inodes}
chunks=re.split(r'(?=\titem \d+ key \()',result.stdout)
for chunk in chunks:
    match=re.match(r'\titem \d+ key \((\d+) EXTENT_DATA (\d+)\)',chunk)
    if match and int(match[1]) in inodes:
        entries[int(match[1])].append(chunk.split('\n\titem ',1)[0].split('\nleaf ',1)[0].strip())
record={'system':a.system,'tree_output_bytes':len(result.stdout.encode()),'files':[]}
for inode,path in inodes.items():
    st=path.stat()
    record['files'].append({'sample':path.parent.name,'level':int(path.stem.rsplit('-',1)[1]),
                            'logical_bytes':st.st_size,'stat_allocated_bytes':st.st_blocks*512,
                            'extent_items':entries[inode]})
print(json.dumps(record,indent=2))
assert all(x['extent_items'] for x in record['files'])
