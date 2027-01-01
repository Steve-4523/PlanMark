/* PlanMark — desktop (Windows app) integration: open-with files and live updates */
(function(){
if(!window.pmDesktop)return;
function banner(st){let b=$('#pmUpd');if(!b){b=document.createElement('div');b.id='pmUpd';b.style.cssText='position:fixed;right:14px;bottom:40px;z-index:70;background:var(--panel);border:1px solid var(--acc);border-radius:10px;padding:10px 12px;box-shadow:0 10px 30px rgba(0,0,0,.4);display:flex;gap:10px;align-items:center;max-width:360px';document.body.appendChild(b)}
 b.innerHTML=`<div style="flex:1"><b>PlanMark ${esc(st.version)} is ready</b>${st.notes?`<div class="hint" style="font-size:11.5px">${esc(st.notes)}</div>`:''}<div class="hint" style="font-size:11px">Save your work, then press Reload. It also goes in by itself once everything is saved.</div></div><button class="btn pri" id="pmUpdGo">Reload</button><button class="btn" id="pmUpdX" title="Later">✕</button>`;
 $('#pmUpdGo').onclick=()=>{if(unsaved()){try{toast('You have unsaved changes. Save them first (Ctrl+S), then press Reload.')}catch(e){}return}pend=st;tick(true)};$('#pmUpdX').onclick=()=>{hush=true;b.remove()}}

/* Automatic updates: apply as soon as the user pauses (not mid-drawing, typing, or in a dialog). */
let lastAct=Date.now(),pend=null,tries=0,hush=false;
['pointerdown','pointermove','keydown','wheel'].forEach(ev=>addEventListener(ev,()=>{lastAct=Date.now()},true));
function busy(){const a=document.activeElement;
 return (typeof S!=='undefined'&&S&&(S.drawing||S.countId))||(a&&(a.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)))||
  !!document.querySelector('#modalBg.on, dialog[open]')||Date.now()-lastAct<2500}
// Never reload twice for the same version: if an update keeps being announced, one reload is all it gets.
function applySoon(st){try{const v=String(st.version||'');if(v&&(v===String(window.pmDesktop.webVersion||'')||v===localStorage.getItem('pm:upd:did')))return;localStorage.setItem('pm:upd:want',v)}catch(e){}pend=st;tries=0;tick()}
// An update is only ever applied by itself when nothing would be lost: every open file is saved, nothing is being typed,
// and you have paused. With unsaved work the update waits, with a small "ready" note, and goes in once you have saved
// or the next time PlanMark starts. (It used to reload after four minutes regardless, and typing in a form was lost.)
function unsaved(){try{if(window.PMQA6&&PMQA6.anyDirty)return PMQA6.anyDirty()}catch(e){}return !!(typeof S!=='undefined'&&S&&S.pdf)}   // can't tell: treat an open file as unsaved
function tick(force){if(!pend)return;if(localStorage.getItem('pm:upd:auto')==='0'&&!force)return banner(pend);
 if(!force){if(unsaved()){if(!$('#pmUpd')&&!hush)banner(pend);return setTimeout(tick,5000)}
  if(busy())return setTimeout(tick,1000)}
 try{const a=document.activeElement;if(a&&a.blur&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))a.blur()}catch(e){}   // commit a field that is being typed in
 try{if(typeof S!=='undefined'&&S.fileKey&&typeof saveScales==='function')saveScales()}catch(e){}
 try{if(window.PMAccount&&PMAccount.AC.user)PMAccount.push()}catch(e){}
 try{localStorage.setItem('pm:upd:resume',JSON.stringify({at:Date.now(),notes:pend.notes||''}));localStorage.setItem('pm:upd:did',String(pend.version||''))}catch(e){}
 setTimeout(()=>window.pmDesktop.reload(),350)}
H.ready.push(()=>{try{window.pmDesktop.onOpenFile(f=>{if(f&&f.bytes)openQueued(()=>openBytes(new Uint8Array(f.bytes),f.name||'Document.pdf'))})}catch(e){console.warn(e)}
 try{window.pmDesktop.onUpdateReady&&window.pmDesktop.onUpdateReady(st=>{if(st&&st.state==='ready')applySoon(st)})}catch(e){}
 // Coming back from an automatic update: reopen the same files (page and zoom come back per file).
 try{const r=JSON.parse(localStorage.getItem('pm:upd:resume')||'null');localStorage.removeItem('pm:upd:resume');
  if(r&&Date.now()-r.at<120000){if(window.PMWorkspace)PMWorkspace.P.reopenLast=true;setTimeout(()=>toast('Updated to PlanMark '+(window.pmDesktop.webVersion||'')+(r.notes?' — '+r.notes:'')),1500)}}catch(e){}
 // An update that was downloaded before this window was listening (at start-up, say) was never applied: the app said
 // "latest version" while still running the old files. Ask what is installed and, if it is newer than what is
 // running, switch to it the same careful way.
 const catchUp=async()=>{try{const r=await window.pmDesktop.checkForUpdates();const v=r&&r.version?String(r.version):'';if(v&&(r.state==='ready'||r.state==='up-to-date')&&v!==String(window.pmDesktop.webVersion||''))applySoon({state:'ready',version:v,notes:r.notes||''})}catch(e){}};
 window.pmCatchUpUpdate=catchUp;window.pmUpdateNow=st=>{pend=st;try{closeModal()}catch(e){}if(unsaved()){banner(pend);try{toast('Save your work first, then press Reload on the update note')}catch(e){}return}tick(true)};   // asked for by hand: no waiting for a pause
setTimeout(catchUp,8000);setInterval(catchUp,600000);
 const b=$('.brand');if(b)b.title='PlanMark for Windows '+(window.pmDesktop.version||'')+' · app '+(window.pmDesktop.webVersion||'')});
})();
