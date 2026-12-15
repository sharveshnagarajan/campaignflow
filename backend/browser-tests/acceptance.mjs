import { spawn } from 'node:child_process';
import { mkdtemp, rm, readFile, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
const dir = await mkdtemp(join(tmpdir(), 'campaignflow-'));
const env = { ...process.env, CF_TEST_MAIL:'1', CF_REQUIRE_VERIFIED:'1', CF_COOKIE_SESSIONS:'0', DATABASE_URL: 'sqlite:///' + dir + '/test.sqlite3' };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const children = [];
function launch(cmd,args) { const p=spawn(cmd,args,{env,stdio:['ignore','ignore','inherit']}); children.push(p); return p; }
async function wait(fn,tries=100) { for(let i=0;i<tries;i++){try{const v=await fn();if(v)return v;}catch{} await sleep(100);} throw Error('Timed out'); }
let ws;
try {
 const migration=launch('.venv/bin/alembic',['-c','backend/alembic.ini','upgrade','head']);
 assert.equal(await new Promise(r=>migration.on('exit',r)),0);
 const server=spawn('.venv/bin/python',['backend/browser-tests/server.py'],{env,stdio:['ignore','ignore','inherit','pipe']});
 children.push(server);
 const codes=[];
 const {createInterface}=await import('node:readline');
 createInterface({input:server.stdio[3]}).on('line',code=>codes.push(code));
 await wait(async()=> (await fetch('http://127.0.0.1:18765/api/v1/health')).ok);
 launch(process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless','--disable-gpu','--no-first-run','--remote-debugging-port=0','--user-data-dir='+dir+'/chrome','about:blank']);
 const port=await wait(async()=> (await readFile(dir+'/chrome/DevToolsActivePort','utf8')).split('\n')[0],300);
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
   const section={editor:'#builder',workspace:'#overview',analytics:'#overview',mobile:'#overview'}[name];
   if(name==='mobile') await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
   if(name!=='mobile' && section==='#overview') await js("if(document.querySelector('#links').hidden) document.querySelector('#nav-toggle').click()");
   if(section==='#overview') await js('window.scrollTo(0,0)');
   else await js(`document.querySelector('${section}').scrollIntoView({block:'start'})`);
   await sleep(500);
   const result=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
   await writeFile('docs/portfolio/screenshots/v2-'+name+'.png',Buffer.from(result.data,'base64'));
 }
 async function accessibility(name) {
   if(!process.env.CF_AXE_PATH) return;
   if(!await js("Boolean(window.axe)")) await js(await readFile(process.env.CF_AXE_PATH,'utf8'));
   const results=await js(`axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}}).then(r=>r.violations.map(v=>[v.id,v.nodes.map(n=>n.target)]))`);
   console.log('axe',name,JSON.stringify(results));
   assert.deepEqual(results,[]);
 }
 const ready=()=>wait(async()=>{
   if(await js("!!document.querySelector('dialog[open]')")){
     const answer=prompts.shift()||'';
     await js(`document.querySelector('#answer').value=${JSON.stringify(answer)};document.querySelector('#accept').click()`);
     return false;
   }
   return js("document.querySelector('#notice')?.textContent==='Ready'");
 });
 async function fill(form,data,button,expected){await js(`(()=>{const f=document.querySelector(${JSON.stringify(form)});for(const [k,v] of Object.entries(${JSON.stringify(data)}))f.elements[k].value=v;f.querySelector(${JSON.stringify(button||'button')}).click()})()`);if(expected) await wait(()=>js("document.querySelector('#notice').textContent.startsWith("+JSON.stringify(expected)+")")); else await ready();}
 async function click(selector,label){await js(`[...document.querySelectorAll(${JSON.stringify(selector)})].find(b=>b.textContent===${JSON.stringify(label)}).click()`);await ready();}
 await send('Page.enable');await send('Page.navigate',{url:'http://127.0.0.1:18765/workspace/'});
 await wait(()=>js("!!document.querySelector('#register') && document.readyState==='complete'"));
 await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 assert.equal(await js("document.activeElement.classList.contains('skip-link')"),true);
 await accessibility('login');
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
 await click('#add-block','Add block');
 await js("document.querySelector('#suggest').closest('details').open=true;document.querySelector('#blocks textarea').value='Join our evening drawing workshop. Reserve your seat online.';document.querySelector('#blocks textarea').dispatchEvent(new Event('input'))");
 const real = env.CF_REAL_AI === '1';
 for (const task of ['quality recommendations', 'improvements', ...(real ? [] : ['cta']), 'headline']) {
   await js(`document.querySelector('#copy-task').value='${task}';document.querySelector('#copy-task').dispatchEvent(new Event('change'));document.querySelector('#suggest').click()`);
   await wait(()=>js("document.querySelector('#suggestion').textContent"),450);
   assert.equal(await js("document.querySelector('#blocks textarea').value"),'Join our evening drawing workshop. Reserve your seat online.');
   assert.equal(await js("document.querySelector('#use-copy').hidden"),!['cta', 'headline'].includes(task));
   const source = await js("document.querySelector('#suggestion-source').textContent");
   if(task === 'cta') assert.equal(source,'Rule-based alternative from your text');
   else if(task !== 'headline') assert.equal(source,'Rule-based editorial advice');
   else if(!real) assert.equal(source,'AI-generated copy');
   else assert.ok(['AI-generated copy','Rule-based alternative from your text'].includes(source));
   if(task !== 'headline') {
     await js("document.querySelector('#discard-copy').click()");
     assert.equal(await js("document.querySelector('#suggestion').textContent"),'');
     assert.equal(await js("document.querySelector('#suggestion-source').textContent"),'');
   }
 }
 const reviewed=await js("document.querySelector('#suggestion').textContent");
 if(!real) assert.equal(reviewed,'Evening drawing workshop');
 await js("document.querySelector('#use-copy').click()");
 await wait(()=>js("document.querySelector('#notice').textContent.startsWith('Draft updated')"));
 assert.equal(await js("document.querySelector('#blocks textarea').value"),reviewed);
 await js("document.querySelector('#suggest').closest('details').open=false");
 console.log(real?'Ollama':'fixture','PASS: suggestion reviewed and accepted without saving');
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
 await js("document.querySelector('#block-type').value='enquiry'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[3].value='Contact us';document.querySelectorAll('#blocks textarea')[3].dispatchEvent(new Event('input'))");
 await js("document.querySelector('#block-type').value='image'");
 await click('#add-block','Add block');
 await js("document.querySelectorAll('#blocks textarea')[4].value='Test image';document.querySelectorAll('#blocks textarea')[4].dispatchEvent(new Event('input'));var s=document.querySelector('#blocks select');s.value='1';s.dispatchEvent(new Event('change'))");
 assert.equal(await js("document.querySelector('#preview img').alt"),'Test image');
 await click('#save-content','Save content');
 await accessibility('editor');
 await capture('editor');
 await click('#quality-report','Check saved quality');
 assert.match(await js("document.querySelector('#findings').textContent"),/Ready for review/);
 await click('#restore-content','Restore revision');
 await click('#close-builder','Close editor');
 await click('#campaign-list button','Submit for review');
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/in_review/);
 await click('#campaign-list button','Return to draft');
 await click('#campaign-list button','Submit for review');
 await click('#campaign-list button','Approve');
 assert.equal((await fetch('http://127.0.0.1:18765/p/alpha/winter')).status,404);
 await click('#campaign-list button','Publish');
 await fill('#schedule',{kind:'withdraw',campaign_id:'1',due:'2035-01-06T09:00'});
 assert.match(await js("document.querySelector('#upcoming').textContent"),/withdraw/);
 await capture('workspace');
 await click('#job-list button','Cancel task');
 await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:dir});
 await click('#campaign-list button','Asset manifest');
 const manifest=JSON.parse(await wait(()=>readFile(join(dir,'assets.json'),'utf8')));
 assert.equal(manifest.assets[0].alternative,'Test image');
 assert.equal(manifest.needs_enquiry_integration,true);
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
 const publicUrl='http://127.0.0.1:18765/p/alpha/winter';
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
 await fill('#brand',{name:'Cedar Studio'});
 await fill('#campaign',{brand_id:'2',title:'Spring preview',slug:'spring'});
 await accessibility('overview');
 await capture('analytics');
 await js("if (!document.querySelector('#links').hidden) document.querySelector('#nav-toggle').click()");
 await capture('mobile');
 await click('#dry-run','Preview retention');
 assert.match(await js("document.querySelector('#eligible').textContent"),/eligible/);
 await fill('#filters',{query:'Winter'});
 assert.match(await js("document.querySelector('#campaign-list').textContent"),/Winter/);
 await click('#read-inbox','Mark all read');
 assert.match(await js("document.querySelector('#unread').textContent"),/0 unread/);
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
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 assert.equal(await js('document.documentElement.scrollWidth <= innerWidth'),true);
 await accessibility('mobile');
 await click('#revoke-all','Sign out all sessions');
 assert.equal(await js("document.querySelector('#workspace').hidden"),true);
 await js("document.querySelector('#help').open=true");
 await fill('#request-code',{email:account.email},'button[value=recovery]','Request accepted');
 account.password='new-fictional-password-456';
 await fill('#recover',{token:await wait(()=>codes.shift()),password:account.password},null,'Password reset');
 assert.equal(await js("document.querySelector('#recover input').value"),'');
 await fill('#login',account);
 await click('#logout','Sign out');
 await send('Page.navigate',{url:'http://127.0.0.1:18765/demo/eds/'});
 await wait(()=>js("document.documentElement.dataset.previewReady==='true'"));
 assert.equal(await js("document.querySelector('.campaign-banner').getAttribute('aria-label')"),'Summer collection');
 assert.equal(await js("document.querySelector('.campaign-action a').rel"),'noopener noreferrer');
 assert.equal(await js("document.querySelector('.campaign-enquiry').getAttribute('role')"),'region');
 assert.equal(await js(`(async()=>{const image=await import('/blocks/campaign-image/campaign-image.js');const b=document.querySelector('.campaign-image');b.append(document.createElement('img'));image.default(b);return b.querySelector('img').loading})()`),'lazy');
 assert.equal(await js(`(async()=>{
   for(const name of ['action','image','enquiry','banner']){
     const mod=await import('/blocks/campaign-'+name+'/campaign-'+name+'.js');
     const empty=document.createElement('div');mod.default(empty);mod.default(empty);
     if(name==='action'){
       const a=document.createElement('a');a.href='http://example.test';a.textContent='Link';
       empty.append(a);mod.default(empty);if(a.hasAttribute('href'))return false;
     }
   }return true;
 })()`),true);
 console.log('PASS: verification, recovery, all four local EDS decorators');
 console.log('PASS: real Chrome registration, login, organization, brand/campaign create and edit, review, return, logout, tenant UI isolation, mobile overflow');
} finally {ws?.close();for(const p of children)p.kill();await sleep(1000);await rm(dir,{recursive:true,force:true});}
