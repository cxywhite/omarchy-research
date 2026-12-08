"""Synthetic protocol/fault service. No real credentials or external requests."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import json, socket, threading, time

MARKER = "OMARCHY_PROTOCOL_OK"
KEY = "synthetic-fixture-not-a-real-key"

class MockProvider:
    def __init__(self, scenario="baseline"):
        self.scenario = scenario
        self.events = []
        self.count = 0
        outer = self
        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *args): pass
            def do_CONNECT(self):
                outer.events.append({"action":"external_connect_denied","host":self.path.split(":")[0]})
                self.reply(403,{"error":"external traffic denied in synthetic test"})
            def do_GET(self):
                if self.path=="/__events": self.reply(200,outer.events);return
                if self.path=="/__stop":
                    self.reply(200,{"stopping":True})
                    threading.Thread(target=outer.server.shutdown,daemon=True).start();return
                outer.events.append({"action":"get","path":self.path[:120]})
                if self.path=="/v1/models":
                    self.reply(200,{"object":"list","data":[{"id":"gpt-4o","object":"model","created":1,"owned_by":"local-fixture"}]})
                else:self.reply(404,{"error":"no external metadata in fixture"})
            def reply(self,status,obj,headers=None):
                raw=json.dumps(obj).encode()
                self.send_response(status)
                self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(raw)))
                self.send_header("Connection","close")
                for k,v in (headers or {}).items():self.send_header(k,v)
                self.end_headers();self.wfile.write(raw)
                self.close_connection=True
            def do_POST(self):
                size=int(self.headers.get("Content-Length","0"))
                if size>4*1024*1024:self.reply(413,{"error":"size limit"});return
                raw=self.rfile.read(size)
                try:body=json.loads(raw)
                except Exception:self.reply(400,{"error":"invalid json"});return
                outer.count+=1
                i=outer.count
                auth=self.headers.get("Authorization","") == "Bearer "+KEY or self.headers.get("x-api-key","") == KEY
                record={"request":i,"path":self.path,"synthetic_auth":auth,"stream":bool(body.get("stream")),"model":body.get("model"),"tool_count":len(body.get("tools",[]))}
                outer.events.append(record)
                if not auth:
                    record["status"]=401;self.reply(401,{"error":{"type":"authentication_error","message":"synthetic key required"}});return
                if self.path.split("?")[0] not in ["/v1/responses","/v1/chat/completions","/v1/messages"]:
                    record["status"]=404;self.reply(404,{"error":"unsupported fixture route"});return
                scenario=outer.scenario
                if scenario=="401" or (i==1 and scenario in ["503","429"]):
                    status=int(scenario);record["status"]=status
                    self.reply(status,{"error":{"type":"authentication_error" if status==401 else "rate_limit_error" if status==429 else "overloaded_error","message":"synthetic injected failure"}}, {"Retry-After":"0"});return
                if i==1 and scenario=="disconnect":
                    record["status"]="connection_closed"
                    self.close_connection=True
                    self.connection.shutdown(socket.SHUT_RDWR);self.connection.close();return
                record["status"]=200
                if any(t.get("function",{}).get("name")=="bash" for t in body.get("tools",[])):
                    seen_tool=any(m.get("role")=="tool" for m in body.get("messages",[]))
                    command="echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT" if seen_tool else "printf 'OMARCHY_PROTOCOL_OK\\n'"
                    tool={"id":"call_fixture_"+str(i),"type":"function","function":{"name":"bash","arguments":json.dumps({"command":command})}}
                    outer.events.append({"fixture_command":command,"request":i})
                    self.reply(200,{"id":"chatcmpl_fixture_"+str(i),"object":"chat.completion","created":1,"model":body.get("model"),"choices":[{"index":0,"message":{"role":"assistant","content":"Execute the isolated fixture action.","tool_calls":[tool]},"finish_reason":"tool_calls"}],"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}})
                    return
                if "/responses" in self.path:
                    msg={"id":"msg_fixture","type":"message","status":"completed","role":"assistant","content":[{"type":"output_text","text":MARKER,"annotations":[]}]}
                    completed={"id":"resp_fixture","object":"response","created_at":1,"status":"completed","model":body.get("model","fixture"),"output":[msg],"usage":{"input_tokens":10,"output_tokens":5,"total_tokens":15},"error":None}
                    events=[("response.created",{"response":dict(completed,status="in_progress",output=[])}),("response.output_item.added",{"output_index":0,"item":dict(msg,status="in_progress",content=[])}),("response.content_part.added",{"item_id":"msg_fixture","output_index":0,"content_index":0,"part":{"type":"output_text","text":"","annotations":[]}}),("response.output_text.delta",{"item_id":"msg_fixture","output_index":0,"content_index":0,"delta":MARKER}),("response.output_text.done",{"item_id":"msg_fixture","output_index":0,"content_index":0,"text":MARKER}),("response.content_part.done",{"item_id":"msg_fixture","output_index":0,"content_index":0,"part":msg["content"][0]}),("response.output_item.done",{"output_index":0,"item":msg}),("response.completed",{"response":completed})]
                    stream=[("event: "+typ+"\ndata: "+json.dumps({"type":typ,"sequence_number":n,**payload})+"\n\n").encode() for n,(typ,payload) in enumerate(events)]
                elif "/messages" in self.path:
                    completed={"id":"msg_fixture","type":"message","role":"assistant","model":body.get("model","fixture"),"content":[{"type":"text","text":MARKER}],"stop_reason":"end_turn","stop_sequence":None,"usage":{"input_tokens":10,"output_tokens":5}}
                    events=[("message_start",{"message":dict(completed,content=[],stop_reason=None)}),("content_block_start",{"index":0,"content_block":{"type":"text","text":""}}),("content_block_delta",{"index":0,"delta":{"type":"text_delta","text":MARKER}}),("content_block_stop",{"index":0}),("message_delta",{"delta":{"stop_reason":"end_turn","stop_sequence":None},"usage":{"output_tokens":5}}),("message_stop",{})]
                    stream=[("event: "+typ+"\ndata: "+json.dumps({"type":typ,**payload})+"\n\n").encode() for typ,payload in events]
                else:
                    completed={"id":"chatcmpl_fixture","object":"chat.completion","created":1,"model":body.get("model","fixture"),"choices":[{"index":0,"message":{"role":"assistant","content":MARKER},"finish_reason":"stop"}],"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}}
                    chunks=[{"id":"chatcmpl_fixture","object":"chat.completion.chunk","created":1,"model":body.get("model","fixture"),"choices":[{"index":0,"delta":{"role":"assistant","content":MARKER},"finish_reason":None}]},{"id":"chatcmpl_fixture","object":"chat.completion.chunk","created":1,"model":body.get("model","fixture"),"choices":[{"index":0,"delta":{},"finish_reason":"stop"}],"usage":completed["usage"]}]
                    stream=[("data: "+json.dumps(v)+"\n\n").encode() for v in chunks]+[b"data: [DONE]\n\n"]
                if not body.get("stream"):
                    self.reply(200,completed);return
                data=b"".join(stream)
                if i==1 and scenario=="stream_eof":data=b"".join(stream[:1])
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.send_header("Content-Length",str(len(data)))
                self.send_header("Connection","close")
                self.end_headers();self.wfile.write(data);self.wfile.flush();self.close_connection=True
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.url="http://127.0.0.1:"+str(self.server.server_port)
    def __enter__(self):
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();return self
    def __exit__(self,*args):
        self.server.shutdown();self.server.server_close();self.thread.join(timeout=2)

if __name__=="__main__":
    import os,pathlib
    ROOT=pathlib.Path(__file__).resolve().parent
    from lab import write
    eventfile=ROOT/'evidence/provider-events.jsonl'
    write(eventfile,'')
    class Events(list):
        def append(self,value):
            super().append(value)
            with eventfile.open('a') as f:f.write(json.dumps(value)+'\n')
    provider=MockProvider()
    provider.events=Events()
    write(ROOT/'evidence/provider-ready.json',json.dumps({'url':provider.url,'pid':os.getpid()}))
    try:provider.server.serve_forever()
    finally:provider.server.server_close()
