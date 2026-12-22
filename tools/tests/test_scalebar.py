# No scale bar over the drawing; the suggestion shows in the Measure panel when you go to measure (1.8.5)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9020
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/scaled.pdf');await pg.wait_for_timeout(5000);await ev("fitPage()")
    bar="!!document.getElementById('sdBar')";note="(document.getElementById('sdMeas')||{}).textContent||''"
    ok(not await ev(bar) and not await ev(note),'opening a sheet with a written scale: no bar, nothing read',[await ev(bar),await ev(note)])
    await ev("gotoPage(2,true)");await pg.wait_for_timeout(3500);ok(not await ev(bar),'turning the page: still no bar')
    await ev("(()=>{const l=document.getElementById('left');l.classList.remove('dlCollapsed');l.querySelector('.tabs [data-tab=\"measure\"]').click()})()");await pg.wait_for_timeout(4000);n=await ev(note)
    print('  dbg',await ev("(async()=>{const p=await PMScaleDetect.propose(2);const l=document.getElementById('left'),m=document.getElementById('pane-measure');return{sc:p&&p.sc&&p.sc.label,src:p&&p.source,left:l&&l.className,pane:m&&m.className,op:m&&m.offsetParent!==null,meas:!!(m&&m.querySelector('.meas')),cur:S.cur,scale:JSON.stringify(S.scales)}})()"))
    ok('1/4' in n and 'Use' in n,'open the Measure panel: the suggestion is there with a Use button',n);ok(not await ev(bar),'and still no bar over the drawing')
    await pg.locator('#sdMeas button').click();await pg.wait_for_timeout(600);ok(await ev("(S.scales[2]||{}).label||''")!='' ,'Use sets the scale',await ev("S.scales[2]"))
    await ev("gotoPage(1,true)");await pg.wait_for_timeout(800);await ev("setTool('length')");r=await ev("(()=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]})()");await pg.mouse.click(*r);await pg.wait_for_timeout(600)
    ok(await ev("!!S.drawing"),'measuring with no scale set is not blocked');ok(not await ev(bar),'and no bar');await pg.keyboard.press('Escape');await pg.keyboard.press('Escape')
    await ev("PMScaleDetect.checkNow()");await pg.wait_for_timeout(2500);ok(await ev(bar),'Tools > Check scale still shows its result when asked')
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
