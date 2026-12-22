# Dimension line takes a typed-in number; Properties from the right-click menu stays open (1.8.6)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9031
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1600,'height':950})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500);await ev("fitPage()");await pg.wait_for_timeout(500)
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}"
    lab="(()=>{const m=S.markups.find(m=>m.type==='dimension');const g=document.querySelector('.mk[data-id=\"'+m.id+'\"]');return[...g.querySelectorAll('text')].map(t=>t.textContent).join('|')})()"
    await ev("setTool('dimension')");a=await ev(P,[100,200]);c=await ev(P,[300,200]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*c,steps=5);await pg.mouse.up();await pg.wait_for_timeout(500)
    ok(await ev("S.markups.filter(m=>m.type==='dimension').length")==1,'a dimension line can be drawn with no scale set')
    ok(await ev("document.activeElement&&document.activeElement.id")=='dimEdit','a box opens on the line to type the number',await ev("document.activeElement&&document.activeElement.id"))
    auto=await ev("document.getElementById('dimEdit').value");await pg.keyboard.type("12'-6\" CLR");await pg.keyboard.press('Enter');await pg.wait_for_timeout(400)
    l=await ev(lab);ok("12'-6\" CLR" in l and auto not in l,'what you type is what the line says',(auto,l));ok(await ev("!document.getElementById('dimEdit')"),'the box closes on Enter')
    await ev("S.scales[1]={perPt:0.0254/72*48,unit:'ftin',prec:16,label:'quarter'};S.pages.forEach(p=>redrawPage(p.num))");await pg.wait_for_timeout(300);ok("12'-6\" CLR" in await ev(lab),'setting a scale later does not change a typed number',await ev(lab))
    await pg.keyboard.press('Escape');await ev("setTool('select')");m=await ev(P,[200,200]);await pg.mouse.dblclick(*m);await pg.wait_for_timeout(400)
    ok(await ev("document.activeElement&&document.activeElement.id")=='dimEdit' and await ev("document.getElementById('dimEdit').value")=="12'-6\" CLR",'double-click it to change the number')
    await pg.keyboard.press('Control+a');await pg.keyboard.press('Delete');await pg.keyboard.press('Enter');await pg.wait_for_timeout(400);l=await ev(lab);ok("CLR" not in l and "11'-1" in l,'clear the box and it goes back to the measured size',l)
    await pg.keyboard.press('Control+z');await pg.wait_for_timeout(300);ok("CLR" in await ev(lab),'undo brings the typed number back')
    # second one: Enter straight away keeps the measured size
    await ev("setTool('dimension')");a=await ev(P,[100,300]);c=await ev(P,[250,300]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*c,steps=5);await pg.mouse.up();await pg.wait_for_timeout(500);await pg.keyboard.press('Enter');await pg.wait_for_timeout(300)
    ok(await ev("S.markups.filter(m=>m.type==='dimension'&&!m.dimText).length")==1,'pressing Enter without typing keeps the measured size')
    ok(await ev("S.tool")=='dimension','the Dimension tool is still on for the next one',await ev("S.tool"))
    # Properties from the right-click menu, with an old saved layout that had the right panel hidden (what made it flash shut)
    await ev("(()=>{const L=PMLayout.get();L.right=false;PMLayout.set(L);document.body.classList.remove('dlProps');LS.set('pm:dl:props',false)})()");await pg.wait_for_timeout(300)
    await pg.keyboard.press('Escape');await ev("setTool('select')");await pg.mouse.click(*m);await pg.wait_for_timeout(300);await pg.mouse.click(*m,button='right');await pg.wait_for_timeout(400)
    xy=await ev("(()=>{const e=[...document.querySelectorAll('body *')].filter(e=>e.children.length<=1&&/^Properties/.test(e.textContent.trim())&&e.getBoundingClientRect().width>0&&getComputedStyle(e).position!=='fixed'||false).concat([...document.querySelectorAll('.menu .mi,.ctx *,[class*=menu] *')].filter(e=>e.textContent.trim().startsWith('Properties')&&e.getBoundingClientRect().width>0)).pop();const r=e.getBoundingClientRect();return[r.left+20,r.top+r.height/2,e.className,e.textContent.slice(0,30)]})()");print('   clicking',xy);await pg.mouse.click(xy[0],xy[1])
    vis="(()=>{const r=document.getElementById('right');const b=r.getBoundingClientRect();return{w:Math.round(b.width),disp:getComputedStyle(r).display,cls:document.body.className.split(' ').filter(c=>/^dl/.test(c)).join(' '),sel:S.sel.size}})()"
    out=[]
    for t in (80,300,900,2000):
      await pg.wait_for_timeout(t if not out else t-[80,300,900,2000][len(out)-1]);out.append(await ev(vis))
    print('   panel over time',out)
    ok(all(o['w']>100 and o['disp']!='none' for o in out),'right-click > Properties opens and stays open',out)
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
