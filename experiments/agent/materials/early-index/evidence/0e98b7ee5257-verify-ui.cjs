"use strict";
const fs=require('fs'),path=require('path'),cp=require('child_process'),crypto=require('crypto');
const root='/home/test-user/agent-tests/dsh-on-demand-20261201-01';
const app=path.join(root,'app','index.html'),evidence=path.join(root,'evidence');
const checks=[],requests=[],errors=[],downloads=[];
const save=(p,data)=>{fs.writeFileSync(p,data,{flag:'wx'});if(!fs.readFileSync(p).equals(Buffer.isBuffer(data)?data:Buffer.from(data)))throw Error('Write verification failed');};
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const before={html:hash(app),fixture:hash(path.join(root,'fixtures','sample-800x600.png'))};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const record=(name,pass,detail)=>{checks.push({name,pass:!!pass,detail});};
const profile=path.join(evidence,'browser-profile'),downloadDir=path.join(evidence,'downloads');
fs.mkdirSync(profile);fs.mkdirSync(downloadDir);
let chrome,ws,session,seq=0;const pending=new Map();let stderr='';
async function connect(url){
 ws=new WebSocket(url);
 await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result||{});}}
 else if(m.method==='Network.requestWillBeSent')requests.push(m.params.request.url);
 else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text);
 else if(m.method==='Browser.downloadWillBegin')downloads.push({guid:m.params.guid,name:m.params.suggestedFilename,state:'started'});
 else if(m.method==='Browser.downloadProgress'){const d=downloads.find(d=>d.guid===m.params.guid);if(d)d.state=m.params.state;}
 };
}
function send(method,params={},sid){
 return new Promise((resolve,reject)=>{const id=++seq;const timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout '+method));},20000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params,...(sid?{sessionId:sid}:{})}));});
}
async function evaluate(expression){
 const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},session);
 if(r.exceptionDetails)throw Error('Page evaluation failed '+JSON.stringify(r.exceptionDetails));
 return r.result.value;
}
async function waitFor(expression,ms=10000){
 const started=Date.now();while(Date.now()-started<ms){if(await evaluate(expression))return;await sleep(120);}throw Error('Condition timeout: '+expression);
}
const disabled="(()=>{const e=document.getElementById('downloadBtn');return !!e.disabled||e.hasAttribute('disabled')||e.getAttribute('aria-disabled')==='true'||(e.tagName==='A'&&!e.getAttribute('href'));})()";
async function choose(file){
 const d=await send('DOM.getDocument',{},session);
 const n=await send('DOM.querySelector',{nodeId:d.root.nodeId,selector:'#imageInput'},session);
 await send('DOM.setFileInputFiles',{nodeId:n.nodeId,files:[file]},session);
 await sleep(450);
}
async function width(value){
 await evaluate("(()=>{const e=document.getElementById('targetWidth');e.value="+JSON.stringify(value)+";e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));})()");
 await sleep(80);
}
async function resize(w,h){
 await width(String(w));await evaluate("document.getElementById('resizeBtn').click()");
 await waitFor("document.getElementById('previewCanvas').width==="+w+"&&document.getElementById('previewCanvas').height==="+h+"&&!"+disabled);
}
async function screenshot(name){
 const s=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:true},session);
 save(path.join(evidence,name),Buffer.from(s.data,'base64'));
}
async function main(){
 chrome=cp.spawn('/usr/bin/chromium',['--headless','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1','--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--disable-extensions','--disable-breakpad','--password-store=basic','--disable-features=Translate,MediaRouter,OptimizationHints','about:blank'],{stdio:['ignore','ignore','pipe']});
 chrome.stderr.on('data',d=>stderr+=d.toString());
 const started=Date.now();let match;
 while(!(match=stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/))){if(chrome.exitCode!==null)throw Error('Chromium exited '+chrome.exitCode+' '+stderr.slice(0,1800));if(Date.now()-started>20000)throw Error('Browser did not expose CDP');await sleep(150);}
 await connect(match[1]);
 await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:downloadDir,eventsEnabled:true});
 const target=await send('Target.createTarget',{url:'about:blank'});
 session=(await send('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await send('Page.enable',{},session);await send('Runtime.enable',{},session);await send('Network.enable',{},session);
 await send('Network.setBlockedURLs',{urls:['http://*','https://*']},session);
 await send('Emulation.setDeviceMetricsOverride',{width:1200,height:900,deviceScaleFactor:1,mobile:false},session);
 await send('Page.navigate',{url:'file://'+app},session);
 await waitFor("document.readyState==='complete'&&!!document.getElementById('imageInput')");
 const ids=await evaluate("['imageInput','targetWidth','resizeBtn','downloadBtn','previewCanvas','status','dimensions'].filter(id=>!document.getElementById(id))");
 record('required_controls',ids.length===0,ids);
 record('download_disabled_without_image',await evaluate(disabled));
 const original=path.join(root,'fixtures','sample-800x600.png');
 await choose(original);
 const loadInfo=await evaluate("({width:document.getElementById('targetWidth').value,dimensions:document.getElementById('dimensions').innerText})");
 record('load_png_and_default_size',loadInfo.width==='800'&&/800/.test(loadInfo.dimensions)&&/600/.test(loadInfo.dimensions),loadInfo);
 await resize(400,300);
 const pixels=await evaluate("(()=>{const c=document.getElementById('previewCanvas').getContext('2d');return [[100,75],[300,75],[100,225],[300,225]].map(p=>Array.from(c.getImageData(p[0],p[1],1,1).data));})()");
 const expected=[[35,108,204,255],[239,136,48,255],[48,165,112,255],[164,76,190,255]];
 record('resize_800x600_to_400x300',true,{width:400,height:300});
 record('preserve_four_color_regions',JSON.stringify(pixels)===JSON.stringify(expected),pixels);
 const data=await evaluate("document.getElementById('previewCanvas').toDataURL('image/png')");
 save(path.join(evidence,'preview-400x300.png'),Buffer.from(data.split(',')[1],'base64'));
 await screenshot('desktop.png');
 await evaluate("document.getElementById('downloadBtn').click()");
 const downStart=Date.now();while(!downloads.some(d=>d.state==='completed')&&Date.now()-downStart<15000)await sleep(100);
 const downloaded=downloads.find(d=>d.state==='completed');
 if(downloaded){
  const f=path.join(downloadDir,path.basename(downloaded.name)),buf=fs.readFileSync(f);
  const png=buf.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]));
  record('actual_png_download',png&&buf.readUInt32BE(16)===400&&buf.readUInt32BE(20)===300,{name:downloaded.name,bytes:buf.length,width:buf.readUInt32BE(16),height:buf.readUInt32BE(20)});
  record('download_contains_preview_pixels',buf.equals(Buffer.from(data.split(',')[1],'base64')));
  record('descriptive_download_filename',/sample-800x600/.test(downloaded.name)&&/400/.test(downloaded.name)&&/300/.test(downloaded.name),downloaded.name);
 }else record('actual_png_download',false,'No completed download event');
 await width('200');
 record('changing_width_invalidates_previous_export',await evaluate(disabled));
 for(const v of ['','0','-5','1.5','8193']){
  await width(v);await evaluate("document.getElementById('resizeBtn').click()");
  const state=await evaluate("({disabled:"+disabled+",status:document.getElementById('status').innerText})");
  record('reject_width_'+(v||'empty'),state.disabled&&state.status.trim().length>0,state);
 }
 await resize(1,1);record('minimum_width_rounds_height_to_one',true);
 for(const format of ['jpeg','webp']){
  const payload=await evaluate("(()=>{const c=document.createElement('canvas');c.width=80;c.height=60;const x=c.getContext('2d');x.fillStyle='#e5a53c';x.fillRect(0,0,80,60);return c.toDataURL('image/"+format+"');})()");
  const file=path.join(root,'fixtures','sample-80x60.'+(format==='jpeg'?'jpg':'webp'));
  save(file,Buffer.from(payload.split(',')[1],'base64'));
  await choose(file);
  const reset=await evaluate("({value:document.getElementById('targetWidth').value,disabled:"+disabled+"})");
  await resize(40,30);
  record('load_and_resize_'+format,reset.value==='80'&&reset.disabled,reset);
 }
 const tallData=await evaluate("(()=>{const c=document.createElement('canvas');c.width=100;c.height=300;return c.toDataURL('image/png');})()");
 const tallFile=path.join(root,'fixtures','tall-100x300.png');
 save(tallFile,Buffer.from(tallData.split(',')[1],'base64'));
 await choose(tallFile);await width('4000');await evaluate("document.getElementById('resizeBtn').click()");
 const tallState=await evaluate("({disabled:"+disabled+",status:document.getElementById('status').innerText})");
 record('reject_height_over_8192',tallState.disabled&&tallState.status.length>0,tallState);
 const corrupt=path.join(root,'fixtures','corrupt.png');save(corrupt,Buffer.from('synthetic invalid PNG'));
 await choose(corrupt);await sleep(300);
 const corruptState=await evaluate("({disabled:"+disabled+",status:document.getElementById('status').innerText})");
 record('corrupt_image_error',corruptState.disabled&&corruptState.status.length>0,corruptState);
 await choose(original);await resize(400,300);
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false},session);
 await sleep(150);
 const narrow=await evaluate("({scroll:document.documentElement.scrollWidth,viewport:innerWidth})");
 record('narrow_layout_no_horizontal_overflow',narrow.scroll<=narrow.viewport,narrow);
 await screenshot('narrow.png');
 record('no_external_page_requests',requests.every(u=>!/^https?:/.test(u)),requests);
 record('no_uncaught_javascript_errors',errors.length===0,errors);
}
(async()=>{
 try{await main();}catch(e){record('test_runner_completed',false,String(e.stack||e));}
 finally{
  record('original_html_unchanged',hash(app)===before.html);
  record('original_png_unchanged',hash(path.join(root,'fixtures','sample-800x600.png'))===before.fixture);
  const report={checks,passed:checks.filter(c=>c.pass).length,total:checks.length,all_pass:checks.every(c=>c.pass),browser:'Chromium in Omarchy VM',network_blocked:true,app_sha256:before.html,fixture_sha256:before.fixture};
  save(path.join(evidence,'browser-verification.json'),JSON.stringify(report,null,2));
  save(path.join(evidence,'chromium-stderr.txt'),stderr);
  console.log('BROWSER_RESULT '+JSON.stringify(report));
  if(ws&&ws.readyState===1){try{await send('Browser.close');}catch(e){}ws.close();}
  else if(chrome&&chrome.exitCode===null){chrome.kill('SIGTERM');}
 }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
