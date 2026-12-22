# Open a set with ~7000 imported markups, scroll and pan, report long freezes and where the time goes
import asyncio, subprocess, json, sys, time
from playwright.async_api import async_playwright
PORT=9111;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1920,'height':1030})).new_page();ev=pg.evaluate
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    await ev("window.__lt=[];new PerformanceObserver(l=>{for(const e of l.getEntries())__lt.push(Math.round(e.duration))}).observe({entryTypes:['longtask']})")
    cdp0=await pg.context.new_cdp_session(pg)
    if 'openprof' in sys.argv: await cdp0.send('Profiler.enable');await cdp0.send('Profiler.start')
    t=time.time();await pg.set_input_files('#fileIn',sys.argv[1]);await pg.wait_for_function("typeof S!=='undefined'&&S.markups.length>1000",timeout=90000);print('markups loaded',await ev("S.markups.length"),'after',round(time.time()-t,1),'s')
    await pg.wait_for_timeout(6000)
    lt=await ev("__lt.splice(0)");print('while opening: long freezes',len(lt),'total',sum(lt),'ms, worst',max(lt or [0]))
    if 'openprof' in sys.argv:
      prof=(await cdp0.send('Profiler.stop'))['profile'];nodes={n['id']:n for n in prof['nodes']};self={}
      for sm,d in zip(prof['samples'],prof['timeDeltas']): self[sm]=self.get(sm,0)+d
      par={}
      for n in prof['nodes']:
        for c in n.get('children',[]): par[c]=n['id']
      incl={}
      for nid,us in self.items():
        seen=set();x=nid
        while x in nodes:
          f=nodes[x]['callFrame'];k=(f['functionName'] or '(anon)')+' '+f['url'].split('/')[-1]+':'+str(f['lineNumber']+1)+':'+str(f['columnNumber'])
          if k not in seen: seen.add(k);incl[k]=incl.get(k,0)+us
          x=par.get(x)
          if x is None:break
      [print('  %6d ms  %s'%(v/1000,k)) for k,v in sorted(incl.items(),key=lambda z:-z[1])[:45] if '.js' in k and 'pdf.min' not in k]
    cdp=await pg.context.new_cdp_session(pg)
    await ev("window.__ra={};window.__rt=0;{const o=redrawAll;redrawAll=function(){const t=performance.now();const k=(new Error().stack||'').split('\\n').slice(2,6).map(l=>l.trim().replace(/http:..localhost:\\d+\\/js\\//,'')).join(' < ');const r=o.apply(this,arguments);const d=performance.now()-t;__rt+=d;(__ra[k]=__ra[k]||[0,0]);__ra[k][0]++;__ra[k][1]+=Math.round(d);return r}}")
    if len(sys.argv)>2: await cdp.send('Profiler.enable');await cdp.send('Profiler.start')
    r=await ev("(()=>{const a=viewer.getBoundingClientRect();return[a.left+a.width/2,a.top+a.height/2]})()")
    await pg.mouse.move(r[0],r[1]);t=time.time()
    for i in range(40): await pg.mouse.wheel(0,400);await pg.wait_for_timeout(250)
    print('  after scrolling: redrawAll ms',round(await ev('__rt')))
    await pg.keyboard.down('Control') if False else None
    for i in range(6): await ev('setZoom(S.zoom*1.25)');await pg.wait_for_timeout(500)
    print('  after 6 zoom steps: redrawAll ms',round(await ev('__rt')))     # scroll down through sheets
    await ev("setTool('pan')")
    for i in range(10): await pg.mouse.move(r[0],r[1]);await pg.mouse.down();await pg.mouse.move(r[0]+200,r[1]-250,steps=8);await pg.mouse.up();await pg.wait_for_timeout(300)
    await pg.wait_for_timeout(3000)
    lt=await ev("__lt.splice(0)");print('scroll+pan for',round(time.time()-t),'s: long freezes',len(lt),'total',sum(lt),'ms, worst',max(lt or [0]),'| over 1 s:',len([x for x in lt if x>1000]))
    print('redrawAll total ms',round(await ev('__rt')));[print('   ',v,k[:330]) for k,v in sorted((await ev('__ra')).items(),key=lambda z:-z[1][1])[:8]]
    print('log SLOW lines:',await ev("PMLog.text().split('\\n').filter(l=>/ SLOW /.test(l)).length"))
    if len(sys.argv)>2:
      prof=(await cdp.send('Profiler.stop'))['profile'];nodes={n['id']:n for n in prof['nodes']};dt=prof['timeDeltas'];self={}
      for s,d in zip(prof['samples'],dt): self[s]=self.get(s,0)+d
      par={}
      for n in prof['nodes']:
        for c in n.get('children',[]): par[c]=n['id']
      agg={};incl={}
      for nid,us in self.items():
        f=nodes[nid]['callFrame'];k=(f['functionName'] or '(anon)')+' '+f['url'].split('/')[-1]+':'+str(f['lineNumber']+1);agg[k]=agg.get(k,0)+us
        seen=set();x=nid
        while x in nodes:
          f=nodes[x]['callFrame'];k=(f['functionName'] or '(anon)')+' '+f['url'].split('/')[-1]+':'+str(f['lineNumber']+1)
          if k not in seen: seen.add(k);incl[k]=incl.get(k,0)+us
          x=par.get(x)
          if x is None:break
      print('SELF');[print('  %6d ms  %s'%(v/1000,k)) for k,v in sorted(agg.items(),key=lambda z:-z[1])[:14]]
      print('INCLUSIVE');[print('  %6d ms  %s'%(v/1000,k)) for k,v in sorted(incl.items(),key=lambda z:-z[1])[:40] if 'js' in k]
    print('errors',list(dict.fromkeys(errs))[:4])
  srv.kill()
asyncio.run(main())
