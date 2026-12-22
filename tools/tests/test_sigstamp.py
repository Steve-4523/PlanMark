# A selected signature becomes a stamp; S places it (1.7.8)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=8978
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1500,'height':900})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/t/blank.pdf');await pg.wait_for_timeout(2500);await ev("fitPage()");await pg.wait_for_timeout(400)
    P="([x,y])=>{const r=S.pages[0].el.getBoundingClientRect();return[r.left+x*S.zoom,r.top+y*S.zoom]}"
    # S with no signature yet: the usual stamp list
    await pg.keyboard.press('s');await pg.wait_for_timeout(300);ok('Choose a stamp' in await pg.inner_text('#modal'),'S with no signature saved opens the stamp list as before');await pg.keyboard.press('Escape');await pg.wait_for_timeout(200)
    await ev("""(()=>{const c=document.createElement('canvas');c.width=300;c.height=100;const x=c.getContext('2d');x.strokeStyle='#0b1f5c';x.lineWidth=4;x.beginPath();x.moveTo(10,80);x.bezierCurveTo(80,0,150,100,290,20);x.stroke();
      const m=newMarkup('image',1,[[200,300],[350,350]],S.defaults.image);m.img=c.toDataURL('image/png');S.markups.push(m);commit();setTool('select');setSel([m.id])})()""");await pg.wait_for_timeout(300)
    xy=await ev(P,[275,325]);await pg.mouse.click(*xy,button='right');await pg.wait_for_timeout(400)
    it=pg.locator('text=Make this my signature stamp');ok(await it.count()>0,'right-click a picture: Make this my signature stamp')
    if await it.count(): await it.first.click()
    else: await pg.keyboard.press('Escape');await ev("PMStyles2.sigFromSel()")
    await pg.wait_for_timeout(500)
    d=await ev("(()=>{const d=PMStyles2.defStamp();return d&&{name:d.name,w:d.w,h:d.h,n:d.elements.length,k:d.elements[0].k,img:(d.elements[0].src||'').slice(0,14)}})()")
    ok(d and d['w']==150 and d['h']==50 and d['k']=='image' and d['img'].startswith('data:image'),'the picture is saved as a stamp, same size, and made the default',d)
    await pg.keyboard.press('Escape');await ev("setSel([])");await pg.mouse.move(400,300);await pg.keyboard.press('s');await pg.wait_for_timeout(300)
    ok(await ev("S.tool")=='cstamp' and not await ev("!!document.querySelector('#modalBg.on')"),'S now picks up the signature, no list',await ev("S.tool"))
    xy=await ev(P,[600,500]);await pg.mouse.click(*xy);await pg.wait_for_timeout(500)
    m=await ev("(()=>{const m=S.markups.find(m=>m.type==='cstamp');return m&&{pt:m.pts[0].map(Math.round),w:m.stampDef.w,img:!!m.stampDef.elements[0].src,modal:!!document.querySelector('#modalBg.on')}})()")
    ok(m and m['pt']==[600,500] and m['img'] and not m['modal'],'one click places it, with no questions',m)
    ok(await ev("!!document.querySelector('.mk image')"),'it shows on the sheet')
    # Stamp button still opens the list; star can be turned off
    await ev("PMStyles2.stampPicker()");await pg.wait_for_timeout(300);t=await pg.inner_text('#modal');ok('signature' in t.lower() and '★' in t,'the Stamps list shows it with a star',t[-200:])
    await pg.locator('#modal [data-sf]:has-text("★")').click();await pg.wait_for_timeout(300);ok(await ev("PMStyles2.defStamp()")==None,'click the star to turn the default off');await pg.locator('#modal [data-sf]').last.click();await pg.wait_for_timeout(300);ok(await ev("!!PMStyles2.defStamp()"),'and on again');await pg.keyboard.press('Escape')
    # pen strokes
    await ev("(()=>{const a=newMarkup('pen',1,[[100,100],[120,80],[140,110],[180,90]],S.defaults.pen),b2=newMarkup('pen',1,[[150,95],[200,105]],S.defaults.pen);S.markups.push(a,b2);commit();setSel([a.id,b2.id])})()");await ev("PMStyles2.sigFromSel()");await pg.wait_for_timeout(300)
    d=await ev("(()=>{const d=PMStyles2.defStamp();return{n:d.elements.length,k:d.elements.map(e=>e.k),w:Math.round(d.w),count:PMStyles2.stampLib().stamps.filter(s=>s.sig).length}})()");ok(d['k']==['ink','ink'] and d['w']==106 and d['count']==1,'pen strokes work too, and replace the old signature instead of piling up',d)
    await ev("setSel([])");await pg.keyboard.press('s');xy=await ev(P,[300,600]);await pg.mouse.click(*xy);await pg.wait_for_timeout(400);ok(await ev("S.markups.filter(m=>m.type==='cstamp').length")==2,'and place with S')
    # saved PDF carries it
    n=await ev("(async()=>{const b=await buildPdf?.call(null).catch(e=>String(e));return b&&b.length||String(b)})()") if await ev("typeof buildPdf==='function'") else 'skip'
    print('   export:',n)
    ok(not errs,'no errors',errs);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
