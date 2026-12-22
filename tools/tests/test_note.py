# The scale suggestion in the Measure panel does not blink while you pan around (1.9.4)
import asyncio, subprocess, json, sys
from playwright.async_api import async_playwright
PORT=int(sys.argv[2]) if len(sys.argv)>2 else 9081
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory',sys.argv[1] if len(sys.argv)>1 else '/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/scaled.pdf');await pg.wait_for_timeout(3000)
    await ev("(()=>{const l=document.getElementById('left');l.classList.remove('dlCollapsed');l.querySelector('.tabs [data-tab=measure]').click()})()");await ev("fitWidth()");await pg.wait_for_timeout(4000)
    # visit both pages once so each has been read
    await ev("gotoPage(2,true)");await pg.wait_for_timeout(3500);await ev("gotoPage(1,true)");await pg.wait_for_timeout(3500)
    print('note showing before the test:',await ev("!!document.getElementById('sdMeas')"))
    # sample every frame: is the note there?
    await ev("window.__s={n:0,gone:0,flips:0,last:null};window.__go=true;(function f(){if(!__go)return;const on=!!document.getElementById('sdMeas');__s.n++;if(!on)__s.gone++;if(__s.last!==null&&on!==__s.last)__s.flips++;__s.last=on;requestAnimationFrame(f)})()")
    await ev("setTool('pan')");r=await ev("(()=>{const v=viewer.getBoundingClientRect();return[v.left+v.width/2,v.top+v.height/2]})()")
    for i in range(10):   # drag the sheet up and down across the edge between page 1 and page 2, and around inside a page
      await pg.mouse.move(r[0],r[1]+150);await pg.mouse.down();await pg.mouse.move(r[0]+40,r[1]-250,steps=8);await pg.mouse.up();await pg.wait_for_timeout(350)
      await pg.mouse.move(r[0],r[1]-150);await pg.mouse.down();await pg.mouse.move(r[0]-40,r[1]+250,steps=8);await pg.mouse.up();await pg.wait_for_timeout(350)
    await ev("window.__go=false");s=await ev("__s");cur=await ev("S.cur")
    print('frames sampled',s['n'],'| frames with the note missing',s['gone'],'| times it blinked off or on',s['flips'],'| errors',errs[:2])
  srv.kill()
asyncio.run(main())
