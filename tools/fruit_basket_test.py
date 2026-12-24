"""Plays Fruit Basket with real touches. Usage: fruit_basket_test.py [checks|settings|sizes|play <first level> <last level>]   Needs Playwright and Chrome.
Every level is also played by tools/fruit_basket_sim.js, which needs only Node."""
import json,os,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/fruit-basket/index.html';OUT=tempfile.gettempdir();K='fruit-basket-1'
MODE=sys.argv[1] if len(sys.argv)>1 else 'checks';A,Z=(int(sys.argv[2]),int(sys.argv[3])) if MODE=='play' else (0,0);bad=[]
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n,flush=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);er=[]
    def phone(w=384,h=750,**k):
        cx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True,**k);pg=cx.new_page()
        pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));pg.goto(B);pg.wait_for_timeout(300);return pg,cx.new_cdp_session(pg)
    pg,cd=phone()
    touch=lambda t,*q:cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':q[0],'y':q[1]}] if q else []})
    J=lambda s,*a:pg.evaluate(s,*a);board=lambda:J("JSON.stringify([GAME.S.g,GAME.S.n])");cells=lambda:J("JSON.stringify(GAME.S.g.b)")
    def slide(m):
        a,c=J("m=>m.map(GAME.spot)",m);touch('touchStart',*a)
        for k in range(1,4):touch('touchMove',a[0]+(c[0]-a[0])*k/3,a[1]+(c[1]-a[1])*k/3)
        touch('touchEnd')
    rest=lambda:pg.wait_for_function("!GAME.busy||!document.querySelector('#veil').hidden",timeout=9000)
    best=lambda:J("GAME.E.best(GAME.S.g)")
    same=lambda:J("JSON.stringify(GAME.shown())===JSON.stringify(GAME.S.g.b)")
    if MODE=='play':
        moves=[]
        for l in range(A,Z+1):
            J("l=>GAME.go(l-1)",l);pg.wait_for_timeout(50);n=0
            while pg.locator('#veil').is_hidden():
                m=best()
                if n%4==3:pg.touchscreen.tap(*J("i=>GAME.spot(i)",m[0]));pg.touchscreen.tap(*J("i=>GAME.spot(i)",m[1]))
                else:slide(m if n%2 else m[::-1])
                n+=1;rest()
                if pg.locator('#veil').is_hidden() and not same():ok(f'level {l} picture matches the saved board',False);break
                if n>150:ok(f'level {l} finished',False);break
            moves.append(n)
            if J("GAME.S.n")!=l:ok(f'level {l} counted',False)
            if l%3==1:pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/fb-win.png')
            pg.click('text=Next level')
        ok(f'levels {A} to {Z} played to the end by touch, moves {moves}',not bad)
    if MODE=='checks':
        ok('first words',pg.inner_text('#msg')=='Slide a fruit to line up three.')
        # a wrong move
        w=J("()=>{for(let i=0;i<48;i++)if(i%7<6&&!GAME.E.good(GAME.S.g,i,i+1)&&GAME.S.g.b[i]!==GAME.S.g.b[i+1])return[i,i+1]}");g=board();slide(w);pg.wait_for_timeout(180);pg.screenshot(path=OUT+'/fb-wrong.png');rest()
        ok('a wrong slide changes nothing and there is nothing to undo',board()==g and same() and pg.locator('#undo').is_disabled());print('   ',pg.inner_text('#msg'))
        # hint
        pg.click('#hint');h=J("GAME.shown().map((e,i)=>0)&&[...document.querySelectorAll('.p.hint')].length");ok('hint wiggles two fruit that make a real match',h==2 and J("GAME.E.good(GAME.S.g,...GAME.E.best(GAME.S.g))"));pg.wait_for_timeout(250);pg.screenshot(path=OUT+'/fb-hint.png')
        # closed in the middle of the falling
        before=board();b0=cells();slide(best());pg.wait_for_timeout(230);mid=pg.evaluate("GAME.busy");saved=J("k=>localStorage.getItem(k)",K);pg.reload();pg.wait_for_timeout(300)
        o=json.loads(saved);ok('closing while fruit is falling keeps a whole settled board',mid and json.dumps(o['g'],separators=(',',':'))==J("JSON.stringify(GAME.S.g)") and same() and J("GAME.E.sane(GAME.S.g)") and cells()!=b0)
        pg.click('#undo');pg.wait_for_timeout(100);ok('undo works even after reopening',board()==before and same())
        slide(best());pg.wait_for_timeout(230);pg.screenshot(path=OUT+'/fb-pop.png');rest();pg.click('#undo')
        # several moves, then all the way back
        first=board();N=3
        for _ in range(N):slide(best());rest()
        for _ in range(N):pg.click('#undo')
        ok('undo goes all the way back',board()==first and pg.locator('#undo').is_disabled())
        # touches while things move, and a new size in mid fall
        slide(best())
        for _ in range(4):slide(best())
        pg.set_viewport_size({'width':412,'height':860});pg.wait_for_timeout(200);rest();ok('hurried touches and a new size in mid fall are harmless',same() and J("GAME.E.sane(GAME.S.g)"));pg.set_viewport_size({'width':384,'height':750});pg.wait_for_timeout(200)
        # a new size during the very last move still finishes the level
        J("()=>{GAME.go(0);GAME.S.g.goal[0].left=1}");
        for _ in range(12):
            slide(best());pg.wait_for_timeout(120)
            if J("GAME.E.won(GAME.S.g)"):break
            rest()
        pg.set_viewport_size({'width':384,'height':700});pg.wait_for_timeout(500);ok('a new size during the last move still finishes the level',J("GAME.S.n")==1 and pg.locator('#veil').is_visible());pg.set_viewport_size({'width':384,'height':750});pg.click('text=Next level')
        # shuffle, and a board with no moves mixes itself
        f=J("JSON.stringify(GAME.S.g.b.slice().sort())");u=cells();pg.click('#mix');rest();ok('shuffle keeps the same fruit, leaves a move',J("JSON.stringify(GAME.S.g.b.slice().sort())")==f and cells()!=u and J("GAME.E.moves(GAME.S.g).length>0") and same());pg.click('#undo');ok('shuffle can be undone',cells()==u)
        ok('stuck boards mix themselves',J("""()=>{const E=GAME.E;let n=0;for(let s=0;s<60;s++){const g=E.level(s*3);for(let i=0;i<g.b.length;i++)if(g.b[i]>=0&&g.b[i]<9)g.b[i]=g.k[((i%7)+(i/7|0)*2)%5];if(E.moves(g).length)continue;n++;if(!E.shuffle(g,Math.random).length||!E.sane(g)||!E.moves(g).length)return false}return n>20}"""))
        # special fruit shown once with words
        J("()=>{GAME.go(20);GAME.S.t={}}")
        for s,word in((10,'row'),(20,'around')):
            hit=False
            for _ in range(40):
                m=J("""s=>{const E=GAME.E,g=GAME.S.g;for(const [a,c] of E.moves(g)){const t=g.b.slice();const q=[[a,c],[c,a]];const h=JSON.parse(JSON.stringify(g));if(E.play(h,a,c,E.seeded(1))[0].made.some(x=>(x[1]/10|0)*10===s))return[a,c]}return null}""",s)
                if m:slide(m);rest();hit=J("s=>GAME.S.g.b.some(c=>c>=s&&c<s+10)",s);t=pg.inner_text('#msg');break
                pg.click('#mix');rest()
            print('   ',word,m and t);ok(f'special fruit that clears {word}',bool(m) and (word in t or not hit))
            if s==10:J("GAME.S.t.sun=0")
        pg.wait_for_timeout(200);pg.screenshot(path=OUT+'/fb-special.png')
    if MODE=='settings':
        # settings: sound, start over with a second question
        J("GAME.go(4)");pg.click('#title');ok('Done comes first',pg.locator('#sheet .big').first.inner_text()=='Done');pg.screenshot(path=OUT+'/fb-set.png');pg.click('#sSound');pg.click('text=Done');ok('sound setting is kept',J("k=>JSON.parse(localStorage[k]).sound",K) is False)
        g0=cells();slide(best());rest();pg.click('#title');pg.click('text=Start this level again');ok('same level again, same board',cells()==g0)
        pg.click('#title');pg.click('text=Start over from');pg.click('text=Stay on level');ok('start over can be refused',J("GAME.S.n")==4);pg.click('#title');pg.click('text=Start over from');pg.click('text=Yes');ok('start over',J("GAME.S.n")==0)
        # idle hint
        J("GAME.go(3)");pg.wait_for_timeout(11000);a=pg.locator('.p.hint').count();pg.wait_for_timeout(1800);ok('after 12 quiet seconds two fruit wiggle',a==0 and pg.locator('.p.hint').count()==2)
        # damaged saves
        good=J("k=>localStorage[k]",K);v=json.loads(good);cases=['','{','null','5','[]','{"n":-3}','{"n":"x","g":{}}']
        for f in('b','leaf','goal','k','lo','hi','h'):
            for x in(None,[],[1,2],'zz',{}):c=json.loads(good);c['g'][f]=x;cases.append(json.dumps(c))
        c=json.loads(good);c['g']['b'][10]=55;cases.append(json.dumps(c));c=json.loads(good);c['g']['b']=[c['g']['b'][0]]*49;cases.append(json.dumps(c));c=json.loads(good);c['u']=[{'b':[1]},5,None];cases.append(json.dumps(c));c=json.loads(good);c['g']['goal'][0]['left']=0;c['g']['goal'][1]['left']=0;cases.append(json.dumps(c))
        fine=0
        for c in cases:
            J("([k,c])=>localStorage.setItem(k,c)",[K,c]);pg.reload();pg.wait_for_timeout(60);r=J("window.GAME&&GAME.E.sane(GAME.S.g)&&!GAME.E.won(GAME.S.g)&&GAME.E.moves(GAME.S.g).length>0")
            fine+=bool(r)
            if not r:print('   damaged',c[:80])
        ok(f'{len(cases)} kinds of damaged saves all open safely',fine==len(cases))
        c=json.loads(good);c['g']['b'][10]=55;J("([k,c])=>localStorage.setItem(k,c)",[K,json.dumps(c)]);pg.reload();pg.wait_for_timeout(100);ok('a damaged board keeps her level number',J("GAME.S.n")==3)
        ok('making a level is quick (slowest %.1f ms)'%(t:=J("()=>{let m=0;for(let n=0;n<240;n++){const t=performance.now();GAME.E.level(n);m=Math.max(m,performance.now()-t)}return m}")),t<50)
    if MODE=='sizes':
        # everything on screen at each size
        for w,h in((384,750),(360,600),(412,860)):
            pg,cd=phone(w,h);small=99;out=[]
            for n in list(range(0,60,3))+[62,78,99,103,157,175,214]:
                J("n=>GAME.go(n)",n);pg.wait_for_timeout(30)
                q=J("""()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),a=r('#goal'),m=r('#plate'),t=r('#tools'),g=r('#msg'),s=r('#msg span'),i=r('#title');return[GAME.size,a.top>=i.bottom&&m.top>=a.bottom-1&&m.bottom<=g.top+4&&g.bottom<=t.top+1&&t.bottom<=innerHeight&&m.left>=0&&m.right<=innerWidth&&a.left>7&&a.right<innerWidth-7&&s.height<40&&s.right<=innerWidth&&document.documentElement.scrollHeight<=innerHeight]}""")
                small=min(small,q[0]);q[1] or out.append(n)
            ok(f'{w}x{h}: everything on screen, smallest square {small}px {out}',not out and small>=44)
            for n in(175,99):J("n=>GAME.go(n)",n);pg.wait_for_timeout(150);pg.screenshot(path=f'{OUT}/fb-{w}-{n}.png')
            pg.context.close()
        pg,cd=phone(reduced_motion='reduce');m=best();slide(m);rest();ok('works with reduced motion',J("GAME.S.u.length")==1 and same())
    ok(f'no page errors {er}',not er);b.close()
print('FAILED '+str(bad) if bad else 'ALL PASS');sys.exit(bool(bad))
