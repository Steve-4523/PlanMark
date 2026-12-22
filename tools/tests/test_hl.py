# Highlighter: plain drag freehand, Ctrl+drag highlights words; the reverse in the text highlighter (1.8.7)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9036
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:300]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1700,'height':950})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"');localStorage.setItem('pm:tg:face',JSON.stringify({highlight:'texthl'}))");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/scaled.pdf');await pg.wait_for_timeout(3000);await ev("fitPage()");await pg.wait_for_timeout(500)
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}"
    btn=await ev("(()=>{const e=[...document.querySelectorAll('#ribbon .tgFam')].find(e=>/ighlight|Text HL/.test(e.title));const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2,e.dataset.tool]})()")
    ok(btn[2]=='highlight','the Highlight button is the freehand marker again (it had been left on the text one)',btn)
    async def drag(ctrl,lock=False):
      await ev("S.markups=[];commit()");a=await ev(P,[202,1092]);c=await ev(P,[280,1092])
      if ctrl: await pg.keyboard.down('Control')
      await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move((a[0]+c[0])/2,a[1]+10,steps=5);await pg.mouse.move(*c,steps=5);await pg.mouse.up()
      if ctrl: await pg.keyboard.up('Control')
      await pg.wait_for_timeout(400);return await ev("S.markups.map(m=>[m.type,m.style.stroke])")
    await pg.mouse.click(btn[0],btn[1]);await pg.wait_for_timeout(200);await ev("S.defaults.highlight.stroke='#22cc88'")
    r=await drag(False);ok(len(r)==1 and r[0][0]=='highlight','plain drag: freehand highlight',r)
    await pg.mouse.click(btn[0],btn[1]);r=await drag(True);ok(len(r)==1 and r[0][0]=='texthl' and r[0][1]=='#22cc88','Ctrl + drag: highlights the words, in the highlighter color',r)
    await ev("setTool('highlight',{lock:true})");r=await drag(True);ok(r and r[0][0]=='texthl' and await ev("S.tool")=='highlight','with the tool locked on, it is the freehand marker again after a Ctrl drag',[r,await ev("S.tool")])
    r=await drag(False);ok(r and r[0][0]=='highlight','and the next plain drag is freehand',r)
    await ev("setTool('highlight',{lock:true})");await ev("S.markups=[];commit()");a=await ev(P,[700,300]);c=await ev(P,[800,330]);await pg.keyboard.down('Control');await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*c,steps=5);await pg.mouse.up();await pg.keyboard.up('Control');await pg.wait_for_timeout(300)
    ok(await ev("S.tool")=='highlight' and await ev("S.markups.length")==0,'Ctrl drag where there are no words: nothing made, still the highlighter',[await ev("S.tool"),await ev("S.markups.length")])
    await ev("setTool('texthl',{lock:true})");r=await drag(True);ok(r and r[0][0]=='highlight' and await ev("S.tool")=='texthl','in the text highlighter it is the other way round: Ctrl = freehand',[r,await ev("S.tool")])
    await ev("S.lock=false;setTool('select');setTool('highlight')");await pg.wait_for_timeout(200)
    r=await drag(False);t1=await ev("S.tool");a=await ev(P,[600,300]);c=await ev(P,[700,320]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*c,steps=5);await pg.mouse.up();await pg.wait_for_timeout(400)
    ok(t1=='highlight' and await ev("S.markups.filter(m=>m.type==='highlight').length")==2 and await ev("S.tool")=='highlight','the highlighter stays on: a second highlight goes straight in',[t1,await ev("S.markups.map(m=>m.type)"),await ev("S.tool")])
    r=await drag(True);ok(await ev("S.tool")=='highlight','and after a Ctrl word highlight it is still the highlighter',await ev("S.tool"))
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(250);ok(await ev("S.tool")!='highlight','Esc puts it away',await ev("S.tool"))
    await ev("setTool('rect')");a=await ev(P,[300,400]);c=await ev(P,[380,460]);await pg.mouse.move(*a);await pg.mouse.down();await pg.mouse.move(*c,steps=4);await pg.mouse.up();await pg.wait_for_timeout(400);ok(await ev("S.tool")=='rect','a rectangle tool stays on too',await ev("S.tool"));ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
