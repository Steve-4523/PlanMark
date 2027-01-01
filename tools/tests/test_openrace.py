# Two files handed to the Windows app at the same moment both open, one after the other (1.9.16, report #8:
# one file was lost and the log said "Transport destroyed")
import asyncio, subprocess, json, base64
from playwright.async_api import async_playwright
PORT=9079
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
U=f'http://localhost:{PORT}/index.html'
b64=lambda f:base64.b64encode(open('/home/claude/t/'+f,'rb').read()).decode()
STUB="""
window.__files=%s;window.__gap=%d;
window.pmDesktop={version:'1.5.2',webVersion:'0',reload(){},checkForUpdates:async()=>({}),onUpdateReady(){},newWindow(){},pathForFile(){return ''},lockCheck:async()=>null,
 onOpenFile(cb){if(window.__sent)return;window.__sent=1;const dec=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));let d=0;for(const f of window.__files){setTimeout(()=>cb({name:f.name,bytes:dec(f.b),path:''}),d);d+=window.__gap}}};
"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for gap in (0,5,20):
      cx=await b.new_context(viewport={'width':1414,'height':912});pg=await cx.new_page()
      await pg.goto(U);await pg.evaluate("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')")
      await pg.add_init_script(STUB%(json.dumps([{'name':'five.pdf','b':b64('five.pdf')},{'name':'plan.pdf','b':b64('plan.pdf')}]),gap))
      await pg.reload();await pg.wait_for_timeout(5000)
      tabs=await pg.evaluate("[...document.querySelectorAll('#tabBar .dtab .nm')].map(e=>e.textContent)")
      ok(tabs==['five.pdf','plan.pdf'],f'both files open, in order ({gap} ms apart)',tabs)
      errs=[l for l in (await pg.evaluate("PMLog.text()")).split('\n') if ' ERROR ' in l];ok(not errs,f'no error in the log ({gap} ms apart)',errs)
      ok(await pg.evaluate("S.fileName")=='plan.pdf' and await pg.evaluate("S.pages.length")==1,f'the last file is the one showing ({gap} ms apart)')
      await pg.evaluate("document.querySelector('#tabBar .dtab .nm').click()");await pg.wait_for_timeout(800)
      ok(await pg.evaluate("S.fileName")=='five.pdf' and await pg.evaluate("S.pages.length")==5,f'the first file is complete ({gap} ms apart)')
      await cx.close()
    await b.close()
  print(f'{len(OK)}/{len(OK)+len(BAD)} passed')
try: asyncio.run(main())
finally: srv.kill()
