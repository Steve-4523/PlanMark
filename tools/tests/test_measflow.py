# Measure panel: picked tool is lit, tool stays on, measuring works before a scale is set (1.8.6)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9030
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1600,'height':950})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500)
    await ev("(()=>{const l=document.getElementById('left');l.classList.remove('dlCollapsed','hide');const b=l.querySelector('.tabs [data-tab=measure]');b?b.click():switchTab('measure')})()");await pg.wait_for_timeout(500);await ev("fitPage()");await pg.wait_for_timeout(500)
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}"
    lit="[...document.querySelectorAll('#pane-measure [data-mt],#pane-measure [data-mx]')].filter(b=>b.classList.contains('on')).map(b=>b.dataset.mt||b.dataset.mx)"
    ok(await ev(lit)==[],'nothing lit to start with',await ev(lit))
    await pg.locator('#pane-measure [data-mt="length"]').click();await pg.wait_for_timeout(300)
    ok(await ev(lit)==['length'] and await ev("S.tool")=='length','click Length in the Measure panel: it lights up',await ev(lit))
    bg=await ev("getComputedStyle(document.querySelector('#pane-measure [data-mt=length]')).backgroundColor");bg0=await ev("getComputedStyle(document.querySelector('#pane-measure [data-mt=area]')).backgroundColor");ok(bg!=bg0,'and looks different from the others',(bg,bg0))
    async def two(a,c):
      x=await ev(P,a);y=await ev(P,c);await pg.mouse.click(*x);await pg.wait_for_timeout(120);await pg.mouse.move(*y,steps=3);await pg.mouse.click(*y);await pg.wait_for_timeout(450)
    ok(await ev("scaleFor(1).none")==True,'no scale on this page')
    await two([100,100],[244,100]);n=await ev("S.markups.filter(m=>m.type==='length').length");ok(n==1,'a length can be drawn with no scale set',n)
    ok(await ev("S.tool")=='length' and await ev(lit)==['length'],'Length is still on and still lit after the first one',[await ev("S.tool"),await ev(lit)])
    await two([100,200],[388,200]);await two([100,300],[172,300]);n=await ev("S.markups.filter(m=>m.type==='length').length");ok(n==3,'the next ones go straight in, no re-picking',n)
    t0=await ev("measOf(S.markups[0]).text");
    await ev("(()=>{S.scales[1]={perPt:0.0254/72*48,unit:'ftin',prec:16,label:'quarter'};try{saveScales()}catch(e){}updateScaleBtn();S.pages.forEach(p=>redrawPage(p.num))})()");await pg.wait_for_timeout(300)
    t=await ev("S.markups.filter(m=>m.type==='length').map(m=>measOf(m).text)");ok(t[0]!=t0 and t[0].startswith("8'") and t[1].startswith("16'") and t[2].startswith("4'"),'set the scale afterwards: the measurements take the real sizes',(t0,t))
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(250);ok(await ev("S.tool")!='length' and await ev(lit)==[],'Esc puts the tool away and the light goes off',[await ev("S.tool"),await ev(lit)])
    await pg.locator('#pane-measure [data-mt="area"]').click();await pg.wait_for_timeout(200);ok(await ev(lit)==['area'],'Area lights up when picked',await ev(lit))
    for q in ([500,100],[600,100],[600,180],[500,180]):
      x=await ev(P,q);await pg.mouse.click(*x);await pg.wait_for_timeout(120)
    x=await ev(P,[500,100]);await pg.mouse.click(*x);await pg.wait_for_timeout(450)
    ok(await ev("S.markups.filter(m=>m.type==='area').length")==1 and await ev("S.tool")=='area','Area stays on after one area',[await ev("S.markups.map(m=>m.type)"),await ev("S.tool")])
    await ev("setTool('rect')");await pg.wait_for_timeout(150);ok(await ev(lit)==[],'picking a non-measuring tool turns the light off');x=await ev(P,[300,400]);y=await ev(P,[380,460]);await pg.mouse.move(*x);await pg.mouse.down();await pg.mouse.move(*y,steps=4);await pg.mouse.up();await pg.wait_for_timeout(400)
    ok(await ev("S.tool")=='rect','ordinary markup tools stay on too',await ev("S.tool"))
    await pg.keyboard.press('l');await pg.wait_for_timeout(200);print('   key L ->',await ev("S.tool"),await ev(lit))
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
