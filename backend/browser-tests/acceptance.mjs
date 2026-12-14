import { spawn } from 'node:child_process';
import { mkdtemp, rm, readFile, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
const dir = await mkdtemp(join(tmpdir(), 'campaignflow-'));
const env = { ...process.env, CF_TEST_MAIL:'1', CF_REQUIRE_VERIFIED:'1', CF_COOKIE_SESSIONS:'0', DATABASE_URL: 'sqlite:///' + dir + '/test.sqlite3' };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const children = [];
function launch(cmd,args) { const p=spawn(cmd,args,{env,stdio:'ignore'}); children.push(p); return p; }
async function wait(fn) { for(let i=0;i<100;i++){try{const v=await fn();if(v)return v;}catch{} await sleep(100);} throw Error('Timed out'); }
let ws;
try {
 const migration=launch('.venv/bin/alembic',['-c','backend/alembic.ini','upgrade','head']);
 assert.equal(await new Promise(r=>migration.on('exit',r)),0);
 const server=spawn('.venv/bin/python',['backend/browser-tests/server.py'],{env,stdio:['ignore','ignore','inherit','pipe']});
 children.push(server);
 const codes=[];
 const {createInterface}=await import('node:readline');
 createInterface({input:server.stdio[3]}).on('line',code=>codes.push(code));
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
 async function capture(name) {
   if (process.env.CF_CAPTURE_DEMO !== '1') return;
   await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
   const section={editor:'#builder',workspace:'#campaigns',analytics:'#analytics'}[name];
   await js(`document.querySelector('${section}').scrollIntoView({block:'start'})`);
   await sleep(500);
   const result=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
   await writeFile('docs/portfolio/screenshots/'+name+'.png',Buffer.from(result.data,'base64'));
 }
 const ready=()=>wait(()=>js("document.querySelector('#notice')?.textContent==='Ready'"));
 async function fill(form,data,button,expected){await js(`(()=>{const f=document.querySelector(${JSON.stringify(form)});for(const [k,v] of Object.entries(${JSON.stringify(data)}))f.elements[k].value=v;f.querySelector(${JSON.stringify(button||'button')}).click()})()`);if(expected) await wait(()=>js("document.querySelector('#notice').textContent.startsWith("+JSON.stringify(expected)+")")); else await ready();}
 async function click(selector,label){await js(`[...document.querySelectorAll(${JSON.stringify(selector)})].find(b=>b.textContent===${JSON.stringify(label)}).click()`);await ready();}
 await send('Page.enable');
 await send('Page.addScriptToEvaluateOnNewDocument',{source:`
   window.metrics = {lcp:null, layoutShiftSum:0};
   new PerformanceObserver(list => { for (const entry of list.getEntries()) window.metrics.lcp=entry.startTime; }).observe({type:'largest-contentful-paint',buffered:true});
   new PerformanceObserver(list => { for (const entry of list.getEntries()) if (!entry.hadRecentInput) window.metrics.layoutShiftSum+=entry.value; }).observe({type:'layout-shift',buffered:true});
 `});
 await send('Page.navigate',{url:'http://127.0.0.1:8765/workspace/'});
 await wait(()=>js("!!document.querySelector('#register') && document.readyState==='complete'"));
 await sleep(500);
 console.log('Initial workspace navigation',await js("({...window.metrics, loadMs:performance.getEntriesByType('navigation')[0].loadEventEnd})"));
 const account={email:'alpha@example.test',password:'fictional-password-123'};
 async function register(data) {
   await fill('#login',data,'#register','Email verification required');
   assert.equal(await js("document.querySelector('#help').open"),true);
   await wait(()=>codes.length);
   codes.shift();
   await fill('#request-code',{email:data.email},'button[value=verification]','Request accepted');
   await fill('#verify',{token:await wait(()=>codes.shift())},null,'Email verified');
   await fill('#login',data);
 }
 await register(account);
 assert.equal(await js("document.querySelector('#workspace').hidden"),false);
 assert.equal(await js("document.querySelectorAll('#workspace nav a[hidden]').length"),4);
 await fill('#organization',{name:'Alpha',slug:'alpha'});
 await js("(()=>{const canvas=document.createElement('canvas');canvas.width=20;canvas.height=20;const transfer=new DataTransfer();const bytes=Uint8Array.from(atob(canvas.toDataURL().split(',')[1]),c=>c.charCodeAt(0));transfer.items.add(new File([bytes],'test.png',{type:'image/png'}));document.querySelector('#media-file').files=transfer.files;})()");
 await click('#upload-media','Upload image');
 assert.match(await js("document.querySelector('#media-list').textContent"),/test.png/);
 await fill('#brand',{name:'North'});
 await js("document.querySelector('#brand-list select').value='1'");
 await click('#brand-list button','Set logo');
 assert.equal(await js("document.querySelector('#brand-list img').alt"),'North');
 assert.equal(await js("document.querySelector('#media-list img').complete"),true);
 await fill('#campaign',{brand_id:'1',title:'Summer',slug:'summer'});
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/Summer/);
 prompts=['North revised'];await click('#brand-list button','Edit');
 assert.match(await js("document.querySelector('#brand-list').textContent"),/North revised/);
 prompts=['Winter','winter'];await click('#campaign-list button','Edit');
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/Winter/);
 await click('#campaign-list button','Page builder');
 assert.equal(await js("document.activeElement.id"),'block-type');
 await click('#add-block','Add block');
 await js("document.querySelector('#blocks textarea').value='Safe <img src=x onerror=alert(1)>';document.querySelector('#blocks textarea').dispatchEvent(new Event('input'))");
 assert.equal(await js("document.querySelector('#preview img')===null"),true);
 await click('#save-content','Save content');
 await click('#close-builder','Close editor');
 assert.equal(await js("document.activeElement.textContent"),'Page builder');
 await click('#campaign-list button','Page builder');
 assert.equal(await js("document.activeElement.id"),'block-type');
 assert.match(await js("document.querySelector('#preview').textContent"),/Safe <img/);
 await click('#quality-report','Check saved quality');
 assert.match(await js("document.querySelector('#findings').textContent"),/Blocked/);
 await js("document.querySelector('#block-type').value='text'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[1].value='Description';document.querySelectorAll('#blocks textarea')[1].dispatchEvent(new Event('input'))");
 await js("document.querySelector('#block-type').value='cta'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[2].value='Explore';document.querySelectorAll('#blocks textarea')[2].dispatchEvent(new Event('input'));document.querySelector('#blocks input').value='https://example.test';document.querySelector('#blocks input').dispatchEvent(new Event('input'))");
 await js("document.querySelector('#block-type').value='enquiry'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[3].value='Contact us';document.querySelectorAll('#blocks textarea')[3].dispatchEvent(new Event('input'))");
 await js("document.querySelector('#block-type').value='image'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[4].value='Test image';document.querySelectorAll('#blocks textarea')[4].dispatchEvent(new Event('input'));var s=document.querySelector('#blocks select');s.value='1';s.dispatchEvent(new Event('change'))");
 assert.equal(await js("document.querySelector('#preview img').alt"),'Test image');
 await click('#save-content','Save content');
 await capture('editor');
 await click('#quality-report','Check saved quality');
 assert.match(await js("document.querySelector('#findings').textContent"),/Ready for review/);
 await click('#restore-content','Restore revision');
 await click('#close-builder','Close editor');
 assert.equal(await js("document.activeElement.textContent"),'Page builder');
 await click('#campaign-list button','Submit for review');
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/in_review/);
 await click('#campaign-list button','Return to draft');
 await click('#campaign-list button','Submit for review');
 await click('#campaign-list button','Approve');
 assert.equal((await fetch('http://127.0.0.1:8765/p/alpha/winter')).status,404);
 await click('#campaign-list button','Publish');
 await capture('workspace');
 await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:dir});
 await click('#campaign-list button','Export EDS HTML');
 const exported=await wait(()=>readFile(join(dir,'campaign.plain.html'),'utf8'));
 const decorated=await js(`(async()=>{
   const doc=new DOMParser().parseFromString(${JSON.stringify(exported)},'text/html');
   for (const name of ['banner','action','image','enquiry']){
     const mod=await import('/blocks/campaign-'+name+'/campaign-'+name+'.js');
     mod.default(doc.querySelector('.campaign-'+name));
   }
   return [doc.querySelector('.campaign-banner').getAttribute('aria-label'),
     doc.querySelector('a').rel,doc.querySelector('.campaign-enquiry').getAttribute('role'),
     doc.querySelectorAll('script,form,img').length];
 })()`);
 assert.match(decorated[0],/Safe <img/);
 assert.deepEqual(decorated.slice(1),['noopener noreferrer','region',0]);
 const publicUrl='http://127.0.0.1:8765/p/alpha/winter';
 const published=await fetch(publicUrl);
 assert.equal(published.status,200);
 assert.match(await published.text(),/&lt;img/);
 assert.equal((await fetch(publicUrl+'/assets/1')).status,200);
 await js(`fetch('${publicUrl}/enquiry',{method:'POST',body:new URLSearchParams({name:'Test Customer',email:'customer@example.test',message:'Interested',consent:'yes'})}).then(r=>r.status)`).then(status=>assert.equal(status,200));
 await click('#campaign-list button','Unpublish');
 assert.match(await js("document.querySelector('#lead-list').textContent"),/Test Customer/);
 await js("document.querySelector('#lead-list select').value='qualified'");
 await click('#lead-list button','Update lead');
 assert.match(await js("document.querySelector('#lead-list').textContent"),/qualified/);
 await js("document.querySelector('#analytics-filter').value='1';document.querySelector('#analytics-filter').dispatchEvent(new Event('change'))");
 assert.match(await js("document.querySelector('#analytics-report').textContent"),/Page views: 1 · Enquiries: 1/);
 assert.equal((await fetch(publicUrl)).status,404);
 await capture('analytics');
 await js("document.querySelector('#member-form input').value='private@example.test'");
 assert.equal(await js("[...document.querySelectorAll('input,select,textarea')].filter(el=>!el.labels?.length&&!el.getAttribute('aria-label')).length"),0);
 await click('#logout','Sign out');
 assert.equal(await js("document.querySelector('#member-form input').value"),'');
 assert.equal(await js("document.querySelector('#builder-title').textContent"),'');
 assert.equal(await js("document.querySelector('#lead-list').childElementCount"),0);
 assert.equal(await js("document.activeElement===document.querySelector('#login input')"),true);
 await register({email:'beta@example.test',password:account.password});
 await fill('#organization',{name:'Beta',slug:'beta'});
 assert.equal(await js("document.querySelector('#campaign-count').textContent"),'0');
 await click('#logout','Sign out');
 await fill('#login',account);
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/Winter/);
 await fill('#member-form',{email:'beta@example.test',role:'viewer'});
 assert.match(await js("document.querySelector('#member-list').textContent"),/beta@example.test/);
 assert.match(await js("document.querySelector('#audit-list').textContent"),/member_role_changed/);
 await click('#member-list button','Remove member');
 assert.doesNotMatch(await js("document.querySelector('#member-list').textContent"),/beta@example.test/);
 await click('#purge-leads','Delete older enquiries');
 for(const width of [1440,768,390]){
   await send('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:width<720});
   assert.equal(await js('document.documentElement.scrollWidth <= innerWidth'),true);
   assert.equal(await js("document.querySelectorAll('#workspace nav a[hidden]').length"),0);
 }
 assert.equal(await js('document.documentElement.scrollWidth <= innerWidth'),true);
 await click('#revoke-all','Sign out all sessions');
 assert.equal(await js("document.querySelector('#workspace').hidden"),true);
 await js("document.querySelector('#help').open=true");
 await fill('#request-code',{email:account.email},'button[value=recovery]','Request accepted');
 account.password='new-fictional-password-456';
 await fill('#recover',{token:await wait(()=>codes.shift()),password:account.password},null,'Password reset');
 assert.equal(await js("document.querySelector('#recover input').value"),'');
 await fill('#login',account);
 // Revoke via a second session and check how the workspace handles a real 401.
 const second=await fetch('http://127.0.0.1:8765/api/v1/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(account)});
 assert.equal(second.status,200);
 const revoked=await fetch('http://127.0.0.1:8765/api/v1/auth/revoke-all',{method:'POST',headers:{Authorization:'Bearer '+(await second.json()).access_token}});
 assert.equal(revoked.status,200);
 await js("document.querySelector('#export-leads').click()");
 await wait(()=>js("document.querySelector('#workspace').hidden && document.querySelector('#notice').textContent.includes('session expired')"));
 assert.equal(await js("document.querySelector('#lead-list').childElementCount"),0);
 await send('Page.navigate',{url:'http://127.0.0.1:8765/demo/eds/'});
 await wait(()=>js("document.documentElement.dataset.previewReady==='true'"));
 assert.equal(await js("document.querySelector('.campaign-banner').getAttribute('aria-label')"),'Summer collection');
 assert.equal(await js("document.querySelector('.campaign-action a').rel"),'noopener noreferrer');
 assert.equal(await js("document.querySelector('.campaign-enquiry').getAttribute('role')"),'region');
 assert.equal(await js(`(async()=>{const image=await import('/blocks/campaign-image/campaign-image.js');const b=document.querySelector('.campaign-image');b.append(document.createElement('img'));image.default(b);return b.querySelector('img').loading})()`),'lazy');
 assert.equal(await js(`(()=>{const filter=document.querySelector('.campaign-catalog select');filter.selectedIndex=1;filter.dispatchEvent(new Event('change'));return document.querySelector('.campaign-catalog article:not([hidden])').dataset.brand})()`),'North');
 assert.equal(await js("document.querySelector('.campaign-catalog [role=status]').textContent"),'1 campaigns available');
 console.log('PASS: verification, recovery, all five local EDS decorators');
 console.log('PASS: real Chrome registration, login, organization, brand/campaign create and edit, review, return, logout, tenant UI isolation, mobile overflow');
} finally {ws?.close();for(const p of children)p.kill();await sleep(1000);await rm(dir,{recursive:true,force:true});}
