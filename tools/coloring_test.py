"""Colors pictures with real touches. Usage: coloring_test.py <first picture> <last picture>   Needs Playwright and Chrome."""
import os,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/coloring/index.html';OUT=tempfile.gettempdir();A,Z=int(sys.argv[1]),int(sys.argv[2]);bad=[]
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text))
    pg.goto(B);pg.wait_for_timeout(300);pg.screenshot(path=OUT+f'/col-menu{A}.png');n=lambda:pg.evaluate("(GAME.S.p[GAME.pic.id]||[]).length")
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
    print(f'pictures {A}-{Z}: errors {er}, failed {bad}');b.close()
