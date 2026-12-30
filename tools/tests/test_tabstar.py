# Unsaved changes: a star right after the tab name, visible even when a long name is cut short
import asyncio, subprocess, shutil
from playwright.async_api import async_playwright
PORT=9129;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
ok=0;bad=[]
def chk(n,c):
  global ok
  if c: ok+=1
  else: bad.append(n)
async def main():
  shutil.copy('/home/claude/t/plan.pdf','/tmp/A very long plan set name that will certainly be cut short in the tab - Permit Set Rev 3.pdf')
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);ctx=await b.new_context(viewport={'width':1600,'height':950});await ctx.add_init_script("window.pmDesktop=new Proxy({webVersion:'1.9.14',version:'1.5.2',saveFile:async()=>({ok:true}),checkForUpdates:async()=>({state:'up-to-date',version:'1.9.14'})},{get:(t,k)=>k in t?t[k]:(typeof k==='string'&&!/^(then|toJSON)$/.test(k)?()=>undefined:undefined)})");pg=await ctx.new_page();ev=pg.evaluate
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/five.pdf');await pg.wait_for_timeout(1800)
    await pg.set_input_files('#fileIn','/tmp/A very long plan set name that will certainly be cut short in the tab - Permit Set Rev 3.pdf');await pg.wait_for_timeout(2200)
    star="[...document.querySelectorAll('#tabBar .dtab')].map(t=>{const s=t.querySelector('.dty'),r=s&&s.getBoundingClientRect(),n=t.querySelector('.nm').getBoundingClientRect(),x=t.querySelector('.cx').getBoundingClientRect();return{name:t.querySelector('.nm').textContent.slice(0,12),cut:t.querySelector('.nm').scrollWidth>t.querySelector('.nm').clientWidth+1,shown:!!(r&&r.width>0),after:!!(r&&r.left>=n.right-1&&r.right<=x.left+1),on:t.classList.contains('on')}})"
    T=await ev(star);chk('two tabs, no star yet',len(T)==2 and not any(t['shown'] for t in T));chk('long name is cut short',T[1]['cut'])
    await ev("(()=>{pushUndo();S.markups.push(newMarkup('rect',1,[[50,50],[150,120]]));commit()})()");await pg.wait_for_timeout(1200)
    T=await ev(star);chk('star shows on the changed tab',T[1]['shown'] and not T[0]['shown']);chk('star sits between the name and the close button',T[1]['after'])
    await ev("document.querySelector('#tabBar .dtab').click()");await pg.wait_for_timeout(1500)
    T=await ev(star);chk('star stays after switching tabs',T[1]['shown'] and not T[0]['shown'] and T[0]['on'])
    await ev("document.querySelectorAll('#tabBar .dtab')[1].click()");await pg.wait_for_timeout(1500)
    await ev("PMWorkspace.CMDS.find(c=>c.id==='splitv').run()");await pg.wait_for_timeout(1500)
    chk('star shows in the other pane too',await ev("[...document.querySelectorAll('.vw2wrap.pnOn .dtab .dty')].some(s=>s.getBoundingClientRect().width>0)"))
    await ev("PMWorkspace.CMDS.find(c=>c.id==='unsplit').run()");await pg.wait_for_timeout(600)
    await ev("undo()");await pg.wait_for_timeout(1200)
    T=await ev(star);chk('star goes away when the change is undone',not any(t['shown'] for t in T))
    print(f'{ok}/{ok+len(bad)} passed',bad,errs[:3]);
    if bad: print(T)
  srv.kill()
asyncio.run(main())
