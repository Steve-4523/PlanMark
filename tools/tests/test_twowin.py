# A second window is not mistaken for a crash; a real crash is still noticed with another window open (1.9.8, report #5)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9078
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
U=f'http://localhost:{PORT}/index.html'
crashes=lambda t:[l for l in t.split('\n') if ' CRASH ' in l]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=await b.new_context(viewport={'width':1500,'height':900});pg=await cx.new_page()
    await pg.goto(U);await pg.evaluate("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(2000)
    await pg.set_input_files('#fileIn','/home/claude/t/five.pdf');await pg.wait_for_timeout(6500)
    pg2=await cx.new_page();await pg2.goto(U);await pg2.wait_for_timeout(2500)
    ok(not crashes(await pg2.evaluate("PMLog.text()")),'opening a second window is not called a crash',crashes(await pg2.evaluate("PMLog.text()")))
    ok(await pg.evaluate("S.pages.length")==5,'the first window is still working')
    await pg2.reload();await pg2.wait_for_timeout(2500);ok(not crashes(await pg2.evaluate("PMLog.text()")),'reloading the second window is not called a crash')
    await pg2.close();await pg.wait_for_timeout(500);pg3=await cx.new_page();await pg3.goto(U);await pg3.wait_for_timeout(2500)
    ok(not crashes(await pg3.evaluate("PMLog.text()")),'closing one window and opening another is not called a crash')
    # the first window really crashes while another is open
    cdp=await cx.new_cdp_session(pg)
    try: await asyncio.wait_for(cdp.send('Page.crash'),3)
    except Exception: pass
    await asyncio.sleep(.6);pg4=await cx.new_page();await pg4.goto(U);await pg4.wait_for_timeout(2500)
    c=crashes(await pg4.evaluate("PMLog.text()"));ok(len(c)==1 and 'five.pdf' in c[0],'a real crash is still noticed while another window is open',c)
    pg5=await cx.new_page();await pg5.goto(U);await pg5.wait_for_timeout(2500)
    ok(len(crashes(await pg5.evaluate("PMLog.text()")))<=1,'and it is reported once, not at every start',crashes(await pg5.evaluate("PMLog.text()")))
    n=await pg5.evaluate("Object.keys(localStorage).filter(k=>k.indexOf('pm:log:alive')===0).length");ok(n==3,'no old notes pile up (one per open window)',n)
    # a note left by 1.9.7: an old one is a crash, a fresh one may be a window that has not updated yet
    await pg5.evaluate("localStorage.setItem('pm:log:alive',JSON.stringify({at:'2026-01-01 10:00:00',mem:'1/2 MB',last:'old work',clean:false}))")
    pg6=await cx.new_page();await pg6.goto(U);await pg6.wait_for_timeout(2500);c=crashes(await pg6.evaluate("PMLog.text()"))
    ok(any('old work' in l for l in c),'a crash left by the older version is still reported',c)
    ok(await pg6.evaluate("localStorage.getItem('pm:log:alive')")is None,'and its note is cleared')
    print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
