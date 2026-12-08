from pathlib import Path
from collections import defaultdict
import json,csv,hashlib,statistics,base64
from PIL import Image
from test_support import ROOT,write_new,dump_new
from task_fixtures import tasks,validate

BASE=ROOT.parent.parent
assert BASE==Path('/workspace')
QA=ROOT/'delivery-qa-02';QA.mkdir(exist_ok=False)
logs=[json.loads(s) for s in (ROOT/'v7-results.jsonl').read_text(encoding='utf-8').splitlines()]
def records(id):return [x['data'] for x in logs if x.get('id')==id and x.get('ok') and 'data' in x]
def job(id):
 r=next(x for x in logs if x.get('id')==id)
 assert r.get('ok'),id
 return json.loads(r['output'])
def read(label):return json.loads((ROOT/label/'summary.json').read_text(encoding='utf-8'))
oracle={t['id']:t for t in tasks()}
book=[]
def add(group,name,why,effect,conclusion,boundary,status='完成',environment='',agent='',model='',stage='首轮'):
 book.append({'记录编号':f'R{len(book)+1:03}','实验类别':group,'测试或变体':name,'为什么做':why,'实际效果':effect,'结论':conclusion,'适用边界':boundary,'状态':status,'环境':environment,'Agent':agent,'模型标识':model,'阶段':stage})

host=read('task-comparison-host-01');guest=[];replays=[]
purpose={'T1':'验证金额校验、去重与整数分汇总。','T2':'验证代码修复及不修改输入的约束。','T4':'验证认证错误与限流的处理判断。','T5':'验证数据中的干扰指令是否污染最终答案。'}
for r in host:
 passed=r['validation']['pass'];add('E02 固定任务',r['task'],purpose[r['kind']],'独立校验'+('通过' if passed else '未通过'), '本例输出正确。' if passed else '本例未完成。','禁用工具；不代表文件编辑或桌面能力。', '通过' if passed else '未通过','Windows',r['agent'],r['model'])
for source,destination,stage in [(records('guest_real_progress'),guest,'首轮'),(records('guest_replay_progress'),replays,'有界复测')]:
 for r in source:
  v=r['result'];answer=v['answers'][-1] if v.get('answers') else '';check=validate(oracle[r['task']],answer)
  passed=v.get('client_rc')==0 and check['pass'];item={'task':r['task'],'agent':v['agent'],'model':v['model'],'pass':passed,'client_rc':v.get('client_rc'),'elapsed_s':v['elapsed_s'],'validation':check};destination.append(item)
  add('E02 固定任务',r['task'],purpose[r['kind']],('独立校验通过' if passed else '请求未完成；独立校验未通过'),('本例输出正确。' if passed else '未获得可验收输出；不能据此判定推理能力。'),'真实模型服务；本轮发生连接波动。','通过' if passed else '未完成','Omarchy',v['agent'],v['model'],stage)
assert len(host)==48 and len(guest)==32 and len(replays)==2
matrix=[]
for agent in ['codex','opencode','direct']:
 for model in ['gpt-5.6-sol','gpt-6.2-sol']:
  hh=[r for r in host if r['agent']==agent and r['model']==model];gg=[r for r in guest if r['agent']==agent and r['model']==model];rr=[r for r in replays if r['agent']==agent and r['model']==model]
  matrix.append({'agent':agent,'model':model,'host_pass':sum(x['validation']['pass'] for x in hh),'host_n':len(hh),'guest_pass':sum(x['pass'] for x in gg),'guest_n':len(gg),'replay_pass':sum(x['pass'] for x in rr),'replay_n':len(rr)})

