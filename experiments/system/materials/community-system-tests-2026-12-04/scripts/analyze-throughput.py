"""Validate actual group weights and report CPU-share/work tradeoffs per round."""
import argparse,csv,json,pathlib,re,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();assert a.label.replace('-','').isalnum()
dest=ROOT/'analysis'/a.label;assert not dest.exists();pattern=re.compile(r'cs-(omarchy4g|arch4g)-throughput-a-w(20|100)-r([123])\.json$');rows=[]
for path in sorted((ROOT/'evidence').glob('cs-*-throughput-a-*.json')):
 match=pattern.fullmatch(path.name)
 if not match:continue
 d=json.loads(path.read_text());assert d['status']=='passed';b=d['guest_result'];machine,weight,round_id=match.groups();fg=b['foreground']['result'];bg=b['background']['result']
 assert fg['identity']['controls']['cpu.weight']=='100' and bg['identity']['controls']['cpu.weight']==weight
 assert pathlib.PurePosixPath(fg['identity']['cgroup']).parent==pathlib.PurePosixPath(bg['identity']['cgroup']).parent
 assert all(v['identity']['affinity']==[2,3] and v['identity']['nice']==0 for v in [fg,bg])
 fcpu=sum(v['result']['utime']+v['result']['stime'] for v in fg['workers']);bcpu=sum(v['result']['utime']+v['result']['stime'] for v in bg['workers'])
 row={'machine':machine,'weight':int(weight),'round':int(round_id),'source':path.name,'seconds':b['parameters']['seconds'],'fg_blocks_s':fg['blocks']/b['parameters']['seconds'],'bg_blocks_s':bg['blocks']/b['parameters']['seconds'],'fg_cpu_s':fcpu,'bg_cpu_s':bcpu,'fg_cpu_share_percent':100*fcpu/(fcpu+bcpu),'host_low_memory_samples':sum(v['pressure']['windows_low_memory'] for v in d['host_monitor'])};row['total_blocks_s']=row['fg_blocks_s']+row['bg_blocks_s'];rows.append(row)
summary=[]
for machine,weight in sorted({(r['machine'],r['weight']) for r in rows}):
 group=[r for r in rows if r['machine']==machine and r['weight']==weight];item={'machine':machine,'weight':weight,'n':len(group)}
 for metric in ['fg_blocks_s','bg_blocks_s','total_blocks_s','fg_cpu_share_percent']:
  v=[r[metric] for r in group];item[metric]={'median':statistics.median(v),'min':min(v),'max':max(v)}
 summary.append(item)
dest.mkdir()
for name,value in [('rounds.json',rows),('summary.json',summary)]:
 p=dest/name
 with p.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
 assert json.loads(p.read_text())==value
if rows:
 with (dest/'rounds.csv').open('x',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
print(json.dumps({'rounds':len(rows),'groups':len(summary)}))
