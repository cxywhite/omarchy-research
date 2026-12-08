from pathlib import Path
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import csv, json, re, sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(r'/workspace')
HERE=ROOT/'experiments/agent-call-completion-20261204-01'
OLD=ROOT/'experiments/comparison-run-20261130-01'
CSV=ROOT/'deliverables/2026-12-03/03-omarchy-system-agent-results.csv'
raw=CSV.read_bytes()
assert sha256(raw).hexdigest()=='50002889f45218cc17ac1929573ce44a64bac5580a0e988de28db41d430ab064'
rows=list(csv.DictReader(StringIO(raw.decode('utf-8-sig'))))
by_id={r['记录编号']:r for r in rows}
assert len(rows)==599 and len(by_id)==599
events=[json.loads(s) for s in (OLD/'v7-results.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
oracle={t['id']:t for t in json.loads((OLD/'task-oracle.json').read_text(encoding='utf-8'))}
checks=[]
for e in events:
    if e.get('id')!='guest_replay_progress':continue
    d=e['data']; t=oracle[d['task']]
    values=json.loads(t['prompt'].split('Rows:\n',1)[1])
    seen=set(); total=0; cats={k:0 for k in 'ABC'}; invalid=0; duplicates=0
    for v in values:
        if not v.get('id') or v.get('category') not in cats or not re.fullmatch(r'[+-]?\d+\.\d{2}',v.get('amount','')):
            invalid+=1;continue
        if v['id'] in seen:duplicates+=1;continue
        seen.add(v['id']); amount=int(Decimal(v['amount'])*100)
        total+=amount;cats[v['category']]+=amount
    expected={'sum_cents':total,'by_category':cats,'invalid_rows':invalid,'duplicate_rows':duplicates}
    answer=json.loads(d['result']['answers'][-1])
    assert expected==t['expected']==answer
    assert d['result']['client_rc']==0
    checks.append({'task':d['task'],'expected':expected,'recorded_answer':answer,'match':True,'elapsed_s':d['result']['elapsed_s'],'source':'experiments/comparison-run-20261130-01/v7-results.jsonl','record_id':'guest_replay_progress','method':'Recalculate historical synthetic inputs and compare the saved real-model answer; no new model call.'})
assert {c['task'] for c in checks}=={'T1-1','T1-2'}

links={
 'R051':'R081（同任务成功复测）','R067':'R082（同任务成功复测）',
 'R084':'R096（调整流式等待后通过）','R085':'R097（调整流式等待后通过）',
 'R090':'R102（调整流式等待后通过）','R099':'R107（有界复测通过）',
 'R081':'R051（保留首轮失败）','R082':'R067（保留首轮失败）',
 'R096':'R084（保留首轮失败）','R097':'R085（保留首轮失败）',
 'R102':'R090（保留首轮失败）','R107':'R099（保留首轮失败）',
 'Z007':'Z011（配置模型接口后通过）','Z008':'Z009、Z013（补齐认证与元数据后通过）',
 'Z010':'Z015（补齐非交互配置后通过）','S020':'S021（补发结束调用后通过）',
 'S022':'S026、S028（标准输入桥接后原文匹配）','S024':'S025、S027（参数边界与上下文追加复核）',
 'S025':'S027（用户原文逐字保留）','S026':'S028（标准输入桥接后原文匹配）',
}
changes=[]
for identity,new in links.items():
    row=by_id[identity];old=row['后续关联']
    assert not old,('Existing association must be preserved',identity,old)
    row['后续关联']=new;changes.append({'id':identity,'before':old,'after':new})
out=StringIO(newline='');writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\r\n');writer.writeheader();writer.writerows(rows)
encoded=out.getvalue().encode('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8')
parsed=list(csv.DictReader(StringIO(encoded.decode('utf-8-sig'))))
original=list(csv.DictReader(StringIO(raw.decode('utf-8-sig'))))
assert len(parsed)==len(original)==599
for a,b in zip(original,parsed):
    for k in a:
        if k!='后续关联':assert a[k]==b[k],(a['记录编号'],k)

remaining=[x for x in original if x['状态']=='未完成']
resolved={'R051':'R081','R067':'R082','R084':'R096','R085':'R097','R090':'R102','R099':'R107','R199':'R189–R198'}
statuses=[{'id':x['记录编号'],'original_status':x['状态'],'agent':x['Agent'],'case':x['测试或变体'],'current_group':'已有成功复测' if x['记录编号'] in resolved else 'Codex MCP 调用链仍需补测','follow_up':resolved.get(x['记录编号'],''),'evidence':x['证据编号']} for x in remaining]
assert len(remaining)==15 and sum(x['current_group']=='已有成功复测' for x in statuses)==7

report='''# Agent 实验记录复核

## 本次完成的工作

核对正式结果明细、原始客户端输出和复测记录，补齐首轮与后续结果的关联。重新计算两项合成数据的预设答案，与保存的 Codex 真实模型输出逐字段比较，两项均一致。本次工作是历史证据复核，没有新增模型调用。

## 看起来未完成的记录，实际分成两类

结果表中15条“未完成”保留的是当时结果。其中7条已有成功复测：6条 Codex 任务记录和1条解锁前的桌面尝试；另外8条属于同一组 Codex MCP 文件工具链路的不同排查阶段。早期失败保留，成功复测通过“后续关联”列跳转。

| 原记录 | 原始问题 | 已有处理与结果 |
| --- | --- | --- |
| R051、R067 | 模型连接记录为 RemoteDisconnected，任务到达130秒期限 | 复测使用45秒流式空闲等待，两项任务约10秒完成；R081、R082全部字段匹配预设答案 |
| R084、R085、R090 | 2秒流式空闲等待配置下连接中断 | 调整等待设置后，R096、R097、R102通过 |
| R099 | 复核请求出现 RemoteDisconnected，达到整项90秒期限 | 单独有界复测R107通过8项预设检查 |
| Z007 | Cline默认模型接口在隔离网络中超时 | 配置本地兼容接口，Z011收到完整任务、固定回复并退出0 |
| Z008 | Aider缺认证值，输出AuthenticationError却退出0 | 补齐测试配置；Z013核对实际请求、回复与退出状态通过 |
| Z010 | mini-SWE-agent非交互配置向导提前结束 | 补齐配置；Z015提交完成 |
| S020 | Cline已经写出摘要，固定响应服务未发结束调用 | 补发submit_and_exit；S021三工具完成、4次请求后退出0 |
| S022、S024 | 客户端再次解析特殊提示词参数 | OpenCode改走标准输入后S028原文匹配；Goose在S027确认原文保留并追加运行上下文 |

## Codex 文件工具链路的具体卡点

```text
首轮：模型请求 read_fixture
  -> 客户端拒绝：MCP tool call requires approval, but approval policy is never
  -> 工具服务没有收到 tools/call

调整工具审批设置后的记录
  -> 客户端报 Transport closed
  -> 后续请求报 429 Too Many Requests

离线排查
  -> 服务收到 initialize / notifications/initialized / tools/list
  -> 四种生命周期设置都没有收到 tools/call

独立协议驱动
  -> 同一服务完成读取与保存
  -> result.json 生成（R162）
```

下一步应在独立实验目录记录客户端与工具服务的双向消息和退出状态，定位工具发现后、正式调用前的连接关闭；修复后再接真实模型，检查读取、计算、保存与独立验收。原始记录为R152–R153、R156–R161，不能用R162替换这些客户端结果。

## 待继续的实际调用工作

1. Codex：补完上述文件工具调用链，保留普通输入与合成干扰输入两种案例。
2. Cline、Aider：现有证据已完成真实客户端与固定响应接口联通；下一阶段用已授权模型接口执行合成文件任务，核对工具调用和最终输出。
3. DSH：已有真实headless任务、系统skill读取与会话恢复记录；统一Web入口的任务粘贴与提交单独验证。

用户已要求当前先处理报告，虚拟机由其他会话使用。本轮停止虚拟机键盘操作，模型补测在可以独占实验终端后继续。没有更改系统服务、权限、快照或客户端个人配置。

## 核验文件

- `../validation/historical-answer-checks.json`：合成数据重算与历史答案比较。
- `../validation/follow-up-changes.json`：结果表关联修改，原状态、数值及其他列不变。
- `../validation/incomplete-record-audit.json`：15条历史“未完成”的后续归类。
- 历史原始输出：`experiments/comparison-run-20261130-01/v7-results.jsonl`。
- Windows复核任务：`review-comparison-01/`、`review-comparison-02/`、`review-recovery-03/`内的summary和result记录。
'''
outputs={
 HERE/'validation/historical-answer-checks.json':json.dumps(checks,ensure_ascii=False,indent=2).encode('utf-8'),
 HERE/'validation/follow-up-changes.json':json.dumps({'original_sha256':sha256(raw).hexdigest(),'candidate_sha256':sha256(encoded).hexdigest(),'row_count':599,'column_count':16,'only_changed_column':'后续关联','changes':changes},ensure_ascii=False,indent=2).encode('utf-8'),
 HERE/'validation/incomplete-record-audit.json':json.dumps(statuses,ensure_ascii=False,indent=2).encode('utf-8'),
 HERE/'reports/completion-audit.md':report.encode('utf-8'),
 HERE/'reports/03-omarchy-system-agent-results.csv':encoded,
}
for p in outputs:assert not p.exists(),p
for p,b in outputs.items():
    with p.open('xb') as f:f.write(b)
    assert p.read_bytes()==b
print(json.dumps({'historical_answers_verified':len(checks),'original_incomplete_records':len(statuses),'already_retested_successfully':7,'mcp_diagnostic_records_requiring_follow_up':8,'follow_up_links_added':len(changes),'new_model_calls':0,'csv_sha256':sha256(encoded).hexdigest()},ensure_ascii=False,indent=2))