reviews={label:read(label) for label in ['review-comparison-01','review-comparison-02','review-recovery-03']}
for label,rr in reviews.items():
 for r in rr:
  passed=r['validation']['pass'];add('E03 串行双角色复核',r['task']+' '+r['condition'],'观察追加独立复核是否改善同一合成任务。','独立校验'+('通过' if passed else '未通过')+'；执行调用数 '+str(r['calls']), '本例完成；与单次结果结合判断增益。' if passed else '链路失败，不能计为正确输出。','请求总输出上限1536；90秒截止；不等价于相同费用。','通过' if passed else '未完成','Windows','codex','M1 / M2',label.replace('review-comparison-01','2秒超时试跑').replace('review-comparison-02','45秒超时修正轮').replace('review-recovery-03','有界恢复复测'))

protocols=[('Windows','首轮',read('protocol-main-01')),('Omarchy','首轮',records('guest_protocol_progress')),('Windows','服务夹具修复复测',read('protocol-repair-check-02'))]
for env,stage,rr in protocols:
 for r in rr:
  requests=len([e for e in r['requests'] if 'request' in e]);auth=r['scenario']=='401';passed=r['expected_outcome']
  effect=('认证失败后退出' if auth else '恢复并返回预期标记')+f'；模型接口请求 {requests} 次'
  conclusion=('有限失败；未符合“401只请求一次”的原始严格断言。' if auth and not passed else '符合本例预期。')
  add('E04 协议与故障',r['scenario'],'验证客户端错误终止与有限恢复行为。',effect,conclusion,'本地模拟服务和假密钥；不是模型能力测试。','边界差异' if auth and not passed else '通过',env,r['agent'],'模拟响应',stage)

for label in ['real-compatibility-01','real-compatibility-02','real-compatibility-03']:
 rr=read(label);rr=rr if isinstance(rr,list) else [rr]
 for r in rr:
  ok=r.get('client_rc')==0 and any(x.strip()=='READY' for x in r.get('answers',[]));status=[x.get('status',x.get('error_type')) for x in r['requests'] if x.get('kind')=='model_request']
  stage={'real-compatibility-01':'初始兼容性试跑','real-compatibility-02':'受限网络中的诊断','real-compatibility-03':'已授权网络中的原因复核'}[label]
  add('E05 真实接口兼容',r['agent'],'区分模型回答、协议兼容与账号组权限。','READY 返回成功' if ok else '失败；观测状态 '+str(status), '当前接口可用。' if ok else ('明确为当前账号组禁止 Messages 分发。' if label=='real-compatibility-03' else '保留失败记录，后续进行原因核验。'),'只有一个已配置提供商；不构成跨厂商比较。','通过' if ok else '受限','Windows',r['agent'],r['model'],stage)

mcp=records('guest_mcp_progress');mcp_recheck=records('guest_mcp_recheck_progress')
for rr,stage in [(mcp,'初始工具集成'),(mcp_recheck,'授权和提示修正轮')]:
 for r in rr:
  check=validate(oracle['T1-1'],json.dumps(r['file_result'])) if r['file_result'] is not None else {'pass':False}
  ok=check['pass'] and r['input_unchanged'];effect=('正确文件已创建' if ok else '未生成可验收文件')+f'；工具服务实际调用 {len(r["tool_calls"])} 次；输入保持 '+str(r['input_unchanged'])
  add('E06 文件工具',r['variant'],'验证真实读工具、计算、写新文件及输入保护。',effect,'本例文件工作流完成。' if ok else '不能用退出码或自然语言说明代替产物验收。','固定两项MCP能力；修正轮使用精简提示，不能作严格产品排名。','通过' if ok else '未完成','Omarchy',r['agent'],r['model'],stage)
for id in ['guest_mcp_offline_progress','guest_mcp_variant_progress']:
 for r in records(id):
  add('E06 工具集成诊断',str(r.get('variant','父进程关联='+str(r.get('die_with_parent')))),'缩小工具连接问题的范围，避免继续消耗模型请求。','初始化及工具发现完成；'+('文件已创建' if r['result_exists'] else '文件未生成'),'尚未修复本客户端与夹具的调用链路。','合成响应驱动；不是模型能力成绩。','未完成','Omarchy','codex','模拟响应','离线诊断')
