/* PlanMark — paste a picture from the clipboard (Windows Snipping Tool, Print Screen, a copied image)
   straight onto the drawing with Ctrl+V, like Bluebeam. The picture lands where the mouse is (or in the
   middle of the visible page), at the same size it had on screen, as a normal Image markup that can be
   moved, resized, cropped and undone.
   Ctrl+V still pastes copied markups when the clipboard holds no picture. Copying markups in PlanMark also
   puts a short note on the system clipboard, so whatever was copied LAST wins (a snip taken after copying
   markups pastes the snip; markups copied after a snip paste the markups). */
(function(){
'use strict';
const MAXPX=2400; // longest side kept for very large pictures (keeps files small)
let MOUSE=null;   // {page, x, y} while the pointer is over a page
viewer.addEventListener('pointermove',e=>{const p=S.pages.find(q=>{const r=q.el.getBoundingClientRect();return e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom});MOUSE=p?{page:p.num,x:e.clientX,y:e.clientY}:null});
viewer.addEventListener('pointerleave',()=>{MOUSE=null});

const editable=t=>!!(t&&t.closest&&(t.closest('input,textarea,select,[contenteditable=""],[contenteditable="true"]')));
const modalOpen=()=>{const m=document.getElementById('modalBg');return !!(m&&m.classList.contains('on'))};

// Copying markups also writes a marker to the system clipboard, so an older snip doesn't win over a newer copy.
const MARK='PlanMark markups (paste inside PlanMark with Ctrl+V)';
const _cs=copySel;copySel=function(){const r=_cs.apply(this,arguments);if(S.sel.size)try{navigator.clipboard&&navigator.clipboard.writeText(MARK).catch(()=>{})}catch(_){}return r};

// Ctrl+V: hold the normal markup paste for a moment so the browser can deliver the clipboard contents first.
let pend=null;
window.addEventListener('keydown',e=>{
 if(!(e.ctrlKey||e.metaKey)||e.shiftKey||e.altKey||e.key.toLowerCase()!=='v')return;
 if(editable(e.target)||modalOpen()||!S.pages.length)return;
 e.stopImmediatePropagation(); // the old handler would paste markups straight away
 const at=MOUSE&&Object.assign({},MOUSE),me={at,done:false};pend=me;
 setTimeout(()=>{if(pend===me)pend=null;if(!me.done)pasteMarkups(at)},60);
},true);

function pasteMarkups(at){
 if(!S.clip||!S.clip.length)return;
 const p=at&&S.pages[at.page-1];
 if(p&&window.PMWorkspace&&PMWorkspace.pasteAt){PMWorkspace.pasteAt(p.num,toPt({clientX:at.x,clientY:at.y},p));return}
 paste(false);
}

function imageFile(cd){if(!cd)return null;for(const it of cd.items||[])if(it.kind==='file'&&/^image\//.test(it.type)){const f=it.getAsFile();if(f)return f}
 for(const f of cd.files||[])if(/^image\//.test(f.type))return f;return null}

document.addEventListener('paste',e=>{
 if(editable(e.target)||modalOpen())return;
 const me=pend,f=imageFile(e.clipboardData);
 if(!f)return; // no picture: the held markup paste goes ahead
 if(me)me.done=true;
 e.preventDefault();
 if(!S.pages.length)return toast('Open a drawing first, then paste the picture');
 placeFile(f,me?me.at:MOUSE);
});

const readUrl=f=>new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(f)});
const loadImg=src=>new Promise((ok,no)=>{const im=new Image();im.onload=()=>ok(im);im.onerror=no;im.src=src});

async function placeFile(f,at){
 let url,im;
 try{url=await readUrl(f);im=await loadImg(url)}catch(err){return toast("That picture couldn't be read")}
 let w=im.naturalWidth,h=im.naturalHeight;if(!w||!h)return toast("That picture is empty");
 if(Math.max(w,h)>MAXPX){const k=MAXPX/Math.max(w,h),c=document.createElement('canvas');c.width=Math.round(w*k);c.height=Math.round(h*k);
  c.getContext('2d').drawImage(im,0,0,c.width,c.height);url=c.toDataURL('image/png');}
 placeImage(url,w,h,at);
}

// Put the picture on the page: same size it had on screen, centred on the mouse (or the middle of the view), kept on the page.
function placeImage(url,w,h,at){
 let p=at&&S.pages[at.page-1],cx,cy;
 if(!p)p=S.pages[S.cur-1]||S.pages[0];
 const r=p.el.getBoundingClientRect(),dpr=window.devicePixelRatio||1,perPx=p.w/r.width; // page units per screen pixel
 let pw=w/dpr*perPx,ph=h/dpr*perPx;
 const fit=Math.min(1,p.w*.9/pw,p.h*.9/ph);pw*=fit;ph*=fit;
 if(at&&at.page===p.num){[cx,cy]=toPt({clientX:at.x,clientY:at.y},p)}
 else{const vr=viewer.getBoundingClientRect(),x0=Math.max(r.left,vr.left),x1=Math.min(r.right,vr.right),y0=Math.max(r.top,vr.top),y1=Math.min(r.bottom,vr.bottom);
  [cx,cy]=x1>x0&&y1>y0?toPt({clientX:(x0+x1)/2,clientY:(y0+y1)/2},p):[p.w/2,p.h/2]}
 let x=Math.min(Math.max(cx-pw/2,0),Math.max(0,p.w-pw)),y=Math.min(Math.max(cy-ph/2,0),Math.max(0,p.h-ph));
 const m=newMarkup('image',p.num,[[x,y],[x+pw,y+ph]],Object.assign({},S.defaults.image||{}));
 m.img=url;m.subject='Pasted picture';
 pushUndo();S.markups.push(m);
 if(S.tool!=='select')setTool('select');
 setSel([m.id]);commit();
 toast('Picture pasted — drag to move it, drag a corner to resize');
 return m;
}

window.PMPasteImg={placeImage,placeFile};
})();
