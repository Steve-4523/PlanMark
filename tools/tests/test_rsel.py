# Right-button drag draws a dashed selection box in any tool (1.9.4)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9080
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500);await ev("fitPage()");await pg.wait_for_timeout(400)
    await ev("(()=>{for(const b of [[[100,100],[160,150]],[[220,100],[280,150]],[[500,400],[560,450]]]){S.markups.push(newMarkup('rect',1,b,S.defaults.rect))}commit()})()")
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}"
    menu="[...document.querySelectorAll('.wsMenu,.ctxMenu,[class*=Menu]')].filter(e=>e.getBoundingClientRect().width>0&&getComputedStyle(e).position==='fixed').length"
    async def rdrag(a,c,shift=False):
      x=await ev(P,a);y=await ev(P,c)
      if shift: await pg.keyboard.down('Shift')
      await pg.mouse.move(*x);await pg.mouse.down(button='right');await pg.mouse.move((x[0]+y[0])/2,(x[1]+y[1])/2,steps=4);await pg.wait_for_timeout(120)
      mid=await ev("(()=>{const b=document.getElementById('rSelBox');if(!b||b.style.display==='none')return null;const r=b.getBoundingClientRect();return[Math.round(r.width),Math.round(r.height),getComputedStyle(b).borderStyle]})()")
      await pg.mouse.move(*y,steps=4);await pg.mouse.up(button='right')
      if shift: await pg.keyboard.up('Shift')
      await pg.wait_for_timeout(500);return mid
    for tool in ('pan','rect','length'):
      await ev(f"setSel([]);setTool('{tool}')");mid=await rdrag([80,80],[300,170])
      ok(mid and mid[0]>20 and mid[2]=='dashed',f'{tool} tool: a dashed box follows the right-button drag',mid)
      ok(await ev("S.sel.size")==2,f'{tool} tool: letting go selects what the box touched',await ev("S.sel.size"))
      ok(await ev(menu)==0,f'{tool} tool: no right-click menu pops up after the drag',await ev(menu));await pg.keyboard.press('Escape')
    ok(await ev("S.markups.length")==3,'nothing was drawn by the drags',await ev("S.markups.length"))
    await ev("setTool('select')");await rdrag([80,80],[180,170]);n1=await ev("S.sel.size");await rdrag([480,380],[580,470],shift=True);ok(n1==1 and await ev("S.sel.size")==2,'Shift adds to the selection',[n1,await ev("S.sel.size")])
    await rdrag([600,100],[700,200]);ok(await ev("S.sel.size")==0,'a box around nothing clears the selection')
    await pg.wait_for_timeout(700);x=await ev(P,[130,125]);await pg.mouse.click(*x,button='right');await pg.wait_for_timeout(500);ok(await ev("!!document.querySelector('.wsI')&&[...document.querySelectorAll('.wsI')].some(e=>e.getBoundingClientRect().width>0)"),'a plain right-click still opens the menu')
    await pg.keyboard.press('Escape');ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
