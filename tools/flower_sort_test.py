"""Plays Flower Sort with real touches. Usage: flower_sort_test.py basics | help | data | fit | play <first level> <last level> [step]
   Needs Playwright and Chrome. All stored levels are checked by: node tools/flower_sort_levels.js check"""
import json,os,random,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/flower-sort/index.html';OUT=tempfile.gettempdir();MODE=sys.argv[1];A,Z,STEP=([int(x) for x in sys.argv[2:]]+[1])[:3] if MODE=='play' else (1,0,1);bad=[]
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
FIT="""()=>{const R=e=>e.getBoundingClientRect(),h=R(document.querySelector('header')),m=R(document.querySelector('#msg')),t=R(document.querySelector('#tools')),out=[];
 document.querySelectorAll('.v,.fl').forEach(e=>{const r=R(e);if(r.left<-1||r.right>innerWidth+1||r.top<h.bottom-1||r.bottom>m.top+2)out.push(e.className)});
 if(t.bottom>innerHeight||document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight)out.push('page');
 const s=R(document.querySelector('#msg span'));if(s.width&&(s.left<4||s.right>innerWidth-4||s.height>40))out.push('msg '+s.width);return out}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg)
    ev=pg.evaluate;touch=lambda t,*q:cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':q[0],'y':q[1]}] if q else []})
    at=lambda i:ev("i=>GAME.at(i)",i)
    def tap(i):touch('touchStart',*at(i));touch('touchEnd')
    V=lambda:ev("GAME.S.g.v");G=lambda:ev("JSON.stringify(GAME.S)");msg=lambda:pg.inner_text('#msg');shot=lambda n:pg.screenshot(path=f'{OUT}/fs-{n}.png')
    pg.goto(B);pg.wait_for_timeout(400)
    v0=V()
    if MODE=='basics':
        ok('no dialog at the start, one short instruction',pg.locator('#veil').is_hidden() and 'Tap a vase' in msg())
        tap(len(v0)-1);ok('an empty vase cannot be picked',ev("GAME.pick")==-1 and V()==v0)
        a,c=next((i,j) for i in range(3) for j in range(3) if i!=j and v0[i][-1]!=v0[j][-1]);tap(a);tap(c);ok('a wrong move changes nothing and lifts the other flowers',V()==v0 and ev("GAME.pick")==c and 'match' in msg() or 'full' in msg());tap(c);ok('tapping again puts them down',ev("GAME.pick")==-1)
        pg.click('#hint');g=ev("GAME.glow");ok('hint marks two vases',pg.locator('.o.hint').count()==2 and len(g)==2 and 'as shown' in msg());shot('hint')
        tap(g[0]);tap(g[1]);v1=V();ok('two taps move the flowers',v1!=v0);pg.wait_for_timeout(120);shot('glide')
        s=G();pg.reload();pg.wait_for_timeout(300);ok('reload keeps the exact position',s==G());pg.click('#undo');ok('undo still works after closing',V()==v0 and pg.locator('#undo').is_disabled())
        touch('touchStart',*at(g[0]));q=at(g[1]);touch('touchMove',*q);touch('touchEnd');ok('sliding from vase to vase works too',V()==v1)
        pg.click('#more');ok('extra vase, once',len(V())==len(v0)+1 and pg.locator('#more').is_disabled());pg.reload();pg.wait_for_timeout(200);ok('extra vase is kept',len(V())==len(v0)+1);pg.click('#undo');ok('undo gives the extra vase back',V()==v1 and pg.locator('#more').is_enabled())
    if MODE=='help':
        # a long random wander, then undo all the way home; sheets that offer help are answered in turn
        random.seed(4);helped={}
        for n in (150,200,228,239):
            ev("n=>GAME.go(n)",n);home=V()
            for k in range(45):
                pg.wait_for_timeout(5)
                if ev("Vase.won(GAME.S.g.v)"):break
                m=ev("Vase.moves(GAME.S.g.v)")
                if not m or ev("Vase.solve(GAME.S.g.v,12)===false"):
                    if 'find a way' in msg():pg.click('#hint')  # after Undo the page only suggests a hint, and the hint must tell the truth
                    pg.wait_for_selector('#sheet h2:has-text("stuck")',timeout=15000);shot('stuck');o=pg.locator('#sheet .big').all_inner_texts();pick=o[sum(helped.values())%len(o)];pg.click(f'#sheet >> text={pick}');helped[pick]=helped.get(pick,0)+1
                    if 'good spot' in pick or 'extra' in pick:ok(f'level {n+1}: "{pick}" leads to a position that can be won',ev("!!Vase.solve(GAME.S.g.v)"))
                    continue
                x=random.choice(m);tap(x[0]);tap(x[1])
            if ev("Vase.won(GAME.S.g.v)"):print(f'level {n+1}: wandered into a win');pg.click('text=Next level');continue
            pg.wait_for_timeout(1000)
            if pg.locator('#veil').is_visible():pg.click('#sheet >> text=good spot')
            while pg.locator('#undo').is_enabled():pg.click('#undo')
            ok(f'level {n+1}: undo goes all the way back',V()==home)
        ok(f'help was offered and used {helped}',len(helped)==3)
    if MODE=='data':
        good=ev("JSON.stringify((GAME.go(20),GAME.S))");o=json.loads(good)
        def load(s):ev("s=>localStorage.setItem('flower-sort-1',s)",s);pg.reload();pg.wait_for_timeout(150);return ev("GAME.S")
        wrecks={'not json':'{oops','null':'null','number':'7','no vases':'{"n":4,"g":{}}','bad kind':json.dumps({**o,'g':{**o['g'],'v':[[99]]+o['g']['v'][1:]}}),'lost flower':json.dumps({**o,'g':{**o['g'],'v':[o['g']['v'][0][:3]]+o['g']['v'][1:]}}),
         'bad history':json.dumps({**o,'g':{**o['g'],'h':[[0,1,3]]}}),'odd history':json.dumps({**o,'g':{**o['g'],'h':['x',None]}}),'odd vase':json.dumps({**o,'g':{**o['g'],'v':{'0':1}}}),'missing vase':json.dumps({**o,'g':{**o['g'],'v':o['g']['v'][:-1]}}),'bad level':json.dumps({**o,'n':-3.5})}
        for k,w in wrecks.items():
            s=load(w);ok(f'damaged data, {k}: a playable game',ev("!!Vase.solve(GAME.S.g.v)&&document.querySelectorAll('.fl').length===GAME.S.g.v.flat().length") and isinstance(s['n'],int) and s['n']>=0)
        ok('damaged position keeps her level',load(wrecks['lost flower'])['n']==20);ok('good data is taken as it is',load(good)==o)
        pg.click('#title');shot('settings');pg.click('#sSound');ok('sound switch is saved',json.loads(ev("localStorage.getItem('flower-sort-1')"))['sound'] is False)
        pg.click('text=Start over from level 1');shot('sure');pg.click('text=No, keep my place');ok('keeping her place',ev("GAME.S.n")==20);m=ev("GAME.next()");tap(m[0]);tap(m[1]);pg.click('#title');pg.click('text=Start this level again');ok('start this level again',V()==o['g']['v'] and ev("GAME.S.n")==20)
        pg.click('#title');pg.click('text=Start over from level 1');pg.click('text=Yes, start over');ok('start over',ev("GAME.S.n")==0 and V()==v0)
    if MODE=='fit':
        # every size, every number of kinds, with and without the extra vase; also a run lifted out of each vase
        for w,h in ((384,750),(360,600),(412,860)):
            pg.set_viewport_size({'width':w,'height':h});low=99;out=[];wide=99
            for k in range(3,11):
                ev("k=>GAME.go(LEVELS.findLastIndex(l=>l.split(' ').length===k))",k)
                for x in (0,1):
                    if x:pg.click('#more')
                    pg.wait_for_timeout(450);low=min(low,ev("GAME.size"));out+=ev(FIT)
                    wide=min(wide,abs(at(1)[0]-at(0)[0]))
                    for i in range(k):
                        tap(i)
                        if i in(0,k-1):pg.wait_for_timeout(450);out+=ev(FIT)
                    pg.click('#hint');out+=ev(FIT)
                    if x and k in(8,10):pg.wait_for_timeout(450);shot(f'{w}-{k}')
            ok(f'everything fits at {w}x{h}: smallest flower {low:.0f}px, narrowest vase target {wide:.0f}px {out}',not out and wide>=44)
        pg.set_viewport_size({'width':384,'height':750})
    taps=0;slow=0
    for n in range(A,Z+1,STEP):
        ev("n=>GAME.go(n-1)",n);k=0
        while not ev("Vase.won(GAME.S.g.v)"):
            m=ev("()=>{const t=performance.now(),m=GAME.next();return[...m,performance.now()-t]}");slow=max(slow,m[3]);left=ev("GAME.S.g.h.length");tap(m[0]);tap(m[1]);taps+=2;k+=1
            if ev("GAME.S.g.h.length")!=left+1:ok(f'level {n} move {k}',False);break
            if n==A and k==9:pg.wait_for_timeout(1300);shot(f'mid-{n}')
        pg.wait_for_selector('#sheet h2:has-text("Beautiful")',timeout=15000)
        if n in(A,A+2):pg.wait_for_timeout(700);shot(f'win-{n}')
        if ev("GAME.S.n")!=n or json.loads(ev("localStorage.getItem('flower-sort-1')"))['n']!=n:ok(f'level {n} counted',False)
        pg.click('text=Next level')
    if MODE=='play':ok(f'levels {A} to {Z} step {STEP} finished by touch ({taps} taps), slowest hint {slow:.1f} ms',not bad)
    if MODE=='basics':
        r=ev("()=>{const t=performance.now();let bad=0;for(let n=0;n<900;n++){const v=GAME.level(n);if(!Vase.solve(v)||v.some(Vase.done))bad++}return[bad,(performance.now()-t)/900]}");ok(f'levels 1 to 900 all have a way through ({r[1]:.1f} ms each)',r[0]==0)
    ok(f'no page errors {er}',not er);print('failed',bad);b.close();sys.exit(1 if bad else 0)
