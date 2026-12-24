"""Colors pictures with real touches. Usage: coloring_test.py <first picture> <last picture>   (0 to 44, about ten at a time)
       coloring_test.py saved   checks that coloring saved before the newer pictures still loads, and the long menu.
Needs Playwright and Chrome."""
import os,sys,json,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/coloring/index.html';OUT=tempfile.gettempdir();SAVED=sys.argv[1]=='saved';A,Z=(0,-1) if SAVED else (int(sys.argv[1]),int(sys.argv[2]));bad=[]
# written by the first published version, and the fingerprint of its ten pictures
OLD='{"at":"cottage","p":{"sailboat":[4,3,2,1,0,10,12,17,18,19,11,13,15,6,8,5,7,9,14,16],"vase":[0,2,4,1,3,5,13,14,15,16,17,18,19,7,36,37,38],"mandala":[0,26,28,30,32,34,36,13,15,17,19,21,23,46,1,4,7,10,25,27,29,31,33,35,2,5,8,11,37,14],"cottage":[0,14,15,2,33,34,35,36,37,38,1,25]},"done":{"sailboat":1},"wins":1,"sound":true}'
FIRST='7ecddda17e43b0dc39254bb4c71b85a1fab020cb9b55779b1405db288a42979a'
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text))
    pg.goto(B);pg.wait_for_timeout(300);pg.screenshot(path=OUT+f'/col-menu{A}.png');n=lambda:pg.evaluate("(GAME.S.p[GAME.pic.id]||[]).length")
    if SAVED:
        ok('the first ten pictures are unchanged',FIRST==pg.evaluate("async()=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(ART_PICS.slice(0,10)))))].map(x=>x.toString(16).padStart(2,'0')).join('')"))
        ok(f"{pg.evaluate('ART_PICS.length')} pictures, no two with the same id",pg.evaluate("new Set(ART_PICS.map(p=>p.id)).size===ART_PICS.length&&ART_PICS.length>=36"))
        r=pg.evaluate("ART_PICS.slice(10).map(p=>[p.id,p.s.length,p.pal.length,new Set(p.s.map(s=>s[0])).size])");ok(f'new pictures have 25 to 60 areas and 7 to 10 colors, all used {r}',all(25<=s<=60 and 7<=c<=10 and u==c for _,s,c,u in r))
        pg.evaluate("s=>localStorage.setItem('coloring-1',s)",OLD);pg.reload();pg.wait_for_timeout(300);o=json.loads(OLD)
        ok('old saved coloring opens where she was',pg.evaluate("GAME.S")==o and pg.evaluate("GAME.pic.id")==o['at'] and pg.evaluate("[...document.querySelectorAll('#page path[data-i]')].filter(e=>e.getAttribute('fill').startsWith('url')).length")==len(o['p'][o['at']]))
        pg.click('#title');pg.wait_for_timeout(300);t=pg.locator('#pics small').all_inner_texts();ok('old progress shows in the menu',t[5]=='Finished' and t[2]=='17 of 45 colored' and t[4]=='12 of 47 colored' and t[9].startswith('30 of') and t.count('New')==len(t)-4)
        n=pg.evaluate("document.querySelectorAll('#pics path').length");ok('far pictures wait to be drawn',0<n<900)
        for y in range(0,9000,500):pg.evaluate("y=>document.getElementById('pics').scrollTop=y",y);pg.wait_for_timeout(60)
        ok('every small picture is drawn after scrolling',pg.evaluate("[...document.querySelectorAll('#pics button')].every((b,i)=>b.querySelectorAll('path[data-i]').length===ART_PICS[i].s.length)"));pg.screenshot(path=OUT+'/col-menu-end.png')
        pg.evaluate("localStorage.setItem('coloring-1','{\"p\":{\"butterfly\":7,\"nope\":[1],\"owl\":[0,99,-1,0]},\"at\":\"nope\"}')");pg.reload();pg.wait_for_timeout(300);ok('damaged saved data starts cleanly',pg.evaluate("GAME.S.at===null&&JSON.stringify(GAME.S.p)==='{\"owl\":[0]}'"))
        for w,h in((360,600),(412,860)):
            pg.set_viewport_size({'width':w,'height':h});worst=9e9
            for k in range(10,pg.evaluate('ART_PICS.length')):
                pg.evaluate("k=>document.querySelectorAll('#pics button')[k].click()",k);pg.evaluate("!document.getElementById('veil').hidden&&document.querySelector('#sheet .big').click()");pg.wait_for_timeout(60)
                if not pg.evaluate("()=>{const c=document.querySelector('#colors').getBoundingClientRect(),q=document.querySelector('#page').getBoundingClientRect(),m=document.querySelector('#msg').getBoundingClientRect(),t=document.querySelector('header').getBoundingClientRect();return c.bottom<=innerHeight&&q.bottom<=m.top+2&&q.top>=t.bottom-2&&q.left>=0&&q.right<=innerWidth&&document.documentElement.scrollWidth<=innerWidth}"):ok(f'picture {k} fits {w}x{h}',False)
                worst=min(worst,pg.evaluate("Math.min(...GAME.spots.map((s,i)=>GAME.at(i)[2]*2))"));pg.click('#title')
            ok(f'new pictures fit {w}x{h}, smallest area {worst:.0f}px across',True)
    for k in range(A,Z+1):
        pg.click(f'#pics button >> nth={k}');pg.wait_for_timeout(200);name=pg.evaluate("GAME.pic.id");total=pg.evaluate("GAME.pic.s.length");pg.screenshot(path=f'{OUT}/col-{k}-start.png')
        r=pg.evaluate("GAME.spots.map((s,i)=>[GAME.at(i)[2],i,GAME.pic.s[i][0]])");m=min(r);ok(f'{name}: {total} areas, smallest is {m[0]*2:.0f}px across',m[0]>=6)
        ok(f'{name} fits the screen',pg.evaluate("()=>{const c=document.querySelector('#colors').getBoundingClientRect(),q=document.querySelector('#page').getBoundingClientRect(),m=document.querySelector('#msg').getBoundingClientRect();return c.bottom<=innerHeight&&q.bottom<=m.top+2&&document.documentElement.scrollWidth<=innerWidth}"))
        w=pg.evaluate("GAME.pic.s.findIndex((s,i)=>s[0]!==GAME.col&&GAME.at(i)[2]>24)")
        if w>=0:pg.touchscreen.tap(*pg.evaluate("i=>GAME.at(i)",w)[:2]);ok('wrong number colors nothing',n()==0 and 'That area is number' in pg.inner_text('#msg'))
        for step in range(total*2):
            if n()>=total:break
            i=pg.evaluate("GAME.pic.s.findIndex((s,i)=>s[0]===GAME.col&&!GAME.S.p[GAME.pic.id].includes(i))");before=n()
            if step==1:pg.click('#hint');ok('hint flashes an area',pg.locator('.here').count()==1)
            pg.touchscreen.tap(*pg.evaluate("i=>GAME.at(i)",i)[:2])
            if n()!=before+1:ok(f'{name} area {i}',False);break
            if step==total//2:
                pg.wait_for_timeout(300);pg.screenshot(path=f'{OUT}/col-{k}-half.png');s=pg.evaluate("JSON.stringify(GAME.S)");pg.reload();pg.wait_for_timeout(200);ok('reload keeps the coloring',s==pg.evaluate("JSON.stringify(GAME.S)"))
        pg.wait_for_timeout(1100);pg.screenshot(path=f'{OUT}/col-{k}-done.png');pg.wait_for_selector('#sheet h2:has-text("Beautiful")',timeout=5000);pg.click('text=Choose a picture')
        ok(f'{name} finished',pg.locator('#pics small:text-is("Finished")').count()==k-A+1)
    print('saved data:' if SAVED else f'pictures {A}-{Z}:',f' errors {er}, failed {bad}');b.close()
