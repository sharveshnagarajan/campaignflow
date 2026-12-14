import { spawn } from 'node:child_process';
import { mkdtemp, rm, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
const dir = await mkdtemp(join(tmpdir(), 'campaignflow-'));
const env = { ...process.env, DATABASE_URL: 'sqlite:///' + dir + '/test.sqlite3' };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const children = [];
function launch(cmd,args) { const p=spawn(cmd,args,{env,stdio:'ignore'}); children.push(p); return p; }
async function wait(fn) { for(let i=0;i<100;i++){try{const v=await fn();if(v)return v;}catch{} await sleep(100);} throw Error('Timed out'); }
let ws;
try {
 const migration=launch('.venv/bin/alembic',['-c','backend/alembic.ini','upgrade','head']);
 assert.equal(await new Promise(r=>migration.on('exit',r)),0);
 launch('.venv/bin/python',['-m','uvicorn','backend.app:app','--host','127.0.0.1','--port','8765']);
 await wait(async()=> (await fetch('http://127.0.0.1:8765/api/v1/health')).ok);
 launch(process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless','--disable-gpu','--no-first-run','--remote-debugging-port=0','--user-data-dir='+dir+'/chrome','about:blank']);
 const port=await wait(async()=> (await readFile(dir+'/chrome/DevToolsActivePort','utf8')).split('\n')[0]);
 const pages=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();
 ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
 await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
 let seq=0; const pending=new Map(); let prompts=[];
 ws.onmessage=({data})=>{const m=JSON.parse(data);if(m.id){const p=pending.get(m.id);pending.delete(m.id);if(p) m.error?p.reject(Error(m.error.message)):p.resolve(m.result);} if(m.method==='Page.javascriptDialogOpening') send('Page.handleJavaScriptDialog',{accept:true,promptText:prompts.shift()||''});};
 function send(method,params={}){return new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));});}
 async function js(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
 const ready=()=>wait(()=>js("document.querySelector('#notice')?.textContent==='Ready'"));
 async function fill(form,data,button){await js(`(()=>{const f=document.querySelector(${JSON.stringify(form)});for(const [k,v] of Object.entries(${JSON.stringify(data)}))f.elements[k].value=v;f.querySelector(${JSON.stringify(button||'button')}).click()})()`);await ready();}
 async function click(selector,label){await js(`[...document.querySelectorAll(${JSON.stringify(selector)})].find(b=>b.textContent===${JSON.stringify(label)}).click()`);await ready();}
 await send('Page.enable');await send('Page.navigate',{url:'http://127.0.0.1:8765/workspace/'});
 await wait(()=>js("!!document.querySelector('#register') && document.readyState==='complete'"));
 const account={email:'alpha@example.test',password:'fictional-password-123'};
 await fill('#login',account,'#register');
 assert.equal(await js("document.querySelector('#workspace').hidden"),false);
 await fill('#organization',{name:'Alpha',slug:'alpha'});
 await fill('#brand',{name:'North'});
 await fill('#campaign',{brand_id:'1',title:'Summer',slug:'summer'});
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/Summer/);
 prompts=['North revised'];await click('#brand-list button','Edit');
 assert.match(await js("document.querySelector('#brand-list').textContent"),/North revised/);
 prompts=['Winter','winter'];await click('#campaign-list button','Edit');
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/Winter/);
 await click('#campaign-list button','Page builder');
 await click('#add-block','Add block');
 await js("document.querySelector('#blocks textarea').value='Safe <img src=x onerror=alert(1)>';document.querySelector('#blocks textarea').dispatchEvent(new Event('input'))");
 assert.equal(await js("document.querySelector('#preview img')===null"),true);
 await click('#save-content','Save content');
 await click('#close-builder','Close editor');
 await click('#campaign-list button','Page builder');
 assert.match(await js("document.querySelector('#preview').textContent"),/Safe <img/);
 await click('#quality-report','Check saved quality');
 assert.match(await js("document.querySelector('#findings').textContent"),/Blocked/);
 await js("document.querySelector('#block-type').value='text'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[1].value='Description';document.querySelectorAll('#blocks textarea')[1].dispatchEvent(new Event('input'))");
 await js("document.querySelector('#block-type').value='cta'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[2].value='Explore';document.querySelectorAll('#blocks textarea')[2].dispatchEvent(new Event('input'));document.querySelector('#blocks input').value='https://example.test';document.querySelector('#blocks input').dispatchEvent(new Event('input'))");
 await click('#save-content','Save content');
 await click('#quality-report','Check saved quality');
 assert.match(await js("document.querySelector('#findings').textContent"),/Ready for review/);
 await click('#restore-content','Restore revision');
 await click('#close-builder','Close editor');
 await click('#campaign-list button','Submit for review');
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/in_review/);
 await click('#campaign-list button','Return to draft');
 await click('#campaign-list button','Submit for review');
 await click('#campaign-list button','Approve');
 assert.equal((await fetch('http://127.0.0.1:8765/p/alpha/winter')).status,404);
 await click('#campaign-list button','Publish');
 const publicUrl='http://127.0.0.1:8765/p/alpha/winter';
 const published=await fetch(publicUrl);
 assert.equal(published.status,200);
 assert.match(await published.text(),/&lt;img/);
 await click('#campaign-list button','Unpublish');
 assert.equal((await fetch(publicUrl)).status,404);
 await click('#logout','Sign out');
 await fill('#login',{email:'beta@example.test',password:account.password},'#register');
 await fill('#organization',{name:'Beta',slug:'beta'});
 assert.equal(await js("document.querySelector('#campaign-count').textContent"),'0');
 await click('#logout','Sign out');
 await fill('#login',account);
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/Winter/);
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 assert.equal(await js('document.documentElement.scrollWidth <= innerWidth'),true);
 await click('#logout','Sign out');
 assert.equal(await js("document.querySelector('#workspace').hidden"),true);
 console.log('PASS: real Chrome registration, login, organization, brand/campaign create and edit, review, return, logout, tenant UI isolation, mobile overflow');
} finally {ws?.close();for(const p of children)p.kill();await sleep(1000);await rm(dir,{recursive:true,force:true});}
