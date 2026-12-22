# A placed stamp resizes by dragging a corner, live (1.7.9)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=8979
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500);await ev("fitPage()");await pg.wait_for_timeout(400)
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}"
    await ev("""(()=>{const c=document.createElement('canvas');c.width=300;c.height=100;const x=c.getContext('2d');x.lineWidth=4;x.beginPath();x.moveTo(10,80);x.lineTo(290,20);x.stroke();
      const m=newMarkup('image',1,[[200,300],[350,350]],S.defaults.image);m.img=c.toDataURL('image/png');S.markups.push(m);commit();setTool('select');setSel([m.id])})()""");await ev("PMStyles2.sigFromSel()");await pg.wait_for_timeout(300);await ev("setSel([])")
    await pg.mouse.move(500,300);await pg.keyboard.press('s');await pg.wait_for_timeout(200);xy=await ev(P,[500,500]);await pg.mouse.move(xy[0]-30,xy[1]-30);await pg.mouse.move(*xy,steps=3);await pg.wait_for_timeout(300)
    gh=await ev("(()=>{const g=document.getElementById('stGhost');if(!g||g.style.display==='none')return null;const r=g.getBoundingClientRect();return{w:Math.round(r.width/S.zoom),cx:Math.round(r.left+r.width/2),cy:Math.round(r.top+r.height/2),img:!!g.querySelector('image')}})()");ok(gh and gh['w']==150 and gh['img'] and abs(gh['cx']-xy[0])<=1 and abs(gh['cy']-xy[1])<=1,'while aiming, the stamp rides on the mouse at its real size',(gh,xy))
    await pg.mouse.click(*xy);await pg.wait_for_timeout(400);ok(await ev("(document.getElementById('stGhost')||{style:{display:'none'}}).style.display")=='none','and is gone once placed')
    G="(()=>{const m=S.markups.find(m=>m.type==='cstamp');return{c:m.pts[0].map(Math.round),k:+(+m.style.scale||1).toFixed(2),sel:S.sel.has(m.id),tool:S.tool}})()"
    g=await ev(G);ok(g['c']==[500,500] and g['k']==1,'placed',g)
    print('   after placing:',g)
    ok(await ev("S.markups.filter(m=>m.type==='cstamp').length")==1,'one stamp')
    # grab it by an empty corner of its box (nothing drawn there) and drag, straight after placing
    a=await ev(P,[435,480]);z=await ev(P,[455,500]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*z,steps=5);await pg.mouse.up();await pg.wait_for_timeout(300);g2=await ev(G)
    ok(g2['c']==[520,520] and await ev("S.markups.filter(m=>m.type==='cstamp').length")==1,'straight after placing it drags, even grabbed by a blank part of it',g2)
    a=await ev(P,[520,520]);z=await ev(P,[500,500]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*z,steps=5);await pg.mouse.up();await pg.wait_for_timeout(300)
    if not (await ev(G))['sel']: await pg.mouse.click(*xy);await pg.wait_for_timeout(300)
    h=await ev("[...document.querySelectorAll('[data-h]')].map(e=>e.dataset.h.split('|')[1])");h=[x for x in h if x];ok(h==['z0','z1','z2','z3'],'a selected stamp has four corner handles',h)
    a=await ev(P,[575,525]);mid=await ev(P,[650,550]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*mid,steps=5);await pg.wait_for_timeout(200)
    live=await ev("(()=>{const m=S.markups.find(m=>m.type==='cstamp');const im=document.querySelector('.mk[data-id=\"'+m.id+'\"] image');return{k:+(+m.style.scale).toFixed(2),w:im&&Math.round(+im.getAttribute('width'))}})()")
    ok(live['k']==1.5 and live['w']==225,'it grows on the sheet while dragging, before letting go',live)
    await pg.mouse.up();await pg.wait_for_timeout(300);g=await ev(G);ok(g['k']==1.5 and g['c'] in([538,513],[537,512],[538,512],[537,513]),'bottom-right corner: one and a half times the size, top-left corner stays put',g)
    a=await ev(P,[425,475]);z=await ev(P,[575,525]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*z,steps=5);await pg.mouse.up();await pg.wait_for_timeout(300);g=await ev(G);ok(g['k']==0.5 and abs(g['c'][0]-612.5)<=1 and abs(g['c'][1]-537.5)<=1,'top-left corner shrinks it, bottom-right stays put',g)
    await pg.keyboard.press('Control+z');await pg.wait_for_timeout(300);g=await ev(G);ok(g['k']==1.5,'undo works',g)
    c=await ev(P,[537.5,512.5]);t=await ev(P,[300,300]);await pg.mouse.move(*c);await pg.mouse.down();await pg.mouse.move(*t,steps=5);await pg.mouse.up();await pg.wait_for_timeout(300);g=await ev(G);ok(g['k']==1.5 and abs(g['c'][0]-300)<=1 and abs(g['c'][1]-300)<=1,'dragging the middle still moves it',g)
    # press S, press and drag: it stretches live and lands on release
    await ev("setSel([])");await pg.mouse.move(700,200);await pg.keyboard.press('s');await pg.wait_for_timeout(200)
    a=await ev(P,[100,100]);z=await ev(P,[400,150]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move((a[0]+z[0])/2,(a[1]+z[1])/2,steps=4);await pg.wait_for_timeout(150)
    lv=await ev("(()=>{const g=document.getElementById('stGhost');const r=g.getBoundingClientRect();return{shown:g.style.display!=='none',w:Math.round(r.width/S.zoom),n:S.markups.filter(m=>m.type==='cstamp').length}})()")
    ok(lv['shown'] and lv['w']==150 and lv['n']==1,'press and drag: the stamp stretches under the mouse, nothing placed yet',lv)
    await pg.mouse.move(*z,steps=4);await pg.wait_for_timeout(150);lv=await ev("Math.round(document.getElementById('stGhost').getBoundingClientRect().width/S.zoom)");ok(lv==300,'it keeps stretching as the mouse goes',lv)
    await pg.mouse.up();await pg.wait_for_timeout(400)
    n=await ev("(()=>{const L=S.markups.filter(m=>m.type==='cstamp'),m=L[L.length-1];return{n:L.length,k:+(+m.style.scale).toFixed(2),c:m.pts[0].map(Math.round),ghost:document.getElementById('stGhost').style.display}})()")
    ok(n['n']==2 and n['k']==2 and n['c']==[250,150] and n['ghost']=='none','letting go places it at that size, from where the drag started',n)
    await pg.keyboard.press('Control+z');await pg.wait_for_timeout(200);ok(await ev("S.markups.filter(m=>m.type==='cstamp').length")==1,'one undo takes it away')
    await pg.keyboard.press('s');a=await ev(P,[300,200]);z=await ev(P,[200,100]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*z,steps=5);await pg.mouse.up();await pg.wait_for_timeout(300)
    n=await ev("(()=>{const L=S.markups.filter(m=>m.type==='cstamp'),m=L[L.length-1];return{k:+(+m.style.scale).toFixed(2),c:m.pts[0].map(Math.round)}})()");ok(n['k']==2 and n['c']==[150,150],'dragging up and to the left works too',n)
    await pg.keyboard.press('s');await pg.wait_for_timeout(150);await pg.keyboard.press('Escape');await pg.wait_for_timeout(150);ok(await ev("S.tool")!='cstamp','Esc cancels')
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
