# Clicking a search result goes to it and highlights it (1.9.4)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9099
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
HIT="""(()=>{const r=document.querySelector('#pages rect[fill="rgba(250,204,21,.35)"]');if(!r)return null;const b=r.getBoundingClientRect(),v=viewer.getBoundingClientRect();return{in:b.left>=v.left&&b.right<=v.right&&b.top>=v.top&&b.bottom<=v.bottom,dx:Math.round((b.left+b.right)/2-(v.left+v.right)/2),dy:Math.round((b.top+b.bottom)/2-(v.top+v.bottom)/2),cur:S.cur}})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1800,'height':1000})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/real/reiner.pdf');await pg.wait_for_timeout(3500)
    await ev("(()=>{const l=document.getElementById('left');l.classList.remove('dlCollapsed');l.querySelector('.tabs [data-tab=search]').click()})()");await pg.wait_for_timeout(400)
    await pg.fill('#sq','SIMPSON');await ev("doSearch()");await pg.wait_for_timeout(4500)
    n=await ev("document.querySelectorAll('#sRes .res').length");ok(n>3,'the search finds results',n)
    pages=await ev("[...document.querySelectorAll('#sRes .res')].map(e=>+(e.innerText.match(/Page (\\d+)/)||[])[1])")
    far=max(range(len(pages)),key=lambda i:pages[i]);near=min(range(len(pages)),key=lambda i:pages[i])
    for mode in ('continuous','single'):
      await ev(f"PMViews.setMode('{mode}')");await pg.wait_for_timeout(600);await ev("gotoPage(1,true)");await pg.wait_for_timeout(500)
      for name,i in (('a far page',far),('back to an early page',near),('the far one again',far)):
        await pg.locator('#sRes .res').nth(i).click();await pg.wait_for_timeout(500);h=await ev(HIT)
        ok(h and h['in'] and h['cur']==pages[i] and abs(h['dx'])<60 and abs(h['dy'])<60,f'{mode} view: click a result on {name} (page {pages[i]}): it is on screen, in the middle, highlighted',h)
    await pg.wait_for_timeout(2800);ok(await ev(HIT) is None,'the highlight fades after a moment')
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
