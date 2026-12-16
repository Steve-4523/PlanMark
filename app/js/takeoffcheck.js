/* PlanMark — takeoff safety.
   1. Scale first: a length, area, perimeter, diameter, arc, radius, volume, dimension or quick Measure can't be started on a
      page (or viewport) that has no scale. PlanMark offers the scale printed on the sheet instead, so a takeoff is never
      measured at paper size by mistake.
   2. Tools > Check takeoff: before quantities go into a budget or takeoff sheet, every page that has measurements is checked.
      Is a scale set? Do the written dimensions on the sheet agree with it? Does any measurement use a different scale than
      its page? The totals are listed by subject, and anything that fails is listed in orange and can be selected. */
(function(){
const NEEDS=new Set(['len','area','circle','radius','arc','rad3']);
const EXEMPT=new Set(['calibrate','vpcal','viewport']);
function needsScale(tool){if(EXEMPT.has(tool))return false;if(tool==='qmeasure')return true;const t=T[tool];return!!(t&&t.meas&&NEEDS.has(t.meas))}
function scaleAt(n,pt){try{const v=window.vpScaleAt&&pt&&vpScaleAt(n,pt);if(v)return v}catch(e){}return scaleFor(n)}

// ---- 1. scale first
viewer.addEventListener('pointerdown',e=>{
 if(e.button!==0||S.space||S.drawing||!S.pages.length||!needsScale(S.tool))return;
 const p=pageFromEvent(e);if(!p)return;const pt=toPt(e,p);const sc=scaleAt(p.num,pt);if(!sc||!sc.none)return;
 e.stopImmediatePropagation();e.preventDefault();
 toast('Set the scale first. Measuring without a scale gives the wrong size.');
 // the Measure panel opens, where the scale found on the sheet is offered with a Use button
 if(S.cur===p.num)try{const l=document.getElementById('left'),m=document.getElementById('pane-measure');if(m&&l&&(l.classList.contains('hide')||m.classList.contains('hide')||m.offsetParent===null)){l.classList.remove('dlCollapsed');const b=l.querySelector('.tabs [data-tab="measure"]');if(b)b.click();else switchTab('measure')}setTimeout(()=>{try{window.PMScaleDetect&&PMScaleDetect.check()}catch(_){}},60)}catch(_){}
},true);

// ---- 2. Check takeoff
const pgName=n=>{const p=S.pages[n-1];return p&&p.label?`${p.label} (page ${n})`:'Page '+n};
const isMeas=m=>{const t=T[m.type];return!!(t&&t.meas&&!EXEMPT.has(m.type)&&m.pts&&m.pts.length)};
const mScale=m=>m.scale||scaleAt(m.page,m.pts&&m.pts[0]);
async function pageCheck(n){
 const SD=window.PMScaleDetect;const base=scaleFor(n);
 const vps=(S.scales.vp&&S.scales.vp[n])||[];
 if(base.none&&!vps.length)return{state:'none',text:'No scale set'};
 if(!SD)return{state:'unk',text:base.label};
 let rd;try{rd=await SD.readPage(n)}catch(e){return{state:'unk',text:base.label}}
 if(!rd.items.length)return{state:'unk',text:`${base.none?'(viewports only)':base.label} · scanned sheet, open Tools › Check scale to read it`};
 let dims=[];try{dims=SD.dimensions(rd,{mm:/^1:/.test(base.label||'')})}catch(e){}
 if(!dims.length)return{state:'unk',text:`${base.none?'(viewports only)':base.label} · no written dimensions on the sheet to check it against`};
 let tested=0,agree=0;for(const d of dims){const sc=scaleAt(n,d.c);if(!sc||sc.none)continue;tested++;if(SD.test(sc,[d]).agree)agree++}
 const label=base.none?'(viewports only)':base.label;
 if(!tested)return{state:'unk',text:label};
 const ok=agree>=Math.ceil(tested*.5);
 return{state:ok?'ok':'bad',text:`${label} · ${agree} of ${tested} written dimensions match`}}
async function checkTakeoff(){
 if(!S.pdf||!S.pages.length)return toast('Open a PDF first');
 const ms=S.markups.filter(isMeas);
 if(!ms.length)return modal('Check takeoff','<div>There are no measurements in this file yet.</div>',[{label:'OK',pri:1}]);
 toast('Checking the takeoff…');
 const pages=[...new Set(ms.map(m=>m.page))].sort((a,b)=>a-b);const rows=[],bad=[];
 for(const n of pages){const c=await pageCheck(n);const here=ms.filter(m=>m.page===n);
  const noScale=here.filter(m=>{const s=mScale(m);return!s||s.none});
  const mis=window.PMTakeoff&&PMTakeoff.scaleMismatch?here.filter(PMTakeoff.scaleMismatch):[];
  const probs=[];if(noScale.length)probs.push(`${noScale.length} measured with no scale`);if(mis.length)probs.push(`${mis.length} use a different scale than the page`);
  if(c.state==='bad')probs.push('the written dimensions disagree with this scale');
  bad.push(...noScale,...mis,...(c.state==='bad'?here:[]));
  rows.push({n,c,count:here.length,probs})}
 // each measurement against the sizes written on the plan, and who has checked it (takeoffproof.js)
 const TP=window.PMTakeoffProof;let pr=null;try{if(TP)pr=await TP.checkAll(ms)}catch(e){}
 if(pr&&pr.conflicts.length){bad.push(...pr.conflicts);for(const r of rows){const k=pr.conflicts.filter(m=>m.page===r.n).length;if(k)r.probs.push(`${k} disagree${k>1?'':'s'} with a size written on the plan`)}}
 // totals by subject (only measurements with a real scale)
 const tot=new Map();
 for(const m of ms){const s=mScale(m);if(!s||s.none)continue;const r=measOf(m);if(!r||r.kind==='angle')continue;
  const subj=m.subject||(T[m.type]&&T[m.type].label)||m.type;const add=(v,u)=>{const k=subj+'|'+u;tot.set(k,(tot.get(k)||0)+v)};
  if(r.kind==='area'||r.kind==='len'||r.kind==='count')add(r.v,r.unit);if(r.extra&&r.extra.kind==='warea')add(r.extra.v,r.extra.unit)}
 const uniq=[...new Set(bad)];const allOk=!uniq.length&&rows.every(r=>r.c.state==='ok');
 const icon=r=>r.probs.length?'<span style="color:#e3a008">⚠</span>':r.c.state==='ok'?'<span style="color:#3fb950">✓</span>':'<span style="color:var(--mut)">?</span>';
 const body=`<div style="margin-bottom:8px">${allOk?'<span style="color:#3fb950">✓</span> Every page with measurements has a scale, and the written dimensions on each sheet agree with it.':
   uniq.length?`<span style="color:#e3a008">⚠</span> ${uniq.length} measurement${uniq.length>1?'s':''} should be fixed before these numbers go into a sheet.`:
   'No problems found, but some pages have no written dimensions to check the scale against. Check one known size by hand on those pages.'}</div>
  ${pr?`<div style="margin-bottom:8px">${pr.unchecked.length?`<span style="color:#e3a008">⚠</span> ${pr.unchecked.length} of ${ms.length} measurements are not ticked as checked yet (Properties › Measure › Takeoff proof).`:`<span style="color:#3fb950">✓</span> All ${ms.length} measurements are ticked as checked.`}${pr.matched.length?` ${pr.matched.length} agree with a size written on the plan.`:''}</div>`:''}
  <div style="max-height:32vh;overflow:auto"><table style="font-size:12px;border-collapse:collapse;width:100%">${rows.map(r=>`<tr><td style="padding:3px 6px;vertical-align:top">${icon(r)}</td><td style="padding:3px 6px;white-space:nowrap;vertical-align:top">${esc(pgName(r.n))}</td><td style="padding:3px 6px">${esc(r.c.text)} · ${r.count} measurement${r.count>1?'s':''}${r.probs.length?`<div style="color:#e3a008">${r.probs.map(esc).join('; ')}</div>`:''}</td></tr>`).join('')}</table></div>
  ${tot.size?`<div style="margin:10px 0 4px;font-weight:600">Totals${uniq.length?' <span style="font-weight:400;color:#e3a008">(not right until the problems are fixed)</span>':''}</div><div style="max-height:26vh;overflow:auto"><table style="font-size:12px;border-collapse:collapse;width:100%">${[...tot].sort((a,b)=>a[0].localeCompare(b[0])).map(([k,v])=>{const[s,u]=k.split('|');return`<tr><td style="padding:2px 6px">${esc(s)}</td><td style="padding:2px 6px;text-align:right;white-space:nowrap">${esc(fmtNum(v,2))} ${esc(u)}</td></tr>`}).join('')}</table></div>`:''}`;
 const btns=[{label:'Close',cancel:uniq.length?1:0,pri:uniq.length?0:1}];
 if(TP)btns.unshift({label:'Proof report (PDF)…',fn:()=>{setTimeout(()=>TP.reportDialog(),0)}});
 if(pr&&pr.unchecked.length)btns.unshift({label:'Select the unchecked',fn:()=>{setSel(pr.unchecked.map(m=>m.id));const m=pr.unchecked[0];try{scrollToBox(m.page,bboxOf(m))}catch(e){}}});
 if(uniq.length)btns.unshift({label:'Select the problems',pri:1,fn:()=>{setSel(uniq.map(m=>m.id));const m=uniq[0];try{scrollToBox(m.page,bboxOf(m))}catch(e){}}});
 modal('Check takeoff',body,btns)}
window.PM_EXTRA_CMDS_TOCHK=()=>[{id:'to:check',menu:'Tools',label:'Check takeoff…',key:'',run:checkTakeoff}];
window.PMTakeoffCheck={checkTakeoff,pageCheck,needsScale};
})();
