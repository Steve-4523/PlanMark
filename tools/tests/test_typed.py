# Typed sizes on a measurement: main number and each side, by double-click on the sheet and from Properties
import asyncio, subprocess, sys
from playwright.async_api import async_playwright
PORT=9120;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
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
    # a rectangle perimeter with side lengths shown, and a plain length
    await ev("""(()=>{pushUndo();const p=newMarkup('perimeter',1,[[100,100],[400,100],[400,300],[100,300]]);p.style.segs=true;S.markups.push(p);const l=newMarkup('length',1,[[100,400],[400,400]]);S.markups.push(l);commit();window.__p=p.id;window.__l=l.id})()""")
    await pg.wait_for_timeout(400)
    svg=lambda: ev("S.pages[0].svg.textContent")
    xy=lambda x,y: ev(f"(()=>{{const r=S.pages[0].el.getBoundingClientRect(),p=S.pages[0];return[r.left+{x}/p.w*r.width,r.top+{y}/p.h*r.height]}})()")
    before=await svg()
    # 1 double-click the top side's number -> box opens with the measured size
    c=await xy(250,100-8);await pg.mouse.dblclick(c[0],c[1]);await pg.wait_for_timeout(300)
    chk('box opens on a side',await ev("!!document.getElementById('dimEdit')"))
    meas=await ev("(document.getElementById('dimEdit')||{}).value")
    chk('box holds the measured side',bool(meas) and meas==await ev("pmSegMeasured(byId(__p),0)"))
    await pg.keyboard.type('126"');await pg.keyboard.press('Enter');await pg.wait_for_timeout(400)
    chk('typed side stored',await ev("byId(__p).segText&&byId(__p).segText[0]")=='126"')
    chk('typed side drawn','126"' in await svg())
    chk('other sides unchanged',(await svg()).count(await ev("pmSegMeasured(byId(__p),1)"))>=1)
    # 2 double-click the middle number -> main size
    c=await xy(250,200);await pg.mouse.dblclick(c[0],c[1]);await pg.wait_for_timeout(300)
    chk('box opens on the main number',await ev("!!document.getElementById('dimEdit')"))
    await pg.keyboard.type('RO 126 x 96');await pg.keyboard.press('Enter');await pg.wait_for_timeout(400)
    chk('typed main stored',await ev("byId(__p).dimText")=='RO 126 x 96');chk('typed main drawn','RO 126 x 96' in await svg())
    chk('list/total keeps the measured size','RO 126' not in await ev("measLabel(byId(__p))"))
    # 3 plain length by double-click
    c=await xy(250,400-6);await pg.mouse.dblclick(c[0],c[1]);await pg.wait_for_timeout(300)
    chk('box opens on a length',await ev("!!document.getElementById('dimEdit')"))
    await pg.keyboard.type("10'");await pg.keyboard.press('Enter');await pg.wait_for_timeout(400)
    chk('typed length drawn',await ev("byId(__l).dimText")=="10'" and "10'" in await svg())
    # 4 Enter without typing keeps the measured size
    c=await xy(400+8,200);await pg.mouse.dblclick(c[0],c[1]);await pg.wait_for_timeout(300);await pg.keyboard.press('Enter');await pg.wait_for_timeout(300)
    chk('Enter alone changes nothing',await ev("byId(__p).segText[1]===undefined"))
    # 5 clearing goes back to measured; undo works
    c=await xy(250,100-8);await pg.mouse.dblclick(c[0],c[1]);await pg.wait_for_timeout(300);await pg.keyboard.press('Control+a');await pg.keyboard.press('Delete');await pg.keyboard.press('Enter');await pg.wait_for_timeout(400)
    chk('cleared side is measured again','126"' not in await svg() and not await ev("!!(byId(__p).segText&&byId(__p).segText[0])"))
    await pg.keyboard.press('Escape');await ev("undo()");await pg.wait_for_timeout(400);chk('undo brings the typed side back','126"' in await svg())
    # 6 Properties boxes when the measurement is selected
    await ev("setSel([__p],true);PMRevu.props(true)");await pg.wait_for_timeout(600)
    await ev("(()=>{const t=[...document.querySelectorAll('#props *')].find(e=>e.textContent.trim()==='Measure'&&e.children.length===0);if(t)t.click()})()");await pg.wait_for_timeout(400)
    n=await ev("document.querySelectorAll('#props [data-mtx]').length");chk('Properties shows main + 4 sides',n==5)
    chk('side box shows typed value',await ev("(document.querySelector('#props [data-mtx=\"0\"]')||{}).value")=='126"')
    await pg.fill('#props [data-mtx="2"]','10\'-3"');await pg.keyboard.press('Tab');await pg.wait_for_timeout(500)
    chk('typed in Properties is drawn',await ev("byId(__p).segText[2]")=="10'-3\"" and "10'-3\"" in await svg())
    await pg.fill('#props [data-mtx="main"]','');await pg.keyboard.press('Tab');await pg.wait_for_timeout(500)
    chk('blank main in Properties = measured',await ev("!byId(__p).dimText") and 'RO 126' not in await svg())
    # 7 survives save/reload of the markup data
    chk('kept when copied as data',await ev("JSON.parse(JSON.stringify(byId(__p))).segText[0]")=='126"')
    # 8 a plain double-click elsewhere opens nothing
    await pg.keyboard.press('Escape');c=await xy(520,620);await pg.mouse.dblclick(c[0],c[1]);await pg.wait_for_timeout(300);chk('no box away from numbers',not await ev("!!document.getElementById('dimEdit')"))
    print(f'{ok}/{ok+len(bad)} passed',bad,errs[:3])
  srv.kill()
asyncio.run(main())
