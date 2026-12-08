"""Experimental descriptor-based real CLI runner for isolated integration cases."""
import argparse,json,os,pathlib
ROOT=pathlib.Path('/var/tmp/omarchy-agent-supplement-20261202-02')
def build_argv(description,prompt=None):
    if set(description)!={'name','interactive','prompted'}:raise ValueError('Unexpected descriptor fields')
    if not isinstance(description['name'],str) or not description['name']:raise ValueError('Missing name')
    template=description['prompted'] if prompt is not None else description['interactive']
    if not isinstance(template,list) or not template or any(not isinstance(t,str) for t in template):raise ValueError('Expected an argv array')
    if sum(t.count('{prompt}') for t in description['prompted'])!=1:raise ValueError('Expected one prompt slot')
    if any('{prompt}' in t for t in description['interactive']):raise ValueError('Default argv cannot require a prompt')
    return [token.replace('{prompt}',prompt if prompt is not None else '') for token in template]
parser=argparse.ArgumentParser()
parser.add_argument('--descriptor',required=True)
parser.add_argument('--prompt')
args=parser.parse_args()
path=pathlib.Path(args.descriptor).resolve()
if not path.is_relative_to(ROOT/'cases'):raise ValueError('Descriptor must belong to the isolated cases')
if not pathlib.Path.cwd().resolve().is_relative_to(ROOT/'cases'):raise ValueError('Working directory outside isolated cases')
description=json.loads(path.read_text());argv=build_argv(description,args.prompt)
exe=pathlib.Path(argv[0]).resolve()
if not exe.is_relative_to(ROOT) or not exe.is_file():raise ValueError('Expected a verified isolated executable')
print('ADAPTER_ARGV '+json.dumps({'agent':description['name'],'argv':argv}),flush=True)
os.execvpe(str(exe),argv,dict(os.environ))
