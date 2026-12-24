"""Plays jigsaws with real touches: drags every piece, tries wrong spots, taps, hints and reloads.
Usage: jigsaw_test.py <12|24|48>   Needs Playwright and Chrome."""
import os,sys,tempfile,random
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/jigsaw/index.html';OUT=tempfile.gettempdir();N=int(sys.argv[1]);random.seed(N)
def ok(n,c):print('PASS' if c else 'FAIL',n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg)
    def touch(t,x=0,y=0):cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[] if t=='touchEnd' else [{'x':x,'y':y}]})
    def drag(a,c,steps=5):
        touch('touchStart',*a);touch('touchMove',a[0],a[1]-20)
        for k in range(1,steps+1):touch('touchMove',a[0]+(c[0]-a[0])*k/steps,a[1]-20+(c[1]-a[1]+20)*k/steps)
        touch('touchEnd')
    left=lambda:pg.evaluate("GAME.S.at?GAME.S.p[GAME.S.at].order.length:0")
    pg.goto(B);pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/jig-menu.png')
    pg.click('#pics button >> nth=%d'%{12:0,24:3,48:5}[N]);pg.wait_for_timeout(100);pg.screenshot(path=f'{OUT}/jig-ask.png');pg.click(f'text={N} pieces');pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/jig-{N}-start.png')
    def piece(k=None):  # the middle of a piece that is fully on screen
        return pg.evaluate("""k=>{const c=[...document.querySelectorAll('#tray canvas')];const e=k===null?c[0]:c.find(q=>+q.dataset.i===k);e.scrollIntoView({inline:'center'});const r=e.getBoundingClientRect();return[+e.dataset.i,r.x+r.width/2,r.y+r.height/2]}""",k)
    aim=lambda i:pg.evaluate("i=>{const[x,y]=GAME.rect(i);return[x,y+Math.min(46,GAME.ph*.55)]}",i)
    n=left();i,x,y=piece();t=aim((i+N//2)%N);drag((x,y),t);pg.wait_for_timeout(450);ok('wrong spot goes back to the tray',left()==n and pg.locator('#air').count()==0)
    sx=pg.evaluate("document.getElementById('tray').scrollLeft=0");touch('touchStart',300,y)
    for k in range(1,9):touch('touchMove',300-k*22,y);pg.wait_for_timeout(16)
    touch('touchEnd');pg.wait_for_timeout(300);ok('sideways swipe scrolls the tray',pg.evaluate("document.getElementById('tray').scrollLeft")>60 and left()==n)
    i,x,y=piece();pg.touchscreen.tap(x,y);pg.touchscreen.tap(*pg.evaluate("i=>GAME.rect(i)",i));ok('tap a piece, tap its spot',left()==n-1)
    pg.click('#hint');pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/jig-{N}-hint.png');s=pg.evaluate("()=>{const r=document.getElementById('spot').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]}");pg.touchscreen.tap(*s);ok('hint shows the right spot',left()==n-2)
    pg.click('#edge');c=pg.locator('#tray canvas').count();e=pg.evaluate("GAME.S.p[GAME.S.at].order.length");ok(f'edges only ({c} of {e})',0<c<e);pg.click('#edge')
    half=False
    while left():
        i,x,y=piece();t=aim(i);m=left();j=min(12,pg.evaluate("GAME.ph")*.25);drag((x,y),(t[0]+random.uniform(-j,j),t[1]+random.uniform(-j,j)))
        if left()!=m-1:ok(f'piece {i} placed',False);break
        if not half and m<=N//2:
            half=True;pg.wait_for_timeout(700);pg.screenshot(path=f'{OUT}/jig-{N}-half.png');a=pg.evaluate("JSON.stringify(GAME.S)");pg.reload();pg.wait_for_timeout(500);ok('reload keeps the puzzle',a==pg.evaluate("JSON.stringify(GAME.S)"))
    pg.wait_for_timeout(1300);pg.screenshot(path=f'{OUT}/jig-{N}-done.png');pg.wait_for_selector('#sheet h2:has-text("Beautiful")',timeout=5000);ok('finished',True);pg.wait_for_timeout(700);pg.screenshot(path=f'{OUT}/jig-{N}-win.png')
    pg.click('text=Next picture');pg.wait_for_timeout(400);ok('next picture opens',left()==N);pg.click('#title');ok('picture list shows it finished',pg.locator('text=Finished').count()==1)
    ok('nothing wider than the screen',pg.evaluate("document.documentElement.scrollWidth<=innerWidth"));print(N,'errors',er);b.close()
