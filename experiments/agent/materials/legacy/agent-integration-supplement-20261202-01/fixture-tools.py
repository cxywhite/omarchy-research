"""Small stdio MCP fixture for isolated Agent integration experiments."""
from pathlib import Path
import argparse, json, sys

TOOLS = [
    {'name':'read_test_log','description':'Read only the synthetic log in this fixture.','inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
    {'name':'check_test_config','description':'Check only the synthetic configuration in this fixture.','inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
    {'name':'write_test_summary','description':'Create a new result file in this fixture without overwriting existing content.','inputSchema':{'type':'object','properties':{'summary':{'type':'string','maxLength':2000}},'required':['summary'],'additionalProperties':False}},
]

def execute(root, name, arguments):
    if name == 'read_test_log':
        if arguments: raise ValueError('This tool accepts no arguments')
        result = {'marker':'FIXTURE_TOOL_LOG','text':(root/'input.log').read_text(encoding='utf-8')}
    elif name == 'check_test_config':
        if arguments: raise ValueError('This tool accepts no arguments')
        value=json.loads((root/'input-config.json').read_text(encoding='utf-8'))
        result={'marker':'FIXTURE_TOOL_CONFIG','valid':value=={'theme':'dark','scale':1.25},'configuration':value}
    elif name == 'write_test_summary':
        if set(arguments) != {'summary'} or not isinstance(arguments['summary'],str) or len(arguments['summary'])>2000:
            raise ValueError('Expected a summary string of at most 2000 characters')
        value={'marker':'FIXTURE_TOOL_SUMMARY','summary':arguments['summary']}
        output=root/'summary.json'
        if output.exists():
            if json.loads(output.read_text(encoding='utf-8'))!=value: raise ValueError('Existing summary preserved; choose a fresh fixture')
        else:
            with output.open('x',encoding='utf-8',newline='\n') as stream:json.dump(value,stream,ensure_ascii=False,indent=2)
        assert json.loads(output.read_text(encoding='utf-8'))==value
        result=value
    else:
        raise ValueError('Unknown tool')
    with (root/'tool-calls.jsonl').open('a',encoding='utf-8') as stream:
        stream.write(json.dumps({'tool':name,'arguments':arguments,'result':result},ensure_ascii=False)+'\n')
    return {'content':[{'type':'text','text':json.dumps(result,ensure_ascii=False)}],'isError':False}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',required=True)
    args=parser.parse_args()
    root=Path(args.root).resolve(strict=True)
    owner=json.loads((root/'fixture-owner.json').read_text(encoding='utf-8'))
    if owner!={'purpose':'omarchy-supplement-test','synthetic':True}:raise ValueError('Expected an owned synthetic fixture')
    for line in sys.stdin:
        request=json.loads(line)
        if 'id' not in request:continue
        method=request.get('method')
        params=request.get('params',{})
        try:
            if method=='initialize':result={'protocolVersion':params.get('protocolVersion','2025-03-26'),'capabilities':{'tools':{}},'serverInfo':{'name':'omarchy-fixture-tools','version':'1.0.0'}}
            elif method=='ping':result={}
            elif method=='tools/list':result={'tools':TOOLS}
            elif method=='tools/call':result=execute(root,params['name'],params.get('arguments',{}))
            else:raise ValueError('Unknown method')
            response={'jsonrpc':'2.0','id':request['id'],'result':result}
        except (ValueError,KeyError) as error:
            response={'jsonrpc':'2.0','id':request['id'],'error':{'code':-32602,'message':str(error)}}
        print(json.dumps(response,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
