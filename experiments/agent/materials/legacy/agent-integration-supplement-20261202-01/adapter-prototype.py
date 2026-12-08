"""Configuration-driven argv construction; experimental, not an Omarchy feature."""
from pathlib import Path
import argparse,json,sys

def build_argv(description,prompt=None):
    required={'name','interactive','prompted'}
    if set(description)!=required:raise ValueError('Unexpected descriptor fields')
    if not isinstance(description['name'],str) or not description['name']:raise ValueError('Missing name')
    template=description['prompted'] if prompt else description['interactive']
    if not isinstance(template,list) or not template or any(not isinstance(t,str) for t in template):raise ValueError('Expected an argv array')
    if sum(t.count('{prompt}') for t in description['prompted'])!=1:raise ValueError('Expected exactly one prompt slot')
    if any('{prompt}' in t for t in description['interactive']):raise ValueError('Interactive argv cannot require a prompt')
    return [token.replace('{prompt}',prompt or '') for token in template]

def main():
    parser=argparse.ArgumentParser(description='Print argv from a test descriptor; no child process is executed.')
    parser.add_argument('--descriptor',required=True)
    parser.add_argument('--prompt')
    args=parser.parse_args()
    value=json.loads(Path(args.descriptor).read_text(encoding='utf-8'))
    print(json.dumps({'agent':value['name'],'argv':build_argv(value,args.prompt)},ensure_ascii=True))

if __name__=='__main__':main()
