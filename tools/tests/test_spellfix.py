# Right-click a text box / callout with underlined words: corrections are offered and applied
import asyncio, subprocess
from playwright.async_api import async_playwright
PORT=9127;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
ok=0;bad=[]
def chk(n,c):
  global ok
  if c: ok+=1
  else: bad.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1600,'height':950})).new_page();ev=pg.evaluate
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2000)
    await ev("(()=>{pushUndo();const m=newMarkup('callout',1,[[150,150],[250,300],[470,340]]);m.text='I want to add linear drains in fron to fthese doors';S.markups.push(m);commit();window.__c=m.id})()")
    await ev("PMWorkspace.loadDict()");await pg.wait_for_timeout(2500)
    chk('dictionary loaded and words flagged',await ev("PMWorkspace.misspelled(byId(__c).text).map(x=>x.w).join(',')")=='fron,fthese')
    r=await ev("(()=>{const a=S.pages[0].el.getBoundingClientRect(),p=S.pages[0],m=byId(__c);return[a.left+(m.pts[1][0]+m.pts[2][0])/2/p.w*a.width,a.top+(m.pts[1][1]+m.pts[2][1])/2/p.h*a.height]})()")
    await ev("setSel([__c],true)");await pg.mouse.click(r[0],r[1],button='right');await pg.wait_for_timeout(600)
    labels=await ev("[...document.querySelectorAll('body *')].filter(e=>e.children.length===0&&/→|dictionary/.test(e.textContent)&&e.offsetParent).map(e=>e.textContent.trim())")
    chk('menu offers a fix for fron',any(l.startswith('fron → ') for l in labels));chk('menu offers a fix for fthese',any(l=='fthese → these' for l in labels))
    chk('menu offers Add to dictionary',any('dictionary' in l for l in labels))
    chk('from is the first fix for fron',[l for l in labels if l.startswith('fron')][0]=='fron → from');chk('these is the first fix for fthese',[l for l in labels if l.startswith('fthese')][0]=='fthese → these')
    await pg.get_by_text('fthese → these',exact=True).first.click();await pg.wait_for_timeout(500)
    chk('word replaced in the box',await ev("byId(__c).text")=='I want to add linear drains in fron to these doors')
    await pg.mouse.click(r[0],r[1],button='right');await pg.wait_for_timeout(600)
    pick='fron → from' if any(l=='fron → from' for l in labels) else [l for l in labels if l.startswith('fron → ')][0]
    await pg.get_by_text(pick,exact=True).first.click();await pg.wait_for_timeout(500)
    chk('second word replaced',await ev("byId(__c).text")==('I want to add linear drains in '+pick.split(' → ')[1]+' to these doors'))
    await pg.mouse.click(r[0],r[1],button='right');await pg.wait_for_timeout(600)
    chk('no fixes offered once the words are right',await ev("[...document.querySelectorAll('body *')].filter(e=>e.children.length===0&&/ → /.test(e.textContent)&&e.offsetParent).length")==0)
    await pg.keyboard.press('Escape');await ev("undo()");await pg.wait_for_timeout(300);chk('undo puts the old word back','fron' in await ev("byId(__c).text"))
    # add to dictionary stops the flag
    await ev("setSel([__c],true)");await pg.mouse.click(r[0],r[1],button='right');await pg.wait_for_timeout(600);await pg.get_by_text('Add “fron” to dictionary',exact=True).first.click();await pg.wait_for_timeout(400)
    chk('added word is no longer flagged',await ev("PMWorkspace.misspelled(byId(__c).text).length")==0)
    print(f'{ok}/{ok+len(bad)} passed',bad,labels,errs[:3])
  srv.kill()
asyncio.run(main())
