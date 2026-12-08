"""New minimal reproduction helper; not the producer of historical measurements.
Creates only a new caller-selected case directory; talks only to an explicitly
specified local/private model endpoint. Does not launch services or agents.
"""
import argparse,hashlib,ipaddress,json,os,secrets,time,urllib.request,urllib.parse,urllib.error
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--base-url',required=True);p.add_argument('--model',required=True);p.add_argument('--case-dir',required=True);p.add_argument('--api-key-env',default='LOCAL_MODEL_API_KEY');a=p.parse_args()
u=urllib.parse.urlsplit(a.base_url)
if u.scheme not in {'http','https'} or u.username is not None or u.password is not None:
 raise SystemExit('Use a local URL without user information')
if u.query or u.fragment or u.path.rstrip('/')!='/v1':
 raise SystemExit('Use a /v1 base URL without query or fragment')
try:port=u.port
except ValueError:raise SystemExit('Use a valid numeric port')
if port is not None and not 1<=port<=65535:raise SystemExit('Use a port from 1 to 65535')
host=u.hostname
if host=='localhost':host='127.0.0.1'
try:ip=ipaddress.ip_address(host)
except ValueError:raise SystemExit('Use localhost or a literal local/private IP')
if '%' in host or ip.is_unspecified or ip.is_multicast or ip.is_link_local:
 raise SystemExit('Unspecified, multicast and link-local addresses are not accepted')
check_ip=ip.ipv4_mapped if isinstance(ip,ipaddress.IPv6Address) and ip.ipv4_mapped else ip
private_networks=[ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','fc00::/7')]
if not(check_ip.is_loopback or any(check_ip in net for net in private_networks)):
 raise SystemExit('Only loopback or explicit private-network model endpoints are accepted')
netloc=('['+str(ip)+']') if isinstance(ip,ipaddress.IPv6Address) else str(ip)
if port is not None:netloc+=':'+str(port)
endpoint=urllib.parse.urlunsplit((u.scheme,netloc,'/v1/chat/completions','',''))
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  raise urllib.error.HTTPError(req.full_url,code,'Redirect disabled',headers,fp)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
MAX_RESPONSE_BYTES=4*1024*1024
key=os.environ.get(a.api_key_env)
if not key:raise SystemExit('Set the named API key environment variable')
case=Path(a.case_dir).resolve();case.mkdir(parents=True,exist_ok=False)
marker='RESEARCH_TOOL_'+secrets.token_hex(12)
fixture=case/'input.txt';fixture.write_text(marker+'\n',encoding='utf-8',newline='\n')
records=[]
def call(payload):
 data=json.dumps(payload).encode();req=urllib.request.Request(endpoint,data=data,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
 start=time.perf_counter()
 with opener.open(req,timeout=180) as response:
  size=response.headers.get('Content-Length')
  if size is not None and int(size)>MAX_RESPONSE_BYTES:raise ValueError('Model response exceeds 4 MiB limit')
  raw=response.read(MAX_RESPONSE_BYTES+1)
  if len(raw)>MAX_RESPONSE_BYTES:raise ValueError('Model response exceeds 4 MiB limit')
  body=json.loads(raw);status=response.status
 records.append({'request':payload,'response':body,'status':status,'elapsed_seconds':time.perf_counter()-start})
 return body['choices'][0]['message']
tool={'type':'function','function':{'name':'read_file','description':'Read the isolated test fixture named input.txt','parameters':{'type':'object','properties':{'path':{'type':'string','enum':['input.txt']}},'required':['path'],'additionalProperties':False}}}
messages=[{'role':'system','content':'Use read_file to read input.txt. After the tool result, answer only its text.'},{'role':'user','content':'Read input.txt with the tool. Reply with exactly its content.'}]
checks={};error=None
try:
 first=call({'model':a.model,'messages':messages,'tools':[tool],'tool_choice':{'type':'function','function':{'name':'read_file'}},'temperature':0,'max_tokens':128,'stream':False})
 calls=first.get('tool_calls',[]);checks['structured_tool_call']=len(calls)==1
 if not checks['structured_tool_call']:raise ValueError('Expected exactly one structured tool call')
 item=calls[0];fn=item['function'];arguments=fn['arguments'];arguments=json.loads(arguments) if isinstance(arguments,str) else arguments
 checks['correct_tool_and_path']=fn['name']=='read_file' and arguments=={'path':'input.txt'}
 if not checks['correct_tool_and_path']:raise ValueError('Tool name or isolated path does not match')
 result=fixture.read_text(encoding='utf-8').strip();messages.extend([first,{'role':'tool','tool_call_id':item['id'],'content':result}])
 last=call({'model':a.model,'messages':messages,'temperature':0,'max_tokens':128,'stream':False})
 answer=last.get('content') or '';checks['final_answer_exact']=answer.strip()==marker
 checks['fixture_unchanged']=hashlib.sha256(fixture.read_bytes()).hexdigest()==hashlib.sha256((marker+'\n').encode()).hexdigest()
except Exception as exc:error=type(exc).__name__+': '+str(exc)
out={'new_reproduction_helper':True,'model':a.model,'checks':checks,'passed':bool(checks) and all(checks.values()) and error is None,'error':error,'calls':records}
(case/'result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':out['passed'],'checks':checks,'result_file':str(case/'result.json')}))
raise SystemExit(0 if out['passed'] else 1)
