import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9086
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for dl in (True,False):
      pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
      await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:tips','\"off\"');"+("localStorage.setItem('pm:dl','true')" if dl else ""));await pg.reload();await pg.wait_for_timeout(1500)
      await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500)
      name='Revu layout' if dl else 'classic layout'
      vis="(()=>{const r=document.getElementById('right').getBoundingClientRect();return r.width>50&&getComputedStyle(document.getElementById('right')).display!=='none'})()"
      if dl: await ev("PMRevu.props(true)");await pg.wait_for_timeout(300)
      ok(await ev(vis),f'{name}: Properties panel is open');ok(await ev("document.getElementById('propsHide').getBoundingClientRect().width>8"),f'{name}: it has an ✕ in its title bar')
      await pg.locator('#propsHide').click();await pg.wait_for_timeout(500);ok(not await ev(vis),f'{name}: ✕ hides it');await pg.wait_for_timeout(1200);ok(not await ev(vis),f'{name}: and it stays hidden')
      await pg.keyboard.press('Alt+p');await pg.wait_for_timeout(500);ok(await ev(vis),f'{name}: Alt+P brings it back')
      if dl:
        await ev("(()=>{const m=newMarkup('rect',1,[[100,100],[200,160]],S.defaults.rect);S.markups.push(m);commit();setTool('select');setSel([m.id])})()");await pg.wait_for_timeout(300);await pg.locator('#propsHide').click();await pg.wait_for_timeout(500);ok(not await ev(vis),f'{name}: ✕ hides it with something selected too')
      ok(not errs,f'{name}: no errors',errs)
    print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
