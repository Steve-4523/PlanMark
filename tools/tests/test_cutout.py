# Cutout and Dynamic Fill are in the Measure panel; no "Max" tier (1.7.3)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=8970
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500);await ev("fitPage()");await pg.wait_for_timeout(400)
    await ev("document.querySelector('#left .tabs [data-tab=measure]').click()");await pg.wait_for_timeout(500)
    ok(await ev("!!document.querySelector('#pane-measure [data-mx=cut]')&&!!document.querySelector('#pane-measure [data-mx=fill]')"),'Measure panel has Cutout and Dynamic Fill buttons')
    await ev("document.querySelector('#pane-measure [data-mx=cut]').click()");await pg.wait_for_timeout(200)
    ok(await ev("S.tool")!='area','with no area yet, Cutout says to measure one first',await ev("document.querySelector('#toast').textContent"))
    await ev("S.scales[1]={perPt:PT_M*48,unit:'ftin',dec:2,prec:16,label:'quarter inch'};commit()")
    await ev("(()=>{const m=newMarkup('area',1,[[100,100],[500,100],[500,400],[100,400]],S.defaults.area);S.markups.push(m);commit()})()");await pg.wait_for_timeout(300)
    a0=await ev("measOf(S.markups[0]).value??measOf(S.markups[0]).v??JSON.stringify(measOf(S.markups[0]))")
    await ev("document.querySelector('#pane-measure [data-mx=cut]').click()");await pg.wait_for_timeout(200);ok(await ev("S.tool")=='area' and await ev("PMCutout.on"),'Cutout starts drawing')
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}"
    for q in([200,200],[300,200],[300,300],[200,300]):
      xy=await ev(P,q);await pg.mouse.click(*xy);await pg.wait_for_timeout(120)
    await pg.keyboard.press('Enter');await pg.wait_for_timeout(500)
    st=await ev("({n:S.markups.length,holes:(S.markups[0].holes||[]).length,type:S.markups[0].type})");ok(st['n']==1 and st['holes']==1,'the shape drawn inside becomes a hole in the area, not a second area',st)
    a1=await ev("measOf(S.markups[0]).value??measOf(S.markups[0]).v??JSON.stringify(measOf(S.markups[0]))");ok(a1!=a0,'the area total drops',(a0,a1))
    ok(await ev("!!document.querySelector('.mk path')"),'still drawn');await pg.keyboard.press('Control+z');await pg.wait_for_timeout(300);ok(await ev("(S.markups[0].holes||[]).length")==0,'undo puts it back')
    await pg.keyboard.press('Escape');await ev("document.querySelector('#pane-measure [data-mx=fill]').click()");await pg.wait_for_timeout(200);ok(await ev("S.tool")=='dfill','the Dynamic Fill button starts Dynamic Fill');await pg.keyboard.press('Escape')
    ok(not await ev("PMWorkspace.CMDS.some(c=>/\\bMax\\b/.test(c.label||''))") and await ev("PMWorkspace.CMDS.some(c=>c.label==='More tools…')"),'no tool is under a “Max” name')
    await ev("PMWorkspace.CMDS.find(c=>c.id==='t:max').run()");await pg.wait_for_timeout(300);ok('More tools' in await pg.inner_text('#modal') and 'Max' not in await pg.inner_text('#modal'),'More tools opens',(await pg.inner_text('#modal'))[:80])
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