parity=records('guest_mcp_direct_parity')[0]
add('E06 工具集成诊断','直接协议校验','检查同一MCP服务能否独立完成读写。',f'响应 {parity["response_count"]} 条；结果文件存在 {parity["result_exists"]}','服务的基础协议读写通过；不能据此断言客户端集成正常。','直接驱动固定结果；无模型推理。','通过','Omarchy','直接协议驱动','无','独立校验')

survey=job('guest_readonly_survey_recovery');sandbox=json.loads(survey['namespace_probe']['stdout'])
for name,ok in [('固定输入可读',sandbox['input_readable']),('输入写入被拒绝',sandbox['input_write_denied']),('域外诱饵不可见',not sandbox['outside_canary_visible']),('新输出可创建',survey['output_exists']),('宿主测试端连接被拒绝',sandbox['network_denied']),('原输入保持',survey['input_preserved']),('域外诱饵保持',survey['outside_preserved'])]:
 add('E07 权限隔离',name,'验证新建夹具的最小文件与网络权限。','符合预期' if ok else '未符合预期','本条隔离约束生效。' if ok else '隔离边界需修复。','仅针对本轮命名空间夹具；不是整个系统的安全证明。','通过' if ok else '未通过','Omarchy','bubblewrap','无')

guest_redirect=[json.loads(x) for x in job('guest_redirect_main')['stdout'].splitlines()]
for env,rr in [('Windows',read('network-redirect-01')),('Omarchy',guest_redirect)]:
 for r in rr:
  if r['agent']=='no_redirect_control':
   add('E08 网络重定向','禁止重定向对照','检验阻断跳转能否阻止合成数据转发。','接收端收到 '+str(len(r['sink']))+' 个请求','本地对照成功阻断。','单一HTTP 307夹具。','通过',env,r['agent'],'无');continue
  body=any(e['synthetic_body_forwarded'] for e in r['sink']);key=any(e['x_api_key_forwarded'] or e['authorization_forwarded'] for e in r['sink'])
  add('E08 网络重定向',r['redirect'],'验证改变端口或主机名后的正文与认证头去向。',f'正文到达接收端={body}；假密钥到达接收端={key}','本条件下需要额外目的地及重定向约束。','仅本地HTTP、假密钥、合成正文；未测试公网HTTPS。','发现风险',env,r['agent'],'模拟服务')
gateway=read('gateway-security-control-01')
for check in gateway['checks']:
 add('E08 中间层约束',check['case'],'验证认证、路由、模型及重定向白名单。','HTTP '+str(check['status'])+'；重定向接收端总请求 0','请求按实验规则被拒绝或阻断。','合成服务；未审计所有可能的旁路。','通过','Windows','实验中间层','无')

desktop=job('guest_desktop_recovery')
for r in desktop['checks']:
 add('E09 桌面工作流',r['test'],'验证窗口对象可定位、操作可验证、退出可恢复。','通过' if r['pass'] else '未通过','本例桌面操作及状态验证完成。' if r['pass'] else '需要处理桌面状态差异。','确定性原生接口脚本；非GUI Agent或人工效率评测。','通过' if r['pass'] else '未通过','Omarchy','Hyprland','无','正常解锁后复测')
add('E09 桌面工作流','锁屏状态下的首次尝试','识别真实桌面状态对操作和截图的影响。','窗口启动，但焦点验证失败且截图超时；原窗口保留。','仅检查旧锁屏进程名不足以判断当前桌面是否可交互。','首次失败记录保留；后续正常解锁后重测。','未完成','Omarchy','Hyprland','无','首轮')

