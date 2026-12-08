"""Compute within-system, same-round effects and retain time-window stratification."""
import json, pathlib, statistics
ROOT = pathlib.Path(__file__).resolve().parents[1]
DEST = ROOT/'analysis/paired-effects-final-01'; assert not DEST.exists()
def load(p): return json.loads((ROOT/'analysis'/p).read_text(encoding='utf-8'))
def stat(values):
    return {'n':len(values),'median':statistics.median(values),'min':min(values),'max':max(values),'positive':sum(v>0 for v in values),'negative':sum(v<0 for v in values)}
def change(new, old): return 100*(new/old-1)
cpu = load('paired-community-final-01/rounds.json')['cpu']; assert len(cpu)==130
shares = load('paired-throughput-final-01/rounds.json'); assert len(shares)==12
models = load('paired-model-final-01/rounds.json'); assert len(models)==36
cpu_results=[]; share_results=[]; model_results=[]
for machine in ['omarchy4g','arch4g']:
    index={(r['condition'],r['round']):r for r in cpu if r['machine']==machine}
    for base in ['s4','search4']:
        for suffix in ['w','n','wn']:
            pairs=[]
            for i in range(1,6):
                b=index[base,i]; n=index[base+suffix,i]; assert b['window']==n['window']
                pairs.append({'round':i,'window':b['window'],'p95_change_percent':change(n['p95_ms'],b['p95_ms']),'completion_change_points':n['completion_percent']-b['completion_percent'],'background_change_percent':change(n['background_blocks_per_second'],b['background_blocks_per_second'])})
            result={'machine':machine,'baseline':base,'variant':base+suffix,'pairs':pairs,'windows':{}}
            for window in ['all','w1','w2']:
                selected=[p for p in pairs if window=='all' or p['window']==window]
                result['windows'][window]={k:stat([p[k] for p in selected]) for k in ['p95_change_percent','completion_change_points','background_change_percent']}
            cpu_results.append(result)
    index={(r['weight'],r['round']):r for r in shares if r['machine']==machine}; pairs=[]
    for i in range(1,4):
        b=index[100,i]; n=index[20,i]
        pairs.append({'round':i,'foreground_share_change_points':n['fg_cpu_share_percent']-b['fg_cpu_share_percent'],'foreground_work_change_percent':change(n['fg_blocks_s'],b['fg_blocks_s']),'background_work_change_percent':change(n['bg_blocks_s'],b['bg_blocks_s']),'total_work_change_percent':change(n['total_blocks_s'],b['total_blocks_s'])})
    share_results.append({'machine':machine,'pairs':pairs,'effects':{k:stat([p[k] for p in pairs]) for k in pairs[0] if k!='round'}})
    index={(r['threads'],r['weight'],r['round']):r for r in models if r['machine']==machine}
    comparisons=[((t,100),(t,20),'policy') for t in [1,2,4]]+[((a,w),(b,w),'threads') for w in [100,20] for a,b in [(1,2),(2,4)]]
    for before,after,kind in comparisons:
        pairs=[]
        for i in range(1,4):
            b=index[*before,i]; n=index[*after,i]
            pairs.append({'round':i,'prompt_change_percent':change(n['pp_tokens_s'],b['pp_tokens_s']),'generation_change_percent':change(n['tg_tokens_s'],b['tg_tokens_s']),'foreground_completion_change_points':n['fg_completion_percent']-b['fg_completion_percent']})
        model_results.append({'machine':machine,'kind':kind,'before_threads_weight':before,'after_threads_weight':after,'pairs':pairs,'effects':{k:stat([p[k] for p in pairs]) for k in pairs[0] if k!='round'}})
DEST.mkdir()
for name,rows in [('cpu',cpu_results),('shares',share_results),('models',model_results)]:
    path=DEST/(name+'.json')
    with path.open('x',encoding='utf-8') as f: json.dump(rows,f,indent=2)
    assert json.loads(path.read_text(encoding='utf-8'))==json.loads(json.dumps(rows))
print(json.dumps({'cpu_comparisons':len(cpu_results),'share_comparisons':len(share_results),'model_comparisons':len(model_results)}))
