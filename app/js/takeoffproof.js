/* PlanMark — a takeoff you can verify.
   Every number in a takeoff should show where it came from, and anything doubtful should be flagged instead of trusted.
   1. Written-size check: each straight side of a length, perimeter or area measurement is compared with the sizes written
      on the plan along that side (a dimension line running the same way and covering the same stretch). A side that
      agrees shows "matches 13'-4" written on the plan"; a side that doesn't is flagged orange so someone looks at it.
   2. Checked tick: Properties › Measure › Takeoff proof › "Checked against the plan", with who and when. Moving or
      reshaping the measurement (or changing its scale, height or depth) undoes the tick, so a tick always means
      "this exact shape was looked at".
   3. Tools › Takeoff proof report (PDF): the totals for each item, then every measurement with a picture of exactly
      where it was measured on the plan (the written size it was checked against is marked in the picture), its page,
      scale, the written-size result and who checked it. Anyone can check a takeoff from the PDF alone.
   Check takeoff (takeoffcheck.js) uses 1 and 2 as well. */
(function(){
const EXEMPT=new Set(['calibrate','vpcal','viewport']);
const isMeas=m=>{const t=T[m.type];return!!(t&&t.meas&&!EXEMPT.has(m.type)&&m.pts&&m.pts.length)};
const scaleAt=(n,pt)=>{try{const v=window.vpScaleAt&&pt&&vpScaleAt(n,pt);if(v)return v}catch(e){}return scaleFor(n)};
const mScale=m=>m.scale||scaleAt(m.page,m.pts&&m.pts[0]);
const pgName=n=>{const p=S.pages[n-1];return p&&p.label?`${p.label} (page ${n})`:'Page '+n};

/* ---------------------------------------------------------------- 1. written-size check */
// straight sides that can be compared with a written size
function sides(m){const t=T[m.type];if(!t||!m.pts||m.pts.length<2)return[];
 if(t.meas!=='len'&&t.meas!=='area')return[];
 const P=m.pts,closed=t.meas==='area'||m.type==='perimeter',out=[];
 for(let i=0;i<P.length-(closed?0:1);i++){const a=P[i],b=P[(i+1)%P.length];if(Math.hypot(b[0]-a[0],b[1]-a[1])>=20)out.push([a,b])}
 return out}
// real length of one side in inches, using the measurement's own scale (separate X/Y scales included)
function sideInches(m,a,b){try{const r=measOf({type:'length',page:m.page,pts:[a,b],scale:mScale(m),style:{}});return r?r.raw/0.0254:null}catch(e){return null}}
const dimCache=new Map();
async function pageDims(n){const key=S.fileKey+'|'+n;if(dimCache.has(key))return dimCache.get(key);
 const SD=window.PMScaleDetect;let dims=[];
 if(SD)try{const rd=await SD.readPage(n);if(rd.items.length)dims=SD.dimensions(rd,{mm:/^1:/.test(scaleFor(n).label||'')})}catch(e){}
 dimCache.set(key,dims);return dims}
H.open.push(()=>dimCache.clear());
const ftin=inches=>{try{return fmtFtIn(inches,16)}catch(e){return(inches/12).toFixed(2)+"'"}};
// the written sizes along one side: same direction, covering most of the same stretch, close beside it
function along(a,b,dims){const L=Math.hypot(b[0]-a[0],b[1]-a[1]);if(L<20)return[];const ux=(b[0]-a[0])/L,uy=(b[1]-a[1])/L;
 const reach=Math.min(170,Math.max(40,L*.6)),out=[];
 for(const d of dims){const dx=d.b[0]-d.a[0],dy=d.b[1]-d.a[1],dl=Math.hypot(dx,dy);if(dl<10)continue;
  if(Math.abs((dx*uy-dy*ux)/dl)>.035)continue;                                     // not running the same way
  const off=Math.abs((d.a[0]-a[0])*-uy+(d.a[1]-a[1])*ux);if(off>reach)continue;     // too far to the side
  const t0=(d.a[0]-a[0])*ux+(d.a[1]-a[1])*uy,t1=(d.b[0]-a[0])*ux+(d.b[1]-a[1])*uy;
  const ov=Math.min(L,Math.max(t0,t1))-Math.max(0,Math.min(t0,t1));if(ov<.75*Math.max(L,dl))continue;   // a different stretch
  out.push({d,off})}
 return out.sort((p,q)=>p.off-q.off)}
const agreeIn=(meas,written)=>Math.abs(meas-written)<=Math.max(1.5,written*.03);
/* evidence for one measurement: {matches:[{text,measured,d}], conflicts:[{text,measured,d}], sides, readable} */
async function evidence(m){const res={matches:[],conflicts:[],sides:0,readable:false};if(!isMeas(m))return res;
 const sc=mScale(m);if(!sc||sc.none)return res;const S2=sides(m);res.sides=S2.length;if(!S2.length)return res;
 const dims=await pageDims(m.page);res.readable=dims.length>0;if(!dims.length)return res;
 for(const[a,b]of S2){const c=along(a,b,dims);if(!c.length)continue;const meas=sideInches(m,a,b);if(meas==null)continue;
  const ok=c.find(x=>agreeIn(meas,x.d.inches));
  if(ok)res.matches.push({text:ok.d.text,written:ok.d.inches,measured:meas,d:ok.d,a,b});
  else res.conflicts.push({text:c[0].d.text,written:c[0].d.inches,measured:meas,d:c[0].d,a,b})}
 return res}
function evidenceText(ev){const out=[];
 for(const x of ev.conflicts)out.push({bad:1,s:`Plan says ${x.text} here, this side measures ${ftin(x.measured)}`});
 for(const x of ev.matches)out.push({ok:1,s:`Matches ${x.text} written on the plan`});
 if(!out.length)out.push({s:ev.sides?(ev.readable?'No written size along its sides to compare with':'No written sizes could be read on this sheet'):'Nothing to compare (count or curve)'});
 return out}

/* ---------------------------------------------------------------- 2. checked tick */
const sig=m=>{const s=mScale(m)||{};return JSON.stringify([m.pts,m.holes||null,m.height||0,m.depth||0,s.perPt||0,s.perPtY||0,m.page])};
const checkState=m=>!m.verified?'no':m.verified.sig===sig(m)?'yes':'changed';
function setChecked(ms,on){ms=ms.filter(isMeas);if(!ms.length)return;pushUndo();const now=Date.now();
 for(const m of ms){if(on)m.verified={by:settings.author||'User',at:now,sig:sig(m)};else delete m.verified;m.modified=now}
 commit();try{renderList()}catch(e){}}
let evSeq=0;
H.props.push((m,mode)=>{if(mode!=='sel'||!m)return'';const sel=[...S.sel].map(byId).filter(Boolean).filter(isMeas);if(!sel.length)return'';
 const states=sel.map(checkState),all=states.every(s=>s==='yes'),some=states.some(s=>s==='yes');
 let note='';
 if(sel.length===1){const st=states[0];note=st==='yes'?`Checked by ${esc(m.verified.by)}, ${esc(fmtDT(m.verified.at))}`:st==='changed'?`<span style="color:#e3a008">Changed after ${esc(m.verified.by)} checked it, check it again</span>`:'Not checked yet'}
 else note=`${states.filter(s=>s==='yes').length} of ${sel.length} selected are checked`;
 const id='tpEv'+(++evSeq);
 if(sel.length===1)setTimeout(async()=>{const el=document.getElementById(id);if(!el)return;const ev=await evidence(m);const el2=document.getElementById(id);if(!el2)return;
  el2.innerHTML=evidenceText(ev).map(x=>`<div style="${x.bad?'color:#e3a008':x.ok?'color:#3fb950':''}">${x.bad?'⚠ ':x.ok?'✓ ':''}${esc(x.s)}</div>`).join('')},0);
 return`<div class="sec">Takeoff proof</div><label class="chk fld"><input type="checkbox" data-tp="chk" ${all?'checked':''}> Checked against the plan</label>
  <div class="hint" style="margin:-4px 0 6px">${note}</div>${sel.length===1?`<div class="hint" id="${id}" style="margin-bottom:8px">Comparing with the sizes written on the plan…</div>`:''}`});
{const box=$('#props');box.addEventListener('change',e=>{if(e.target.dataset.tp!=='chk')return;e.stopPropagation();setChecked([...S.sel].map(byId).filter(Boolean),e.target.checked)},true)}

/* ---------------------------------------------------------------- whole-file check (used by Check takeoff) */
async function checkAll(ms){ms=(ms||S.markups).filter(isMeas);const out=new Map();
 for(const m of ms){const sc=mScale(m);if(!sc||sc.none)continue;out.set(m.id,await evidence(m))}
 const conflicts=ms.filter(m=>(out.get(m.id)||{conflicts:[]}).conflicts.length),matched=ms.filter(m=>(out.get(m.id)||{matches:[]}).matches.length);
 const unchecked=ms.filter(m=>checkState(m)!=='yes');return{ev:out,conflicts,matched,unchecked,ms}}

/* ---------------------------------------------------------------- 3. proof report */
async function cropImage(m,ev,others){const pg=await S.pdf.getPage(m.page),P=S.pages[m.page-1];
 let b=bboxOf(m).slice();for(const x of[...ev.matches,...ev.conflicts])for(const p of[x.d.a,x.d.b,x.d.c]){b[0]=Math.min(b[0],p[0]);b[1]=Math.min(b[1],p[1]);b[2]=Math.max(b[2],p[0]);b[3]=Math.max(b[3],p[1])}
 const pad=Math.max(24,Math.max(b[2]-b[0],b[3]-b[1])*.12);let bx=[Math.max(0,b[0]-pad),Math.max(0,b[1]-pad),Math.min(P.w,b[2]+pad),Math.min(P.h,b[3]+pad)];
 // keep the picture close to the 3:2 box it is printed in
 const want=1.5,cw=bx[2]-bx[0],ch=bx[3]-bx[1];if(cw/ch<want){const g=(ch*want-cw)/2;bx[0]=Math.max(0,bx[0]-g);bx[2]=Math.min(P.w,bx[2]+g)}else{const g=(cw/want-ch)/2;bx[1]=Math.max(0,bx[1]-g);bx[3]=Math.min(P.h,bx[3]+g)}
 const w=bx[2]-bx[0],h=bx[3]-bx[1],k=Math.max(.5,Math.min(4,900/Math.max(w,h)));
 const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w*k));c.height=Math.max(1,Math.round(h*k));const ctx=c.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,c.width,c.height);
 const vp=pg.getViewport({scale:k,offsetX:-bx[0]*k,offsetY:-bx[1]*k});
 await pg.render({canvasContext:ctx,viewport:vp}).promise;
 // the file's other markups, faded so this measurement stands out
 {const oc=document.createElement('canvas');oc.width=c.width;oc.height=c.height;const ox=oc.getContext('2d');ox.scale(k,k);ox.translate(-bx[0],-bx[1]);
  for(const o of others)if(o!==m&&!o.hidden)try{drawPrimsCanvas(ox,prims(o))}catch(e){}
  ctx.save();ctx.globalAlpha=.3;ctx.drawImage(oc,0,0);ctx.restore()}
 ctx.save();ctx.scale(k,k);ctx.translate(-bx[0],-bx[1]);
 // the written sizes used: green = agrees, orange = disagrees
 for(const[x,col]of[...ev.matches.map(x=>[x,'#1a9e3f']),...ev.conflicts.map(x=>[x,'#e3a008'])]){const d=x.d;ctx.save();ctx.strokeStyle=col;ctx.globalAlpha=.75;ctx.lineWidth=Math.max(2.5,6/k);ctx.lineCap='round';
  ctx.beginPath();ctx.moveTo(d.a[0],d.a[1]);ctx.lineTo(d.b[0],d.b[1]);ctx.stroke();const r=Math.max(9,Math.hypot(d.b[0]-d.a[0],d.b[1]-d.a[1])*.08);ctx.lineWidth=Math.max(1.5,4/k);ctx.beginPath();ctx.ellipse(d.c[0],d.c[1],r*1.6,r,0,0,Math.PI*2);ctx.stroke();ctx.restore()}
 try{drawPrimsCanvas(ctx,prims(m))}catch(e){}
 ctx.restore();
 const blob=await new Promise(r=>c.toBlob(r,'image/jpeg',.85));return{bytes:new Uint8Array(await blob.arrayBuffer()),w:c.width,h:c.height}}

