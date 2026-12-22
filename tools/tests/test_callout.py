# Dragging a callout's text box moves the box only; the arrow tip stays (1.7.6)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=8977
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500);await ev("fitPage()");await pg.wait_for_timeout(400)
    await ev("(()=>{const m=newMarkup('callout',1,[[150,400],[300,200],[450,240]],Object.assign({},S.defaults.callout,{knee:12,fill:'#ffff00'}));m.text='14 in wall for porch shelf';S.markups.push(m);const r=newMarkup('rect',1,[[100,450],[160,500]],S.defaults.rect);S.markups.push(r);commit();setTool('select')})()");await pg.wait_for_timeout(400)
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}";G="JSON.parse(JSON.stringify(S.markups[0].pts)).map(q=>q.map(Math.round))"
    async def drag(a,c,mods=None):
      x=await ev(P,a);y=await ev(P,c);await pg.mouse.move(*x);await pg.mouse.down();await pg.mouse.move((x[0]+y[0])/2,(x[1]+y[1])/2,steps=4);await pg.mouse.move(*y,steps=4);await pg.mouse.up();await pg.wait_for_timeout(300)
    await drag([375,222],[475,152]);g=await ev(G)
    ok(g[0]==[150,400],'drag the text box: the arrow tip stays put',g);ok(abs(g[1][0]-400)<=2 and abs(g[1][1]-130)<=2,'the box moves with the mouse',g)
    await pg.keyboard.press('Control+z');await pg.wait_for_timeout(300);g=await ev(G);ok(g[0]==[150,400] and g[1]==[300,200],'one undo puts the box back',g)
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(150)
    await drag([375,222],[425,222]);g=await ev(G);ok(g[0]==[150,400] and abs(g[1][0]-350)<=2,'works when it was not selected first',g)
    # tip handle still moves the tip only
    h=await ev("(()=>{const e=[...document.querySelectorAll('[data-h]')].find(e=>e.dataset.h.endsWith('|p0'));if(!e)return null;const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]})()")
    if h:
      await pg.mouse.move(*h);await pg.mouse.down();await pg.mouse.move(h[0]+40,h[1]+20,steps=5);await pg.mouse.up();await pg.wait_for_timeout(300);g2=await ev(G);ok(g2[0]!=g[0] and g2[1]==g[1],'the tip handle still moves just the tip',(g,g2));g=g2
    else: ok(False,'tip handle found')
    # both selected: they move together, arrow and all
    await ev("setSel(S.markups.map(m=>m.id))");await pg.wait_for_timeout(200);t0=g[0]
    await drag([(g[1][0]+g[2][0])/2,(g[1][1]+g[2][1])/2],[(g[1][0]+g[2][0])/2+60,(g[1][1]+g[2][1])/2]);g3=await ev(G);ok(abs(g3[0][0]-t0[0]-60)<=2 and abs(g3[1][0]-g[1][0]-60)<=2,'with several things selected, everything moves together',(g,g3))
    r=await ev("S.markups[1].pts.map(q=>q.map(Math.round))");ok(abs(r[0][0]-160)<=2,'the other shape moved too',r)
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
