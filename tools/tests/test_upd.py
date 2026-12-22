# The updater never reloads over an open, unsaved file (1.9.0) - run with a stand-in for the Windows shell
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9051
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
STUB="window.pmDesktop={webVersion:'1.8.9',version:'1.5.2',reload(){window.__reloaded=(window.__reloaded||0)+1},onOpenFile(){},onUpdateReady(cb){window.__upd=cb},checkForUpdates:async()=>({state:'up-to-date',version:'1.8.9'})};"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=await b.new_context(viewport={'width':1400,'height':900});pg=await cx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await ev("localStorage.clear();localStorage.setItem('pm:tips','\"off\"')");await cx.add_init_script(STUB);await pg.reload();await pg.wait_for_timeout(2000)
    print('   page errors with the stand-in shell:',errs[:3]);errs.clear()
    ok(await ev("typeof window.__upd")=='function','the app is listening for updates')
    await ev("document.activeElement&&document.activeElement.blur()");await ev("__upd({state:'ready',version:'9.9.9',notes:'test'})");await pg.wait_for_timeout(5000)
    ok(await ev("window.__reloaded||0")==1,'nothing open: the update goes in by itself after a pause',await ev("window.__reloaded||0"))
    await ev("window.__reloaded=0;localStorage.removeItem('pm:upd:did')");await pg.set_input_files('#fileIn','/home/claude/t/form_filled.pdf');await pg.wait_for_timeout(3500);await ev("document.activeElement&&document.activeElement.blur()");print('   file open:',await ev("!!S.pdf"))
    await ev("__upd({state:'ready',version:'9.9.10',notes:'test'})");await pg.wait_for_timeout(9000)
    ok(await ev("window.__reloaded||0")==0,'a file is open with work in it: no reload, however long you pause',await ev("window.__reloaded||0"))
    ok(await ev("!!document.getElementById('pmUpd')"),'a small note says the update is ready')
    await ev("document.getElementById('pmUpdGo').click()");await pg.wait_for_timeout(1200);ok(await ev("window.__reloaded||0")==0,'Reload on the note refuses while there are unsaved changes',await ev("window.__reloaded||0"))
    await ev("document.getElementById('pmUpdX').click()");await pg.wait_for_timeout(6000);ok(await ev("!document.getElementById('pmUpd')"),'closing the note keeps it closed')
    await ev("window.PMQA6={anyDirty:()=>false}");await ev("document.activeElement&&document.activeElement.blur()");await pg.wait_for_timeout(9000)
    ok(await ev("window.__reloaded||0")==1,'once everything is saved it goes in at the next pause',await ev("window.__reloaded||0"))
    print('   errors:',errs[:3]);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
