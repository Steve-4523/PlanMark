# Work the app hard for a couple of minutes (zoom, pan, page, switch panes, measure) and watch memory and crashes
import asyncio, subprocess, json, sys, time, os, random
from playwright.async_api import async_playwright
PORT=9110;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def rss():
  big=0;tot=0
  for pid in os.listdir('/proc'):
    if pid.isdigit():
      try:
        if 'chrome' in open(f'/proc/{pid}/cmdline').read():
          for l in open(f'/proc/{pid}/status'):
            if l.startswith('VmRSS'):v=int(l.split()[1])//1024;big=max(big,v);tot+=v
      except Exception:pass
  return big
random.seed(3)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':2300,'height':1300},device_scale_factor=1.5)).new_page();ev=pg.evaluate
    crashed=[];pg.on('crash',lambda *_:crashed.append(time.time()));errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await pg.set_input_files('#fileIn','/home/claude/real/reiner.pdf');await pg.wait_for_timeout(3500);await pg.set_input_files('#fileIn','/home/claude/real/sarah.pdf');await pg.wait_for_timeout(2500)
    await ev("PMWorkspace.CMDS.find(c=>c.id==='splitv').run()");await pg.wait_for_timeout(2500)
    await ev("(()=>{const l=document.getElementById('left');l.classList.remove('dlCollapsed');l.querySelector('.tabs [data-tab=measure]').click()})()")
    rc=await ev("(()=>{const a=viewer.getBoundingClientRect(),v=document.querySelector('.vw2').getBoundingClientRect();return[[a.left+a.width/2,a.top+a.height/2,a.width,a.height],[v.left+v.width/2,v.top+v.height/2,v.width,v.height]]})()")
    T=time.time();i=0;print('start MB',rss(),flush=True);last=0
    while time.time()-T<float(sys.argv[1]) and not crashed:
      i+=1;act=random.choice(['zoomin','zoomin','zoomout','pan','pan','pan','page','pane','measure','fit'])
      try:
        r=rc[0]
        if act=='pane': r=rc[random.randint(0,1)];await pg.mouse.click(r[0],r[1]);await pg.wait_for_timeout(300)
        elif act=='zoomin':
          await pg.mouse.move(r[0]+random.randint(-200,200),r[1]+random.randint(-150,150))
          for k in range(random.randint(2,6)): await pg.mouse.wheel(0,-240);await pg.wait_for_timeout(70)
        elif act=='zoomout':
          for k in range(random.randint(2,6)): await pg.mouse.wheel(0,240);await pg.wait_for_timeout(70)
        elif act=='pan':
          await ev("setTool('pan')");dx=random.randint(-500,500);dy=random.randint(-400,400);await pg.mouse.move(r[0],r[1]);await pg.mouse.down();await pg.mouse.move(r[0]+dx,r[1]+dy,steps=10);await pg.mouse.up()
        elif act=='page': await ev(f"gotoPage({random.randint(1,17)},true)")
        elif act=='fit': await ev("fitPage()")
        elif act=='measure':
          await ev("setTool('length')");await pg.mouse.click(r[0]-60,r[1]);await pg.mouse.click(r[0]+60,r[1]+20);await pg.wait_for_timeout(150);await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(random.randint(150,500))
      except Exception as e:
        print('step failed:',act,str(e)[:100],flush=True)
        if 'crash' in str(e).lower() or 'closed' in str(e).lower(): crashed.append(time.time());break
      if time.time()-last>15:
        last=time.time()
        try: st=await ev("(()=>{let cv=0,n=0;for(const c of document.querySelectorAll('canvas')){cv+=c.width*c.height*4;n++}return{canv:n,canvMB:Math.round(cv/1048576),heap:Math.round(performance.memory.usedJSHeapSize/1048576),limit:Math.round(performance.memory.jsHeapSizeLimit/1048576),mk:S.markups.length,zoom:+S.zoom.toFixed(2)}})()")
        except Exception as e: st=str(e)[:80]
        print(round(time.time()-T),'s  process MB',rss(),st,flush=True)
    if not crashed and len(sys.argv)>2:
      cdp=await pg.context.new_cdp_session(pg)
      await pg.wait_for_timeout(8000);print('idle 8s            ',rss(),flush=True)
      await pg.wait_for_timeout(40000);print('idle 48s (auto clean)',rss(),flush=True)
      await ev("setZoom(S.zoom*1.5)");await pg.wait_for_timeout(4000);print('  redraw after the clean:',await ev("S.pages.filter(q=>q.rs).length+' of '+S.pages.length+' drawn'"),rss(),flush=True)
      await cdp.send('HeapProfiler.collectGarbage');await pg.wait_for_timeout(2500);print('after forced GC    ',rss(),flush=True)
      print('  docs tracked, pages held:',await ev("[PMTrim.docs,PMTrim.held]"))
      r=await ev("(async()=>{const out=[];const docs=[S.pdf,...(PMViews.tabs||[]).map(t=>t.st&&t.st.pdf).filter(Boolean)];for(const d of new Set(docs)){try{for(const u of d.__pmPages.values())try{u.pg.cleanup()}catch(e){}await d.cleanup();out.push('ok')}catch(e){out.push(String(e).slice(0,60))}}return out})()");await cdp.send('HeapProfiler.collectGarbage');await pg.wait_for_timeout(2500);print('after PDF engine cleanup',r,rss(),flush=True)
      await ev("for(const c of document.querySelectorAll('canvas')){c.width=1;c.height=1}");await cdp.send('HeapProfiler.collectGarbage');await pg.wait_for_timeout(2500);print('after emptying every canvas on the page',rss(),flush=True)
      dom=await cdp.send('Memory.getDOMCounters');print('  DOM counters',dom)
      try:
        m=await ev("performance.measureUserAgentSpecificMemory?performance.measureUserAgentSpecificMemory().then(r=>r.breakdown.filter(b=>b.bytes>5e6).map(b=>[Math.round(b.bytes/1e6),b.types.join('+'),(b.attribution[0]||{}).scope||'']).sort((a,b)=>b[0]-a[0]).slice(0,8)):'n/a'");print('  breakdown',m)
      except Exception as e: print('  breakdown n/a',str(e)[:80])
    print('CRASHED' if crashed else 'no crash','after',round(time.time()-T),'s, steps',i,'| errors:',list(dict.fromkeys(errs))[:5])
  srv.kill()
asyncio.run(main())
