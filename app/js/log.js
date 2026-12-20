/* PlanMark — activity log (1.9.1)
   A running record of what the app was doing, kept on this computer only, so that when something goes wrong there is
   something to look at instead of a guess: every error, files opened, tools picked, memory in use, slow moments, updates,
   and whether the last session ended properly or the window died (a crash, a freeze, or a forced close).
   Help > Save problem report writes it to a text file. Nothing is sent anywhere. */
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
  lines.push(stamp()+' '+kind.padEnd(5)+' '+msg);dirty=true;if(kind==='ERROR'||kind==='CRASH'||kind==='START')flush()}catch(e){}}
setInterval(flush,4000);
// ---- did the last session end properly?
try{const a=JSON.parse(localStorage.getItem(ALIVE)||'null');
 if(a&&!a.clean)log('CRASH','The previous session did not close properly (the window crashed, froze or was killed). It was last alive at '+a.at+', memory '+(a.mem||'?')+', doing: '+(a.last||'?'));}catch(e){}
let lastDo='starting';
function beat(clean){try{localStorage.setItem(ALIVE,JSON.stringify({at:stamp(),mem:mem(),last:lastDo,clean:!!clean}))}catch(e){}}
beat(false);setInterval(()=>beat(false),5000);
addEventListener('pagehide',()=>{log('END','window closed or reloaded');flush();beat(true)});
addEventListener('beforeunload',()=>{flush();beat(true)});
// ---- start
const dv=window.pmDesktop;
log('START','PlanMark '+(dv?'Windows app, installer '+(dv.version||'?')+', files '+(dv.webVersion||'?'):'website')+' · screen '+screen.width+'x'+screen.height+' @'+(window.devicePixelRatio||1)+' · window '+innerWidth+'x'+innerHeight+' · cores '+(navigator.hardwareConcurrency||'?')+' · device memory '+(navigator.deviceMemory||'?')+' GB · heap '+mem());
// ---- errors
addEventListener('error',e=>{try{if(e&&e.target&&e.target!==window&&e.target.tagName){log('ERROR','could not load '+e.target.tagName.toLowerCase()+' '+(e.target.src||e.target.href||''));return}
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
function save(){try{const b=new Blob([text()],{type:'text/plain'}),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='PlanMark-report-'+stamp().replace(/[: ]/g,'-')+'.txt';document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},2000);try{toast('Problem report saved to your Downloads folder')}catch(e){}}catch(e){}}
window.PMLog={log,text,save,get lines(){return lines.slice()},note:s=>{lastDo=String(s)}};
window.PM_EXTRA_CMDS_LOG=()=>[{id:'log:save',menu:'Help',label:'Save problem report…',key:'',run:save}];
})();
