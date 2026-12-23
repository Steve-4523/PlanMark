# Splitting a pane shows the same PDF in the new pane, and it is the pane you are working in that splits
import asyncio, subprocess
from playwright.async_api import async_playwright
PORT=9122;srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
ok=0;bad=[]
def chk(n,c):
  global ok
  if c: ok+=1
  else: bad.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=await (await b.new_context(viewport={'width':1800,'height':1000})).new_page();ev=pg.evaluate
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto(f'http://localhost:{PORT}/index.html');await pg.wait_for_timeout(500);await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(1500)
    for f in ['five.pdf','plan.pdf','scaled.pdf']: await pg.set_input_files('#fileIn','/home/claude/t/'+f);await pg.wait_for_timeout(1800)
    cmd=lambda c: ev(f"PMWorkspace.CMDS.find(c=>c.id==='{c}').run()")
    panes="[...document.querySelectorAll('.vw2wrap.pnOn')].map(w=>({name:(w.querySelector('.tabBar2 .on,.tabBar2 .act,.tabBar2 [aria-selected=true]')||w.querySelector('.tabBar2 > *')||{}).textContent||'',tabs:w.querySelectorAll('.tabBar2 > *').length,pages:w.querySelectorAll('.pg2').length,r:w.getBoundingClientRect().toJSON()}))"
    cur="(document.querySelector('#tabBar .tab.on,#tabBar .on')||{}).textContent||''"
    name=await ev(cur);chk('third file is in front','scaled' in name)
    await cmd('splitv');await pg.wait_for_timeout(1500)
    P=await ev(panes);chk('one new pane',len(P)==1);chk('new pane shows the same PDF',len(P)==1 and 'scaled' in P[0]['name']);chk('new pane has its sheets',len(P)==1 and P[0]['pages']>=1)
    chk('first pane still shows it too','scaled' in await ev(cur))
    chk('first pane keeps all three files',await ev("document.getElementById('tabBar').children.length")>=3)
    # work in the right pane, switch nothing, split it across: the RIGHT side must be the one that divides
    r=P[0]['r'];await pg.mouse.click(r['x']+r['width']/2,r['y']+r['height']/2);await pg.wait_for_timeout(1200)
    left_before=await ev("document.querySelectorAll('.vw2wrap.pnOn').length")
    mc=await ev("document.getElementById('mainCol').getBoundingClientRect().toJSON()")
    chk('clicked pane became the working pane',mc['x']>600)
    await cmd('splith');await pg.wait_for_timeout(1500)
    P2=await ev(panes);mc2=await ev("document.getElementById('mainCol').getBoundingClientRect().toJSON()")
    chk('now three panes',len(P2)==2)
    right=[q for q in P2 if q['r']['x']>600];left=[q for q in P2 if q['r']['x']<600]
    chk('the right side divided, not the left',len(right)==1 and len(left)==1 and mc2['x']>600 and abs(left[0]['r']['height']-mc['height'])<60)
    chk('its new pane shows the same PDF',len(right)==1 and 'scaled' in right[0]['name'])
    # drawing in one pane shows in the others of the same PDF
    await ev("(()=>{pushUndo();const m=newMarkup('rect',S.cur,[[50,50],[150,120]]);S.markups.push(m);commit()})()");await pg.wait_for_timeout(1200)
    chk('markup shows in the other panes too',await ev("[...document.querySelectorAll('.vw2wrap.pnOn .pg2 svg')].filter(s=>s.querySelector('rect,path')).length")>=2)
    await cmd('unsplit');await pg.wait_for_timeout(800);chk('close split works',await ev("document.querySelectorAll('.vw2wrap.pnOn').length")==0)
    print(f'{ok}/{ok+len(bad)} passed',bad,errs[:3]);
    if bad: print(P,P2,mc,mc2)
  srv.kill()
asyncio.run(main())
