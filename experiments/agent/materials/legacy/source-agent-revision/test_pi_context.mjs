import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';

const root = '/workspace/deliverables/2026-12-03/tmp/source-agent-revision';
const source = '/workspace/research-basecamp-omarchy-20261130/default/agents/pi/lib';
const files = ['html-to-markdown.ts','web-search.ts'];
const hashes = Object.fromEntries(files.map(n => [n,createHash('sha256').update(fs.readFileSync(path.join(source,n))).digest('hex')]));
const html = await import(pathToFileURL(path.join(source,files[0])).href);
const search = await import(pathToFileURL(path.join(source,files[1])).href);
const cases = [];
function check(name,passed,details={}) { cases.push({id:`P${String(cases.length+1).padStart(3,'0')}`,name,passed:!!passed,...details}); }
const input = '<html><head><title>Agent &amp; OS</title><style>STYLE_NOISE</style></head><body><nav>NAV_NOISE</nav><main><h1>System knowledge</h1><p>'+('Relevant configuration fact. '.repeat(12))+'</p><a href="/docs">Guide</a><pre><code>state = 1;</code></pre><script>SCRIPT_NOISE</script></main><footer>FOOTER_NOISE</footer></body></html>';
const output=html.htmlToMarkdown(input,'https://example.invalid/base');
check('retain content and resolve links',output.includes('# System knowledge')&&output.includes('[Guide](https://example.invalid/docs)')&&output.includes('state = 1;'));
check('drop script style navigation footer',!['SCRIPT_NOISE','STYLE_NOISE','NAV_NOISE','FOOTER_NOISE'].some(x=>output.includes(x)),{inputBytes:Buffer.byteLength(input),outputBytes:Buffer.byteLength(output),output});
check('decode page title',html.titleOf(input)==='Agent & OS');
check('keep markdown table',html.htmlToMarkdown('<table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>').includes('| --- | --- |'));
check('parse JSON response',search.parseMcpResponse('{"result":{"ok":true}}','application/json').result.ok);
check('parse SSE response',search.parseMcpResponse('event: message\ndata: {"result":{"ok":true}}\n\ndata: [DONE]\n\n','text/event-stream').result.ok);
let rejected=false;try{search.buildSearxngUrl('file:///synthetic','q');}catch{rejected=true;}
check('reject non-http search endpoint',rejected);
const synthetic='fixture-value+/only';
const cleaned=search.sanitizeError(`${synthetic} ${encodeURIComponent(synthetic)}`,[synthetic]);
check('redact synthetic error value',cleaned==='[REDACTED] [REDACTED]');
let calls=[];
globalThis.fetch=async (url,options={})=>{
  calls.push({url:String(url),body:options.body?JSON.parse(options.body):null});
  const data={results:[{title:'Fixture',url:'https://example.invalid/doc',content:'Synthetic content'}],web:{results:[{title:'Fixture',url:'https://example.invalid/doc',description:'Synthetic content'}]},result:{content:[{type:'text',text:'Title: Fixture\nURL: https://example.invalid/doc'}]}};
  return new Response(JSON.stringify(data),{status:200,headers:{'content-type':'application/json'}});
};
for(const [name,env] of [
 ['searxng',{SEARXNG_URL:'https://example.invalid/',TAVILY_API_KEY:'fixture',BRAVE_API_KEY:'fixture'}],
 ['tavily',{TAVILY_API_KEY:'fixture',BRAVE_API_KEY:'fixture'}],
 ['brave',{BRAVE_API_KEY:'fixture'}],
 ['exa',{EXA_API_KEY:'fixture'}],
 ['exa-free',{}]
]){
  calls=[];
  const result=await search.runSearch({query:'test query',signal:new AbortController().signal,env});
  check('backend selection '+name,result.backend===name&&result.resultCount===1&&calls.length===1,{backend:result.backend,requestCount:calls.length});
}
for(const [inputCount,expected] of [[100,20],[-5,1]]){
  calls=[];
  await search.runSearch({query:'test',numResults:inputCount,signal:new AbortController().signal,env:{}});
  check('clamp requested results '+inputCount,calls[0].body.params.arguments.numResults===expected,{requested:inputCount,sent:calls[0].body.params.arguments.numResults});
}
calls=[];rejected=false;
try{await search.runSearch({query:'  ',signal:new AbortController().signal,env:{}});}catch{rejected=true;}
check('empty query rejected before request',rejected&&calls.length===0);
check('source files unchanged',files.every(n=>createHash('sha256').update(fs.readFileSync(path.join(source,n))).digest('hex')===hashes[n]));
const results={date:'2026-12-03',sourceCommit:'58a8c6aec092c4dd92fce019d941d0dc63794209',scope:'Unmodified upstream Omarchy pure TypeScript functions; all HTTP responses mocked in memory; no network or real credentials',sourceHashes:hashes,total:cases.length,passed:cases.filter(x=>x.passed).length,cases};
fs.writeFileSync(path.join(root,'pi-context-results.json'),JSON.stringify(results,null,2),{flag:'wx'});
console.log(JSON.stringify({total:results.total,passed:results.passed,failed:cases.filter(x=>!x.passed),htmlBytes:{before:Buffer.byteLength(input),after:Buffer.byteLength(output)}}));
