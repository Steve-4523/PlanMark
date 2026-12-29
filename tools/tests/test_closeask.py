# Closing the Windows app after answering "Save changes?" is a proper close, not a crash (1.9.11, report #6).
# The shell closes that window without the usual "closing" events, so the page has to say goodbye itself first.
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9079
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
U=f'http://localhost:{PORT}/index.html'
STUB="""window.pmDesktop={isDesktop:true,webVersion:'9.9.9',version:'1.5.2',reload(){},onOpenFile(){},onUpdateReady(){},checkForUpdates:async()=>({state:'up-to-date',version:'9.9.9'}),
 saveFile:async()=>({ok:true}),saveFileAs:async()=>({ok:true,path:'C:\\\\t\\\\five.pdf',name:'five.pdf'}),trackPath(){},pathForFile(){return ''},setDirty(n){window.__dirty=n},recoveryPut(){},recoveryDrop(){},recoveryAll(){return []},
 onCloseRequest(cb){window.__close=cb},closeWindow(){window.__closed=1}};"""
crashes=lambda t:[l for l in t.split('\n') if ' CRASH ' in l]
async def kill(cx,pg):                                   # what the shell's destroy() does: the window is gone, no closing events
  cdp=await cx.new_cdp_session(pg)
  try: await asyncio.wait_for(cdp.send('Page.crash'),3)
  except Exception: pass
  await asyncio.sleep(.6)
async def start(cx):
  pg=await cx.new_page();await pg.goto(U);await pg.wait_for_timeout(2500);return pg
async def dirty(pg):
  await pg.set_input_files('#fileIn','/home/claude/t/five.pdf');await pg.wait_for_timeout(5000)
  await pg.evaluate("(()=>{const m=newMarkup('rect',1,[[100,100],[200,160]],S.defaults.rect);S.markups.push(m);commit()})()");await pg.wait_for_timeout(1500)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=await b.new_context(viewport={'width':1500,'height':900});pg=await cx.new_page()
    await pg.goto(U);await pg.evaluate("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await cx.add_init_script(STUB);await pg.reload();await pg.wait_for_timeout(2500)
    ends=lambda t:len([l for l in t.split('\n') if ' END ' in l and 'save question' in l]);n=0
    for ans in ('discard','save'):
      await dirty(pg);d=await pg.evaluate("window.__dirty||[]");ok(len(d)==1,f'{ans}: the file counts as unsaved',d)
      await pg.evaluate(f"__close('{ans}')");await pg.wait_for_timeout(2500)
      ok(await pg.evaluate("window.__closed||0")==1,f'{ans}: the page asks the shell to close the window')
      await kill(cx,pg);pg=await start(cx);t=await pg.evaluate("PMLog.text()");n+=1
      ok(not crashes(t),f'{ans}: the next start does not call that close a crash',crashes(t))
      ok(ends(t)==n,f'{ans}: the log shows the window was closed',ends(t))
    # the close is asked for but the window stays (shell did not close it) and dies later: that is still a crash
    await dirty(pg);await pg.evaluate("__close('discard')");await pg.wait_for_timeout(13000)
    await kill(cx,pg);pg=await start(cx);c=crashes(await pg.evaluate("PMLog.text()"))
    ok(len(c)==1,'a window that stayed open after all and died later is still reported',c)
    # and a plain crash
    await dirty(pg);await kill(cx,pg);pg=await start(cx);c=crashes(await pg.evaluate("PMLog.text()"))
    ok(len(c)==2,'a real crash is still reported',c)
    print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
