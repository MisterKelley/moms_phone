"""Plays jigsaws with real touches: drags every piece, tries wrong spots, taps, hints and reloads.
Usage: jigsaw_test.py <12|24|48> [picture number]
       jigsaw_test.py saved   checks that puzzles saved before the newer pictures still load, and the long menu.
Needs Playwright and Chrome."""
import os,sys,json,tempfile,random
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/jigsaw/index.html';OUT=tempfile.gettempdir();SAVED=sys.argv[1]=='saved';N=12 if SAVED else int(sys.argv[1])
# written by the first published version
OLD='{"at":"flowers","p":{"teatime":{"n":48,"in":[2,1,0,3,4,5,11,10,9,8,7,6,17,16,15,14,13,12,23,22],"order":[20,42,33,29,36,37,45,44,34,41,27,18,43,32,31,40,24,25,26,47,39,38,21,46,19,35,30,28]},"flowers":{"n":24,"in":[3,7,2,6,1,5,0,4,11],"order":[22,15,13,20,19,10,14,12,16,18,17,8,9,23,21]}},"won":{"balloons":12},"wins":1,"size":24,"ghost":true,"sound":true}'
random.seed(N)
def ok(n,c):print('PASS' if c else 'FAIL',n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True);cx.route('**/photos/list.js',lambda r:r.fulfill(body='',content_type='text/javascript'))  # only the app has this one
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg)
    def touch(t,x=0,y=0):cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[] if t=='touchEnd' else [{'x':x,'y':y}]})
    def drag(a,c,steps=5):
        touch('touchStart',*a);touch('touchMove',a[0],a[1]-20)
        for k in range(1,steps+1):touch('touchMove',a[0]+(c[0]-a[0])*k/steps,a[1]-20+(c[1]-a[1]+20)*k/steps)
        touch('touchEnd')
    left=lambda:pg.evaluate("GAME.S.at?GAME.S.p[GAME.S.at].order.length:0")
    pg.goto(B);pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/jig-menu.png')
    if SAVED:
        r=pg.evaluate("Promise.all([...document.querySelectorAll('#pics button')].map(b=>new Promise(f=>{const m=new Image();m.onload=()=>f([b.dataset.k,m.width,m.height]);m.onerror=()=>f([b.dataset.k,0,0]);m.src='pics/'+b.dataset.k+'.webp'})))")
        ok(f'{len(r)} pictures, all there and 900 x 1200',len(r)>=24 and len({x[0] for x in r})==len(r) and all(x[1:]==[900,1200] for x in r));ok('menu pictures load lazily',pg.evaluate("[...document.querySelectorAll('#pics img')].every(i=>i.loading==='lazy')"))
        ok('the first nine come in the same order',[x[0] for x in r[:9]]==['balloons','cottage','seaside','teatime','harvest','flowers','rainbow','snowman','moonlight'])
        pg.evaluate("s=>localStorage.setItem('jigsaw-1',s)",OLD);pg.reload();pg.wait_for_timeout(600);o=json.loads(OLD);ok('old saved puzzle opens where she was',pg.evaluate('GAME.S')==o and pg.locator('#tray canvas').count()==15)
        pg.locator('#board').screenshot(path=f'{OUT}/jig-saved.png');pg.click('#title');pg.wait_for_timeout(300);t=pg.locator('#pics small').all_inner_texts();ok('old progress shows in the menu',t[0]=='Finished: 12 pieces' and t[3]=='20 of 48 in place' and t[5]=='9 of 24 in place' and t.count('New')==len(t)-3)
        pg.evaluate("localStorage.setItem('jigsaw-1','{\"p\":{\"nope\":{\"n\":12}}}')");pg.reload();pg.wait_for_timeout(300);ok('damaged saved data starts cleanly',pg.locator('#pics button').count()==len(r))
        pg.evaluate("document.getElementById('pics').scrollTop=9999");pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/jig-menu-end.png');print('saved errors',er);b.close();sys.exit()
    pg.click('#pics button >> nth=%d'%(int(sys.argv[2]) if len(sys.argv)>2 else {12:0,24:3,48:5}[N]));pg.wait_for_timeout(100);pg.screenshot(path=f'{OUT}/jig-ask.png');pg.click(f'text={N} pieces');pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/jig-{N}-start.png')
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
