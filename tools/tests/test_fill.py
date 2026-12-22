# Dynamic Fill follows the walls, not every line (1.7.4)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=8972
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):
    (OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+(612-y)*S.zoom]}"
LAST="(()=>{const m=S.markups[S.markups.length-1];if(!m)return null;const xs=m.pts.map(p=>p[0]),ys=m.pts.map(p=>p[1]);return{n:S.markups.length,sf:Math.abs(polyArea(m.pts))/324,box:[Math.min(...xs),612-Math.max(...ys),Math.max(...xs),612-Math.min(...ys)],pts:m.pts.length,toast:document.querySelector('#toast').textContent}})()"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/plan.pdf');await pg.wait_for_timeout(2500);await ev("fitPage()");await pg.wait_for_timeout(400)
    await ev("S.scales[1]={perPt:PT_M*48,unit:'ftin',dec:2,prec:16,label:'quarter inch'};commit()")
    async def fill(x,y):
      n=await ev("S.markups.length");await ev("setTool('dfill',{lock:true})");xy=await ev(P,[x,y]);await pg.mouse.click(*xy)
      for _ in range(40):
        await pg.wait_for_timeout(250)
        if await ev("S.markups.length")>n:break
      await pg.keyboard.press('Escape')
      return await ev(LAST)
    a=await fill(230,250)   # in the family room, between two joist lines, under the dimension line
    ok(bool(a) and abs(a['sf']-300)<9,'a click in the room fills the whole room (20 x 15 ft = 300 sf), not the strip between two lines',a)
    if a: ok(abs(a['box'][0]-100)<4 and a['box'][2]<470 and abs(a['box'][1]-150)<4 and abs(a['box'][3]-420)<5,'out to the wall faces: the window counts as wall, and the fill stops in the doorway (it may reach into the door opening itself, no further)',a['box'])
    b2=await fill(550,300)  # the next room
    ok(bool(b2) and b2['n']==2 and abs(b2['sf']-150)<6,'the room next door fills on its own (10 x 15 ft = 150 sf)',b2)
    await pg.screenshot(path='/tmp/fill.png')
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
