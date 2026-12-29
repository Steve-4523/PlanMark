/* PlanMark — activity log (1.9.1)
   A running record of what the app was doing, kept on this computer only, so that when something goes wrong there is
   something to look at instead of a guess: every error, files opened, tools picked, memory in use, slow moments, updates,
   and whether the last session ended properly or the window died (a crash, a freeze, or a forced close).
   Help > Save problem report writes it to a text file.
   1.9.2: when something goes wrong (an error, or the last session died) the report is also sent by itself to the Olympia
   database (planmark_reports), at most once every 10 minutes per computer; Save problem report sends one too. Every evening
   Claude reads the new reports, fixes what it can and publishes an update. Only the log below is sent, never drawings. */
(function(){
const KEY='pm:log',ALIVE='pm:log:alive',MAX=700;
let lines=[];try{lines=JSON.parse(localStorage.getItem(KEY)||'[]')||[]}catch(e){lines=[]}
let dirty=false,lastMsg='',rep=0;
const two=n=>String(n).padStart(2,'0');
function stamp(){const d=new Date();return d.getFullYear()+'-'+two(d.getMonth()+1)+'-'+two(d.getDate())+' '+two(d.getHours())+':'+two(d.getMinutes())+':'+two(d.getSeconds())}
function mem(){try{const m=performance.memory;if(m)return Math.round(m.usedJSHeapSize/1048576)+'/'+Math.round(m.jsHeapSizeLimit/1048576)+' MB'}catch(e){}return''}
function flush(){if(!dirty)return;dirty=false;try{if(lines.length>MAX)lines=lines.slice(-MAX);localStorage.setItem(KEY,JSON.stringify(lines))}catch(e){try{lines=lines.slice(-150);localStorage.setItem(KEY,JSON.stringify(lines))}catch(e2){}}}
function log(kind,msg){try{msg=String(msg==null?'':msg).replace(/\s+/g,' ').slice(0,600);const k=kind+'|'+msg;
  if(k===lastMsg){rep++;if(rep>3)return}else{lastMsg=k;rep=0}       // the same line over and over is written a few times, not hundreds
  lines.push(stamp()+' '+kind.padEnd(5)+' '+msg);dirty=true;if(kind==='ERROR'||kind==='CRASH'||kind==='START')flush();
  if(kind==='ERROR'||kind==='CRASH')autoSend(kind+' '+msg)}catch(e){}}
// ---- sending reports
const SENT='pm:log:sent',PEND='pm:log:pending',GAP=10*60*1000;let sendT=0,firstBad='';
function autoSend(headline){if(!firstBad)firstBad=headline;if(sendT)return;
  let last=0;try{last=+localStorage.getItem(SENT)||0}catch(e){}
  const wait=Math.max(20000,last+GAP-Date.now());           // wait a little so the lines after the problem are in the report too
  sendT=setTimeout(()=>{sendT=0;const h=firstBad;firstBad='';send('auto',h)},wait)}
async function cfg(){try{const A=window.PMAccount&&window.PMAccount.AC;if(A&&A.cfg)return A.cfg}catch(e){}
  const r=await fetch('config.json',{cache:'no-store'});const c=await r.json();return c.olympia}
async function post(url,headers,body){const dk=window.pmDesktop;
  if(dk&&dk.netFetch){const r=await dk.netFetch(url,{method:'POST',headers,body});return r.status>=200&&r.status<300}
  const r=await fetch(url,{method:'POST',headers,body});return r.ok}
async function send(kind,headline){
  try{localStorage.setItem(SENT,String(Date.now()))}catch(e){}
  const rep={p_device:localStorage.getItem('pm:device')||'unknown',p_version:(dv&&dv.webVersion)||(window.PM_VERSION||'')||'',p_kind:kind,
    p_headline:String(headline||'').slice(0,500),p_log:'PlanMark problem report · sent '+stamp()+'\n\n'+lines.slice(-400).join('\n')+'\n',p_user_agent:navigator.userAgent.slice(0,400)};
  try{if(!rep.p_version){const m=await (await fetch('manifest.json',{cache:'no-store'})).json();rep.p_version=m.version||''}}catch(e){}
  try{const c=await cfg();let auth='Bearer '+c.anonKey;
    try{if(window.PMAccount&&window.PMAccount.AC&&window.PMAccount.AC.user)auth='Bearer '+await window.PMAccount.token()}catch(e){}
    const ok=await post(c.url.replace(/\/$/,'')+'/rest/v1/rpc/planmark_report_add',{apikey:c.anonKey,Authorization:auth,'Content-Type':'application/json'},JSON.stringify(rep));
    if(!ok)throw new Error('not accepted');try{localStorage.removeItem(PEND)}catch(e){}return true}
  catch(e){try{localStorage.setItem(PEND,JSON.stringify({kind,headline:rep.p_headline}))}catch(_){}return false}}
// a report that could not be sent (no internet) goes out the next time PlanMark starts
setTimeout(()=>{try{const p=JSON.parse(localStorage.getItem(PEND)||'null');if(p)send(p.kind,p.headline)}catch(e){}},30000);
setInterval(flush,4000);
// ---- did the last session end properly?
// 1.9.8: every window keeps its own "still alive" note and holds a browser lock for as long as it lives. A window that is
// still open (a second window, a tab moved to its own window) is therefore not mistaken for one that crashed.
const ID=Date.now().toString(36)+Math.random().toString(36).slice(2,8),MINE=ALIVE+':'+ID;
let lastDo='starting',held=false;
function beat(clean){try{localStorage.setItem(MINE,JSON.stringify({at:stamp(),t:Date.now(),mem:mem(),last:lastDo,clean:!!clean,lk:held}))}catch(e){}}
function died(a){log('CRASH','The previous session did not close properly (the window crashed, froze or was killed). It was last alive at '+a.at+', memory '+(a.mem||'?')+', doing: '+(a.last||'?'))}
async function lastTime(){try{
  let live=null;try{if(navigator.locks&&navigator.locks.query)live=new Set(((await navigator.locks.query()).held||[]).map(l=>l.name))}catch(e){live=null}
  const keys=[];for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&k.indexOf(ALIVE)===0&&k!==MINE)keys.push(k)}
  for(const k of keys){let a=null;try{a=JSON.parse(localStorage.getItem(k)||'null')}catch(e){}
    if(k===ALIVE){                                            // note left by 1.9.7 or older, which had one note for all windows
      if(a&&!a.clean&&(!live||Date.now()-(Date.parse(String(a.at).replace(' ','T'))||0)>90000))died(a);
      try{localStorage.removeItem(k)}catch(e){}continue}
    if(a&&!a.clean&&live){if(live.has(k))continue;            // that window is still open
      if(!a.lk&&Date.now()-(a.t||0)<10000)continue}           // that window is only just starting
    if(a&&!a.clean)died(a);
    try{localStorage.removeItem(k)}catch(e){}}
 }catch(e){}}
