# The activity log records what happened and notices a crash (1.9.1)
import asyncio, subprocess, json
from playwright.async_api import async_playwright
PORT=9061
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--directory','/home/claude/planmark/app'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
OK=[];BAD=[]
def ok(c,n,i=''):(OK if c else BAD).append(n);print(('ok   ' if c else 'FAIL ')+n+('' if c else '  '+json.dumps(i,default=str)[:400]),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=await b.new_context(viewport={'width':1500,'height':900});pg=await cx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:160]));ev=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/index.html');await ev("localStorage.clear();localStorage.setItem('pm:dl','true');localStorage.setItem('pm:tips','\"off\"')");await pg.reload();await pg.wait_for_timeout(2000)
    t=await ev("PMLog.text()");ok('START' in t and 'website' in t,'the log starts with the version and screen',t[-300:]);ok('CRASH' not in t,'a normal reload is not called a crash',t[-400:])
    await pg.set_input_files('#fileIn','/home/claude/t/five.pdf');await pg.wait_for_timeout(2500);await ev("setTool('rect')");await ev("setTimeout(()=>{nonexistentFunctionXYZ()},0)");await ev("void setTimeout(()=>{Promise.reject(new Error('test promise failure'))},0)");await pg.wait_for_timeout(600)
    t=await ev("PMLog.text()");ok('OPEN  five.pdf · 5 pages' in t,'opening a file is recorded',t[-500:]);ok('TOOL  rect' in t,'picking a tool is recorded');ok('nonexistentFunctionXYZ' in t and 'test promise failure' in t,'errors are recorded with where they happened',t[-700:])
    await ev("gotoPage(3,true)");await pg.wait_for_timeout(6500)
    cdp=await cx.new_cdp_session(pg)
    try: await asyncio.wait_for(cdp.send('Page.crash'),3)
    except Exception: pass
    await asyncio.sleep(.6);pg2=await cx.new_page();await pg2.goto(f'http://localhost:{PORT}/index.html');await pg2.wait_for_timeout(2000)
    t=await pg2.evaluate("PMLog.text()");line=[l for l in t.split('\n') if 'CRASH' in l]
    ok(len(line)==1 and 'page 3 of five.pdf' in line[0],'after a crash, the next start records it and what was going on',line or t[-500:]);print('   ',line[0][:230] if line else '')
    ok('nonexistentFunctionXYZ' in t,'and the earlier history is still there')
    n=await pg2.evaluate("(()=>{const c=PMWorkspace.CMDS.find(c=>c.id==='log:save');return c&&c.menu+' > '+c.label})()");ok(n=='Help > Save problem report…','Help has Save problem report',n)
    async with pg2.expect_download() as d: await pg2.evaluate("PMLog.save()")
    f=await d.value;ok(f.suggested_filename.startswith('PlanMark-report-') and f.suggested_filename.endswith('.txt'),'it saves a text file',f.suggested_filename)
    print('   stray errors:',[e for e in errs if 'nonexistent' not in e and 'test promise' not in e][:3]);print(f'{len(OK)}/{len(OK)+len(BAD)} passed',BAD)
  srv.kill()
asyncio.run(main())
