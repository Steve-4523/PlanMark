# Ctrl + wheel scrolls through the pages, in every page view (1.7.5)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=8975
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/five.pdf');await pg.wait_for_timeout(2500)
    st="({z:+S.zoom.toFixed(3),top:Math.round(viewer.scrollTop),cur:S.cur})"
    async def wheel(n,dy,gap=350):
      for i in range(n):
        await pg.mouse.wheel(0,dy);await pg.wait_for_timeout(gap)
    async def mode(m,fit="fitPage()"):
      await ev(f"PMViews.setMode('{m}')");await pg.wait_for_timeout(500);await ev("gotoPage(1,true)");await ev(fit);await pg.wait_for_timeout(400);await ev("setTool('pan')");await pg.mouse.move(700,500)
    await mode('continuous');a=await ev(st);await wheel(1,300);z=await ev(st);ok(z['z']<a['z'],'plain wheel still zooms',(a,z));await ev("fitPage()");await pg.wait_for_timeout(300);a=await ev(st)
    await pg.keyboard.down('Control');await wheel(8,300,120);c=await ev(st);ok(c['z']==a['z'] and c['cur']>=3,'continuous: Ctrl+wheel scrolls down the pages',(a,c))
    await pg.keyboard.up('Control')
    await mode('single');a=await ev(st);await pg.keyboard.down('Control');await wheel(1,300);c=await ev(st);ok(c['cur']==2 and c['z']==a['z'],'one-page view, whole page showing: a notch goes to the next page',(a,c))
    await wheel(2,300);c=await ev(st);ok(c['cur']==4,'and on to the next ones',c)
    await wheel(1,-300);c=await ev(st);ok(c['cur']==3,'wheel up goes back a page',c)
    await wheel(6,300,40);c=await ev(st);ok(c['cur']<=5 and c['cur']>=4,'a fast flick does not skip the whole document',c);await wheel(3,300);c=await ev(st);ok(c['cur']==5,'stops at the last page',c)
    await pg.keyboard.up('Control')
    await mode('single',"fitWidth()");await ev("setZoom(S.zoom*2)");await pg.wait_for_timeout(400);await ev("gotoPage(1,true)");await pg.wait_for_timeout(300);a=await ev(st)
    await pg.keyboard.down('Control');await wheel(2,300);c=await ev(st);ok(c['cur']==1 and c['top']>a['top'],'zoomed in: it first scrolls down the page',(a,c))
    await wheel(12,300);c=await ev(st);r=await ev("(()=>{const r=S.pages[S.cur-1].el.getBoundingClientRect(),v=viewer.getBoundingClientRect();return{top:Math.round(r.top-v.top),bot:Math.round(r.bottom-v.bottom)}})()")
    ok(c['cur']>1,'then reaches the next page',c)
    await ev("gotoPage(3,true)");await pg.wait_for_timeout(300);await ev("viewer.scrollTop=viewer.scrollHeight");await pg.wait_for_timeout(200);await wheel(1,300);c=await ev(st);r=await ev("(()=>{const r=S.pages[S.cur-1].el.getBoundingClientRect(),v=viewer.getBoundingClientRect();return{top:Math.round(r.top-v.top),bot:Math.round(r.bottom-v.bottom)}})()")
    ok(c['cur']==4 and 0<=r['top']<=30,'the new page starts at its top',(c,r))
    await pg.keyboard.up('Control')
    await mode('continuous');await ev("PMWorkspace.prefs&&0");await ev("(()=>{const p=JSON.parse(localStorage.getItem('pm:ws:prefs')||'{}');return Object.keys(localStorage).filter(k=>/ws/.test(k))})()")
    await pg.keyboard.up('Control');ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