function reportDialog(){if(!S.pdf||!S.pages.length)return toast('Open a PDF first');const ms=S.markups.filter(isMeas);
 if(!ms.length)return modal('Takeoff proof report','<div>There are no measurements in this file yet.</div>',[{label:'OK',pri:1}]);
 const nSel=[...S.sel].map(byId).filter(Boolean).filter(isMeas).length;
 modal('Takeoff proof report (PDF)',`<div class="hint" style="margin-bottom:8px">Totals for each item, then every measurement with a picture of exactly where it was measured on the plan, the written size it was compared with, and who checked it.</div>
 <div class="fld"><label>Title</label><input class="ti" id="tpT" value="${esc(baseName()+' takeoff proof')}"></div>
 <div class="fld"><label>Measurements</label><select class="ti" id="tpW"><option value="all">All ${ms.length}</option>${nSel?`<option value="sel">Selected only (${nSel})</option>`:''}<option value="list">As filtered in the Markups list</option></select></div>`,
 [{label:'Cancel',cancel:1},{label:'Create PDF',pri:1,fn:md=>{const o={title:md.querySelector('#tpT').value,which:md.querySelector('#tpW').value};setTimeout(()=>makeReport(o),0)}}])}

async function makeReport(o={}){try{
 let ms=S.markups.filter(isMeas);if(o.which==='sel'){const ids=new Set(S.sel);ms=ms.filter(m=>ids.has(m.id))}
 else if(o.which==='list'){try{const ids=new Set(listRows().map(r=>r.m.id));ms=ms.filter(m=>ids.has(m.id))}catch(e){}}
 if(!ms.length)return toast('No measurements to report');
 toast('Building the proof report…');
 const chk=await checkAll(ms),ev=chk.ev,E=m=>ev.get(m.id)||{matches:[],conflicts:[],sides:0,readable:false};
 const subj=m=>m.subject||(T[m.type]&&T[m.type].label)||m.type;
 // totals per item (same rules as Check takeoff: only measurements with a real scale)
 const groups=new Map();for(const m of ms){const k=subj(m);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(m)}
 const keys=[...groups.keys()].sort((a,b)=>a.localeCompare(b,undefined,{numeric:true}));
 const totalOf=list=>{const t=new Map();for(const m of list){const s=mScale(m);if(!s||s.none)continue;const r=measOf(m);if(!r||r.kind==='angle')continue;const add=(v,u)=>t.set(u,(t.get(u)||0)+v);add(r.v,r.unit);if(r.extra&&(r.extra.kind==='warea'||r.extra.kind==='vol'))add(r.extra.v,r.extra.unit)}return[...t].map(([u,v])=>fmtNum(v,2)+' '+u).join(' + ')||'-'};
 const D=await PDFLib.PDFDocument.create(),F=await D.embedFont(PDFLib.StandardFonts.Helvetica),FB=await D.embedFont(PDFLib.StandardFonts.HelveticaBold);
 const W=792,Hh=612,M=36,rgb=PDFLib.rgb,gray=rgb(.42,.42,.42),line=rgb(.86,.86,.86),GREEN=rgb(.1,.55,.25),ORANGE=rgb(.85,.5,0),BLUE=rgb(.1,.3,.6);
 const fit=(s,w,f,sz)=>{s=safeTxt(s);if(f.widthOfTextAtSize(s,sz)<=w)return s;while(s.length>1&&f.widthOfTextAtSize(s+'...',sz)>w)s=s.slice(0,-1);return s+'...'};
 let page,y;const pages=[];const title=o.title||baseName()+' takeoff proof';
 const np=()=>{page=D.addPage([W,Hh]);pages.push(page);y=Hh-M;page.drawText(fit(title,520,FB,14),{x:M,y,size:14,font:FB});y-=14;
  page.drawText(fit(`${S.fileName} · ${ms.length} measurements · made ${new Date().toLocaleString()} by ${settings.author||'User'}`,W-2*M,F,8),{x:M,y,size:8,font:F,color:gray});y-=18};
 np();
 // summary
 const nChecked=ms.length-chk.unchecked.length;
 const head=[[`${nChecked} of ${ms.length} measurements ticked as checked`,nChecked===ms.length?GREEN:ORANGE],
  [`${chk.matched.length} agree with a size written on the plan`,GREEN],
  [chk.conflicts.length?`${chk.conflicts.length} disagree with a size written on the plan - look at these first`:'None disagree with a size written on the plan',chk.conflicts.length?ORANGE:GREEN]];
 for(const[s,c]of head){page.drawRectangle({x:M,y:y-1,width:7,height:7,color:c});page.drawText(safeTxt(s),{x:M+13,y,size:10,font:F});y-=14}
 y-=8;const cols=[M,M+250,M+470,M+545,M+620];
 page.drawText('Item',{x:cols[0],y,size:9,font:FB,color:gray});page.drawText('Total',{x:cols[1],y,size:9,font:FB,color:gray});page.drawText('Measured',{x:cols[2],y,size:9,font:FB,color:gray});page.drawText('Checked',{x:cols[3],y,size:9,font:FB,color:gray});page.drawText('Problems',{x:cols[4],y,size:9,font:FB,color:gray});y-=4;
 page.drawLine({start:{x:M,y},end:{x:W-M,y},thickness:.5,color:line});y-=12;
 for(const k of keys){if(y<M+20){np()}const L=groups.get(k),cf=L.filter(m=>E(m).conflicts.length).length,ck=L.filter(m=>checkState(m)==='yes').length;
  page.drawText(fit(k,240,F,9),{x:cols[0],y,size:9,font:F});page.drawText(fit(totalOf(L),210,FB,9),{x:cols[1],y,size:9,font:FB});
  page.drawText(String(L.length),{x:cols[2],y,size:9,font:F});page.drawText(`${ck} of ${L.length}`,{x:cols[3],y,size:9,font:F,color:ck===L.length?GREEN:ORANGE});
  page.drawText(cf?`${cf} to look at`:'-',{x:cols[4],y,size:9,font:F,color:cf?ORANGE:gray});y-=13}
 y-=6;page.drawText(safeTxt('In the pictures: the measurement is drawn in its own colour; a green line on the plan is a written size it agrees with, an orange line is one it disagrees with.'),{x:M,y,size:8,font:F,color:gray});y-=20;
 // every measurement, grouped by item
 const PW=255,PH=170,ROW=PH+14;
 for(const k of keys){const L=groups.get(k).slice().sort((a,b)=>a.page-b.page||(a.created||0)-(b.created||0));
  if(y-18-ROW<M)np();page.drawText(fit(`${k}  -  ${totalOf(L)}`,W-2*M,FB,12),{x:M,y,size:12,font:FB});y-=8;
  for(const m of L){if(y-ROW<M){np()}y-=4;const top=y,ev2=E(m),r=measOf(m),sc=mScale(m);
   // picture
   try{const others=S.markups.filter(o=>o.page===m.page);const im=await cropImage(m,ev2,others);const jpg=await D.embedJpg(im.bytes);const s=Math.min(PW/jpg.width,PH/jpg.height),iw=jpg.width*s,ih=jpg.height*s;
    page.drawRectangle({x:M,y:top-PH,width:PW,height:PH,borderColor:line,borderWidth:.6});page.drawImage(jpg,{x:M+(PW-iw)/2,y:top-PH+(PH-ih)/2,width:iw,height:ih})}catch(e){console.warn(e);page.drawText('(picture could not be made)',{x:M+8,y:top-20,size:8,font:F,color:gray})}
   // details
   const x=M+PW+14,tw=W-M-x;let yy=top-12;
   page.drawRectangle({x,y:yy-1,width:8,height:8,color:hexRgb((m.style&&m.style.stroke)||'#888')});
   page.drawText(fit(r?r.text+(r.extra?'  ·  '+r.extra.text:''):'-',tw-14,FB,12),{x:x+14,y:yy,size:12,font:FB,color:BLUE});yy-=15;
   const lbl=[m.label,m.comment].filter(Boolean).join(' - ');if(lbl){page.drawText(fit(lbl,tw,F,9),{x,y:yy,size:9,font:F});yy-=12}
   page.drawText(fit(`${pgName(m.page)}  ·  scale ${sc&&!sc.none?sc.label:'NONE'}${m.height>0?'  ·  height '+ftin(m.height/0.0254):''}${m.depth>0?'  ·  depth '+ftin(m.depth/0.0254):''}`,tw,F,9),{x,y:yy,size:9,font:F,color:gray});yy-=12;
   page.drawText(fit(`Measured by ${m.author||'-'}${m.created?', '+fmtDT(m.created):''}`,tw,F,9),{x,y:yy,size:9,font:F,color:gray});yy-=16;
   for(const t of evidenceText(ev2).slice(0,5)){page.drawRectangle({x,y:yy-1,width:6,height:6,color:t.bad?ORANGE:t.ok?GREEN:line});page.drawText(fit(t.s,tw-12,F,9.5),{x:x+11,y:yy,size:9.5,font:F,color:t.bad?ORANGE:rgb(0,0,0)});yy-=13}
   yy-=4;const st=checkState(m);
   page.drawText(fit(st==='yes'?`Checked by ${m.verified.by}, ${fmtDT(m.verified.at)}`:st==='changed'?`Changed after ${m.verified.by} checked it - not checked again`:'Not checked yet',tw,FB,9.5),{x,y:yy,size:9.5,font:FB,color:st==='yes'?GREEN:ORANGE});
   y=top-ROW;page.drawLine({start:{x:M,y:y+5},end:{x:W-M,y:y+5},thickness:.4,color:line})}
  y-=10}
 pages.forEach((p,i)=>p.drawText(`${i+1} / ${pages.length}`,{x:W-M-30,y:18,size:8,font:F,color:gray}));
 await saveFile(baseName()+'-takeoff-proof.pdf',new Blob([await D.save()],{type:'application/pdf'}))}
 catch(e){console.error(e);toast('Proof report failed: '+(e.message||e))}}

window.PM_EXTRA_CMDS_TOPROOF=()=>[{id:'to:proof',menu:'Tools',label:'Takeoff proof report (PDF)…',key:'',run:reportDialog},
 {id:'to:mark',menu:'Tools',label:'Mark selected measurements as checked',key:'',run:()=>{const s=[...S.sel].map(byId).filter(Boolean).filter(isMeas);if(!s.length)return toast('Select the measurements you checked first');setChecked(s,true);toast(`${s.length} marked as checked`)}}];
window.PMTakeoffProof={evidence,evidenceText,checkAll,checkState,setChecked,reportDialog,makeReport,isMeas};
})();
