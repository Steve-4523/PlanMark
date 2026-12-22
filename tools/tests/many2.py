import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
PORT=9112;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory',sys.argv[1]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1920,'height':1030})).new_page();ev=pg.evaluate
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await ev("window.__lt=[];new PerformanceObserver(l=>{for(const e of l.getEntries())__lt.push(Math.round(e.duration))}).observe({entryTypes:['longtask']})")
    await pg.set_input_files('#fileIn','/home/claude/t/many.pdf');await pg.wait_for_function("typeof S!=='undefined'&&S.markups.length>1000",timeout=90000);await pg.wait_for_timeout(20000)
    lt=await ev("__lt.splice(0)");print('opening + 20 s: frozen',sum(lt),'ms, worst',max(lt or [0]))
    r=await ev("(()=>{const a=viewer.getBoundingClientRect();return[a.left+a.width/2,a.top+a.height/2]})()")
    for shown in (False,True):
      if shown: await ev("document.getElementById('dlMLBtn').click()");await pg.wait_for_timeout(2500);await ev('__lt.splice(0)')
      vis=await ev("(()=>{const b=document.getElementById('mlBody');return b.getClientRects().length>0&&b.clientHeight>0})()")
      await ev("__lt.splice(0)")
      for i in range(5):
        await ev("setTool('rect')");await pg.mouse.move(r[0]-200+i*40,r[1]-100);await pg.mouse.down();await pg.mouse.move(r[0]-100+i*40,r[1],steps=4);await pg.mouse.up();await pg.wait_for_timeout(900)
      for i in range(4): await pg.keyboard.press('Control+z');await pg.wait_for_timeout(700)
      lt=await ev("__lt.splice(0)");print('list shown' if vis else 'list hidden',': 5 rectangles + 4 undos: frozen',sum(lt),'ms, worst',max(lt or [0]),'| rows in list',await ev("document.querySelectorAll('#mlBody tr[data-id]').length"),'markups',await ev("S.markups.length"))
    await pg.wait_for_timeout(2500);print('rows after a moment',await ev("document.querySelectorAll('#mlBody tr[data-id]').length"),'stale sheets',await ev("S.pages.filter(p=>p._stale).length"))
    print('errors',list(dict.fromkeys(errs))[:4])
  srv.kill()
asyncio.run(main())