// 1.9.11: the Windows app closes a window that had unsaved changes (after Save / Don't Save) without the usual closing
// events, so the page says goodbye itself first; otherwise the next start took that ordinary close for a crash (report #6).
// The goodbye only stands for a few seconds: a window that stays open after all is watched again.
let bye=0;
function closing(){try{bye=Date.now();log('END','window closed after the save question');flush();beat(true)}catch(e){}}
beat(false);setInterval(()=>beat(bye&&Date.now()-bye<8000),5000);
try{if(navigator.locks&&navigator.locks.request)navigator.locks.request(MINE,()=>{held=true;beat(false);return new Promise(()=>{})}).catch(()=>{})}catch(e){}
lastTime();
addEventListener('pagehide',()=>{log('END','window closed or reloaded');flush();beat(true)});
addEventListener('beforeunload',()=>{flush();beat(true)});
// ---- start
const dv=window.pmDesktop;
log('START','PlanMark '+(dv?'Windows app, installer '+(dv.version||'?')+', files '+(dv.webVersion||'?'):'website')+' · screen '+screen.width+'x'+screen.height+' @'+(window.devicePixelRatio||1)+' · window '+innerWidth+'x'+innerHeight+' · cores '+(navigator.hardwareConcurrency||'?')+' · device memory '+(navigator.deviceMemory||'?')+' GB · heap '+mem());
// ---- errors
addEventListener('error',e=>{try{if(e&&e.target&&e.target!==window&&e.target.tagName){log('ERROR','could not load '+e.target.tagName.toLowerCase()+' '+(e.target.src||e.target.href||''));return}
  if(/^ResizeObserver loop/.test(e.message||'')){log('NOTE','(harmless) '+e.message);return}   // the browser saying a layout took two passes; nothing broke, so no report
  const st=e.error&&e.error.stack?String(e.error.stack).split('\n').slice(0,6).map(s=>s.trim().replace(/https?:\/\/[^/]+\//g,'')).join(' < '):'';log('ERROR',(e.message||'error')+' @ '+String(e.filename||'').split('/').pop()+':'+e.lineno+(st?' | '+st:''))}catch(_){}} ,true);
addEventListener('unhandledrejection',e=>{try{const r=e.reason,st=r&&r.stack?String(r.stack).split('\n').slice(0,6).map(s=>s.trim().replace(/https?:\/\/[^/]+\//g,'')).join(' < '):'';
  const m=r&&r.message?r.message:String(r);if(/Rendering cancelled|RenderingCancelledException|AbortError/i.test(m+' '+(r&&r.name)))return;log('ERROR','(promise) '+m+(st?' | '+st:''))}catch(_){}});
{const ce=console.error;console.error=function(){try{log('ERROR','(console) '+[...arguments].map(a=>a&&a.message?a.message:(typeof a==='object'?JSON.stringify(a).slice(0,200):String(a))).join(' '))}catch(_){}return ce.apply(this,arguments)}}
// ---- slow moments (the window not answering for over a second)
try{new PerformanceObserver(l=>{for(const e of l.getEntries())if(e.duration>=1000)log('SLOW','the window was busy for '+(e.duration/1000).toFixed(1)+' s while: '+lastDo)}).observe({entryTypes:['longtask']})}catch(e){}
// ---- memory, once a minute and whenever it jumps
let lastHeap=0;setInterval(()=>{try{const m=performance.memory;if(!m)return;const u=m.usedJSHeapSize/1048576;let cv=0,n=0;for(const c of document.querySelectorAll('canvas')){cv+=c.width*c.height*4;n++}
  if(Math.abs(u-lastHeap)>150||(Date.now()/1000|0)%60<10){lastHeap=u;log('MEM','heap '+mem()+' · drawings on screen '+n+' = '+Math.round(cv/1048576)+' MB')}
  if(u>m.jsHeapSizeLimit/1048576*.85)log('WARN','memory is nearly full: '+mem())}catch(e){}},10000);
// ---- what the user does (hooked once the app is up)
function hook(){try{
  if(typeof H==='object'&&H.open)H.open.push(()=>{try{lastDo='opened '+S.fileName;log('OPEN',S.fileName+' · '+S.pages.length+' pages · '+(S.bytes?Math.round(S.bytes.length/1024)+' KB':'')+' · '+(S.markups||[]).length+' markups')}catch(e){}});
  if(typeof setTool==='function'){const _st=setTool;setTool=function(t){try{if(t!==S.tool){lastDo='tool '+t;log('TOOL',t)}}catch(e){}return _st.apply(this,arguments)}}
  if(typeof toast==='function'){const _t=toast;toast=function(m){try{log('SAID',m)}catch(e){}return _t.apply(this,arguments)}}
  if(typeof modal==='function'){const _m=modal;modal=function(t){try{log('ASKED','dialog: '+t)}catch(e){}return _m.apply(this,arguments)}}
  if(typeof gotoPage==='function'){let pg=0;setInterval(()=>{try{if(S.pdf&&S.cur!==pg){pg=S.cur;lastDo='page '+pg+' of '+S.fileName}}catch(e){}},1500)}
 }catch(e){log('ERROR','log hook: '+e.message)}}
addEventListener('load',()=>setTimeout(hook,400));
addEventListener('drop',e=>{try{const fs=[...(e.dataTransfer&&e.dataTransfer.files||[])];if(fs.length){lastDo='dropped '+fs.map(f=>f.name).join(', ');log('DROP',fs.map(f=>f.name+' ('+Math.round(f.size/1024)+' KB)').join(', '))}}catch(_){}} ,true);
document.addEventListener('visibilitychange',()=>log('VIEW',document.hidden?'window hidden':'window shown'));
// ---- the report
function text(){flush();return'PlanMark problem report · made '+stamp()+'\n'+navigator.userAgent+'\n\n'+lines.join('\n')+'\n'}
function save(){try{const b=new Blob([text()],{type:'text/plain'}),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='PlanMark-report-'+stamp().replace(/[: ]/g,'-')+'.txt';document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},2000);try{toast('Problem report saved to your Downloads folder')}catch(e){}}catch(e){}
  send('manual','Problem report saved by the user'+(firstBad?' · '+firstBad:'')).then(ok=>{try{toast(ok?'Problem report also sent to Claude for the evening check':'Could not send the problem report now — it will be sent next time')}catch(e){}})}
window.PMLog={log,text,save,send,closing,get lines(){return lines.slice()},note:s=>{lastDo=String(s)}};
window.PM_EXTRA_CMDS_LOG=()=>[{id:'log:save',menu:'Help',label:'Save problem report…',key:'',run:save}];
})();
