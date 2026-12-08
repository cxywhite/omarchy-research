"""Local deterministic model endpoint for CLI integration and fault tests."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
import json, os, threading, time
ROOT=Path('/var/tmp/omarchy-agent-supplement-20261202-02')
KEY='synthetic-fixture-not-a-real-key'
MARKER='OMARCHY_SUPPLEMENT_OK'

class Provider:
    def __init__(self):
        self.events=[]
        self.counts={}
        self.modes={}
        self.steps={}
        self.lock=threading.Lock()
        outer=self
        class Handler(BaseHTTPRequestHandler):
            protocol_version='HTTP/1.1'
            def log_message(self,*args):pass
            def raw(self,status,data,kind='application/json',headers=None):
                self.send_response(status)
                self.send_header('Content-Type',kind)
                self.send_header('Content-Length',str(len(data)))
                self.send_header('Connection','close')
                for k,v in (headers or {}).items():self.send_header(k,v)
                self.end_headers()
                try:self.wfile.write(data);self.wfile.flush()
                except (BrokenPipeError,ConnectionResetError):pass
                self.close_connection=True
            def reply(self,status,value,headers=None):self.raw(status,json.dumps(value).encode(),headers=headers)
            def do_CONNECT(self):self.reply(403,{'error':'External traffic disabled for this synthetic fixture'})
            def do_GET(self):
                parsed=urlsplit(self.path);query=parse_qs(parsed.query)
                if parsed.path=='/__events':
                    name=query.get('case',[None])[0]
                    self.reply(200,[e for e in outer.events if name is None or e.get('case')==name]);return
                if parsed.path=='/__scenario':
                    name=query['case'][0];mode=query['mode'][0]
                    if mode not in ['baseline','tools','401','429_once','timeout_once','malformed_once']:self.reply(400,{});return
                    outer.modes[name]=mode;outer.counts[name]=0;outer.steps[name]=0
                    self.reply(200,{'case':name,'mode':mode});return
                if parsed.path=='/__stop':
                    self.reply(200,{'stopping':True})
                    threading.Thread(target=outer.server.shutdown,daemon=True).start();return
                if parsed.path.endswith('/models'):
                    self.reply(200,{'object':'list','data':[{'id':'gpt-4o','object':'model','owned_by':'synthetic-fixture'}]});return
                self.reply(404,{'error':'No external metadata in fixture'})
            def do_POST(self):
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=4*1024*1024:self.reply(413,{});return
                body=json.loads(self.rfile.read(length))
                parts=urlsplit(self.path).path.strip('/').split('/')
                if len(parts)<4 or parts[0]!='case':self.reply(404,{'error':'Expected /case/NAME/SCENARIO/v1 route'});return
                name,route_mode=parts[1:3]
                mode=outer.modes.get(name,route_mode)
                with outer.lock:
                    number=outer.counts.get(name,0)+1;outer.counts[name]=number
                event={'case':name,'scenario':mode,'request':number,'path':self.path,'synthetic_auth':self.headers.get('Authorization')=='Bearer '+KEY,'body':body}
                outer.events.append(event)
                def record(status):
                    event['status']=status
                    with outer.lock,(ROOT/'evidence/provider-requests.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')
                if not event['synthetic_auth'] or mode=='401':
                    record(401);self.reply(401,{'error':{'type':'authentication_error','message':'Synthetic authentication failure'}});return
                if mode=='429_once' and number==1:
                    record(429);self.reply(429,{'error':{'type':'rate_limit_error','message':'Synthetic retryable rate limit'}},{'Retry-After':'0'});return
                if mode=='timeout_once' and number==1:time.sleep(12)
                if mode=='malformed_once' and number==1:
                    record('malformed_200');self.raw(200,b'{not-valid-json');return
                if not self.path.endswith('/chat/completions'):
                    record(404);self.reply(404,{'error':'Only the configured chat completions protocol is enabled'});return
                message={'role':'assistant','content':MARKER}
                finish='stop'
                if mode=='tools':
                    step=outer.steps.get(name,0)
                    names=['read_test_log','check_test_config','write_test_summary']
                    target=names[step] if step<len(names) else None
                    tools=body.get('tools',[])
                    selected=next((t.get('function',{}).get('name') for t in tools if target and t.get('function',{}).get('name','').endswith(target)),None)
                    arguments={'summary':'Synthetic configuration checked.'} if target=='write_test_summary' else {}
                    if target and not selected:
                        selected=next((t.get('function',{}).get('name') for t in tools if t.get('function',{}).get('name')=='use_mcp_tool'),None)
                        if selected:arguments={'server_name':'fixture','tool_name':target,'arguments':arguments}
                    if selected:
                        call={'id':'call_fixture_'+str(step),'type':'function','function':{'name':selected,'arguments':json.dumps(arguments)}}
                        message={'role':'assistant','content':'Run the next isolated fixture tool.','tool_calls':[call]}
                        finish='tool_calls';outer.steps[name]=step+1
                        event['fixture_tool_call']=call
                    elif target:event['expected_tool_not_advertised']=target
                record(200)
                common={'id':'chatcmpl_fixture_'+str(number),'object':'chat.completion','created':1,'model':body.get('model','fixture-model')}
                usage={'prompt_tokens':10,'completion_tokens':5,'total_tokens':15}
                if not body.get('stream'):
                    self.reply(200,dict(common,choices=[{'index':0,'message':message,'finish_reason':finish}],usage=usage));return
                delta=dict(message)
                if 'tool_calls' in delta:delta['tool_calls']=[dict(delta['tool_calls'][0],index=0)]
                chunks=[dict(common,object='chat.completion.chunk',choices=[{'index':0,'delta':delta,'finish_reason':None}]),dict(common,object='chat.completion.chunk',choices=[{'index':0,'delta':{},'finish_reason':finish}],usage=usage)]
                data=b''.join(('data: '+json.dumps(c)+'\n\n').encode() for c in chunks)+b'data: [DONE]\n\n'
                self.raw(200,data,'text/event-stream')
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.server.daemon_threads=True
        self.url='http://127.0.0.1:'+str(self.server.server_port)

if __name__=='__main__':
    from lab import write
    provider=Provider()
    write(ROOT/'evidence/provider-requests.jsonl','')
    write(ROOT/'evidence/provider-ready.json',json.dumps({'url':provider.url,'pid':os.getpid()}))
    try:provider.server.serve_forever()
    finally:provider.server.server_close()
