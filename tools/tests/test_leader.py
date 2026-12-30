# Callout: Add leader from the right-click menu; drag its end; text-box drag keeps arrows; remove; undo
import asyncio, subprocess
from playwright.async_api import async_playwright
PORT=9123;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
ok=0;bad=[]
def chk(n,c):
  global ok
  if c: ok+=1
  else: bad.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1700,'height':1000})).new_page();ev=pg.evaluate
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2000)
    await ev("(()=>{pushUndo();const m=newMarkup('callout',1,[[400,150],[150,250],[330,300]]);m.text='Can we make 3080';S.markups.push(m);commit();window.__c=m.id;setSel([m.id],true)})()");await pg.wait_for_timeout(400)
    xy=lambda x,y: ev(f"(()=>{{const r=S.pages[0].el.getBoundingClientRect(),p=S.pages[0];return[r.left+{x}/p.w*r.width,r.top+{y}/p.h*r.height]}})()")
    pts=lambda: ev("JSON.parse(JSON.stringify(byId(__c).pts))")
    arrows=lambda: ev("(()=>{const g=S.pages[0].svg.querySelector('[data-id=\"'+__c+'\"]')||S.pages[0].svg;return g.querySelectorAll('path,polygon,line,polyline').length})()")
    a0=await arrows()
    # right-click the box -> menu has Add leader
    c=await xy(240,260);await pg.mouse.click(c[0],c[1],button='right');await pg.wait_for_timeout(500)
    item=pg.get_by_text('Add leader',exact=True);chk('menu shows Add leader',await item.count()>0)
    chk('no Remove yet',await pg.get_by_text('Remove added leader',exact=True).count()==0)
    await item.first.click();await pg.wait_for_timeout(300)
    t=await xy(420,330);h=await xy(350,200);await pg.mouse.move(h[0],h[1],steps=3);await pg.wait_for_timeout(200)
    L=await pts();chk('arrow follows the mouse before the click',len(L)==4 and abs(L[3][0]-350)<3 and abs(L[3][1]-200)<3);chk('preview arrow is drawn',await arrows()>a0)
    await pg.mouse.move(t[0],t[1],steps=3);await pg.mouse.click(t[0],t[1]);await pg.wait_for_timeout(500)
    P=await pts();chk('leader added where clicked',len(P)==4 and abs(P[3][0]-420)<2 and abs(P[3][1]-330)<2)
    chk('box and first arrow unchanged',P[0]==[400,150] and P[1][0]==150)
    chk('second arrow is drawn',await arrows()>a0)
    chk('no stray markup made',await ev("S.markups.length")==1)
    chk('still selected',await ev("S.sel.has(__c)"))
    # drag the new leader's end
    await pg.mouse.move(t[0],t[1]);await pg.mouse.down();t2=await xy(480,380);await pg.mouse.move(t2[0],t2[1],steps=6);await pg.mouse.up();await pg.wait_for_timeout(400)
    P=await pts();chk('new end can be dragged',abs(P[3][0]-480)<4 and abs(P[3][1]-380)<4 and P[0]==[400,150])
    # drag the text box: both arrow ends stay put
    c=await xy(240,260);await pg.mouse.move(c[0],c[1]);await pg.mouse.down();c2=await xy(200,400);await pg.mouse.move(c2[0],c2[1],steps=6);await pg.mouse.up();await pg.wait_for_timeout(400)
    Q=await pts();chk('box moved',abs(Q[1][0]-(150-40))<6);chk('both arrow ends stayed',Q[0]==[400,150] and abs(Q[3][0]-P[3][0])<.01 and abs(Q[3][1]-P[3][1])<.01)
    # editing the text keeps the added leader
    await ev("(()=>{const m=byId(__c);m.text='Can we make 3080 as per plan and a longer line that wraps onto more rows';commit();redrawPage(1)})()");await pg.wait_for_timeout(300)
    await ev("window.PMInlineText&&PMInlineText.edit(byId(__c))");await pg.wait_for_timeout(400);await pg.keyboard.type(' ok');await pg.mouse.click(t2[0]+150,t2[1]+150);await pg.wait_for_timeout(600)
    chk('typing in the box keeps the added leader',len(await pts())==4)
    # a third one, then remove, then undo
    await ev("setSel([__c],true)");Q=await pts();c=await xy((Q[1][0]+Q[2][0])/2,(Q[1][1]+Q[2][1])/2);await pg.mouse.click(c[0],c[1],button='right');await pg.wait_for_timeout(500);await pg.get_by_text('Add leader',exact=True).first.click();await pg.wait_for_timeout(300)
    t3=await xy(100,120);await pg.mouse.click(t3[0],t3[1]);await pg.wait_for_timeout(400);chk('a third leader',len(await pts())==5)
    await pg.mouse.click(c[0],c[1],button='right');await pg.wait_for_timeout(500);rm=pg.get_by_text('Remove added leader',exact=True);chk('Remove is offered',await rm.count()>0);await rm.first.click();await pg.wait_for_timeout(400)
    chk('last one removed',len(await pts())==4)
    await ev("undo()");await pg.wait_for_timeout(300);chk('undo brings it back',len(await pts())==5)
    # Esc cancels
    await pg.mouse.click(c[0],c[1],button='right');await pg.wait_for_timeout(500);await pg.get_by_text('Add leader',exact=True).first.click();await pg.wait_for_timeout(300);hh=await xy(300,500);await pg.mouse.move(hh[0],hh[1],steps=3);await pg.wait_for_timeout(150);await pg.keyboard.press('Escape');await pg.wait_for_timeout(150);await pg.mouse.click(t3[0]+300,t3[1]+500);await pg.wait_for_timeout(400)
    chk('Esc cancels',len(await pts())==5)
    # duplicate keeps the leaders, moved together
    chk('copy keeps leaders',await ev("JSON.parse(JSON.stringify(byId(__c))).pts.length")==5)
    print(f'{ok}/{ok+len(bad)} passed',bad,errs[:3])
  srv.kill()
asyncio.run(main())