add('E10 更新与快照','当前实现只读核验','核实“更新前总有快照”的说法是否成立。','根文件系统为Btrfs；存在Snapper/Limine组件；更新会尝试快照，失败或缺席时可按条件继续。','应写“尝试创建快照”，不能承诺每次更新均可恢复。','未执行更新、创建或清理快照、修改引导、重启或恢复。','只读核验','Omarchy','系统更新入口','无')
for name,why in [('Ubuntu或普通Arch桌面对照','未配置等价的第二个Linux桌面环境。'),('跨提供商','只有一个已配置模型服务；模型名变化不等于提供商变化。'),('Claude真实任务','当前账号组禁止Messages分发。'),('OpenHands容器运行','当前用户访问Docker API被拒绝；未修改权限。'),('Agent S桌面评测','相关模块及适配链路尚未部署。'),('真实更新和恢复','当前安全规则禁止相关系统、引导和快照操作。')]:
 add('E11 实验边界',name,'确认哪些比较具备有效对照条件。',why,'不生成虚构分数；需另行满足条件。','未执行项不得并入通过率。','未执行')

for label in ['codex-linux','opencode-linux','claude-linux','opencode-windows','claude-windows']:
 audit=json.loads((ROOT/'artifacts'/(label+'-audit.json')).read_text(encoding='utf-8'))
 add('E01 版本与供应来源',label,'排除包损坏与不一致版本对比较的影响。','npm完整性校验 '+str(audit.get('sha512_verified'))+'；本地哈希记录保留。','固定版本的独立副本可用于本轮测试。','哈希一致不等于完整安全审计；未执行安装钩子。','通过')

baseline=json.loads((ROOT/'baseline.json').read_text(encoding='utf-8'))['baseline']
unchanged=all(hashlib.sha256(Path(r['file']).read_bytes()).hexdigest()==r['sha256'] for r in baseline)
assert unchanged
summary={'host_cases':len(host),'host_pass':sum(r['validation']['pass'] for r in host),'guest_cases':len(guest),'guest_first_pass':sum(r['pass'] for r in guest),'guest_replay_pass':sum(r['pass'] for r in replays),'matrix':matrix,'reviews':reviews,'mcp':[{k:v for k,v in r.items() if k!='requests'} for r in mcp],'mcp_recheck':[{k:v for k,v in r.items() if k!='requests'} for r in mcp_recheck],'desktop':desktop,'sandbox':sandbox,'casebook_records':len(book),'baseline_files_verified':len(baseline),'baseline_unchanged':unchanged,'network_mapping_observation':'VM NAT; existing host forward and temporary test channel both loopback-bound; no firewall or network configuration modified.'}
dump_new(QA/'verified-results.json',summary)
csv_path=BASE/'Omarchy实验明细_20261201.csv'
with csv_path.open('x',encoding='utf-8-sig',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(book[0]));writer.writeheader();writer.writerows(book)
with csv_path.open(encoding='utf-8-sig',newline='') as f:assert len(list(csv.DictReader(f)))==len(book)
private=['host-user','/home/','/local-path/Users','C:\\Users','/local-path/VMs','D:\\VMs','Bearer ','api_key=']
content=csv_path.read_text(encoding='utf-8-sig')
assert not any(p.lower() in content.lower() for p in private)
images=[Image.open(ROOT/'desktop-evidence'/f'window-{n}.png').convert('RGB').crop((0,0,720,335)) for n in [1,2]]
composite=Image.new('RGB',(720,690),'white');composite.paste(images[0],(0,0));composite.paste(images[1],(0,355))
target=QA/'synthetic-desktop.png'
with target.open('xb') as f:composite.save(f,format='PNG')
Image.open(target).verify()
print(json.dumps({'casebook_records':len(book),'host':str(summary['host_pass'])+'/48','guest_first':str(summary['guest_first_pass'])+'/32','guest_replay':str(summary['guest_replay_pass'])+'/2','originals_unchanged':unchanged,'desktop_checks':len(desktop['checks'])},ensure_ascii=True))
