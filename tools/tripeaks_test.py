"""Plays TriPeaks with real touches. Usage: tripeaks_test.py rules | tripeaks_test.py saves | tripeaks_test.py <first level> <last level> [step]   Needs Playwright and Chrome.
The deals themselves are checked by: node tools/tripeaks_deals.js check"""
import os,sys,tempfile,json
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/tripeaks/index.html';OUT=os.path.join(tempfile.gettempdir(),'tripeaks');os.makedirs(OUT,exist_ok=True);bad=[]
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
CENTER="i=>{const r=document.querySelector(`[data-i='${i}']`).getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]}"
# every card, pile and button on screen, nothing on top of anything it should not be, one line of message
FITS="""()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),g=GAME.S.g,m=GAME.P.left(g),t=q('#tools'),h=q('header'),ms=q('#msg'),pl=q('#ring'),out=[];let w=1e9;
g.p.forEach((_,i)=>{if(!(m>>i&1))return;const r=q(`[data-i='${i}']`);w=Math.min(w,r.width);if(r.left<0||r.right>innerWidth||r.top<h.bottom||r.bottom>pl.top)out.push('card '+i)});
for(const s of['#ring','#find','#count']){const r=q(s);if(r.width&&(r.left<0||r.right>innerWidth||r.bottom>ms.top+9))out.push(s)}
const s=document.querySelector('#msg span');if(s.textContent&&s.getBoundingClientRect().height>40)out.push('message '+s.textContent);
if(t.bottom>innerHeight||ms.bottom>t.top+1||document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight)out.push('page');
document.querySelectorAll('button').forEach(b=>{const r=b.getBoundingClientRect();if(r.width&&(r.height<44||r.width<44))out.push('small button')});return[w,out]}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);er=[]
    def phone(w=384,h=750,calm=False):
        cx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True,reduced_motion='reduce' if calm else 'no-preference');pg=cx.new_page();pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg)
        def tap(x,y,wob=0):
            cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
            if wob:cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+wob,'y':y+wob/2}]})
            cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        def button(s):r=pg.locator(s).bounding_box();tap(r['x']+r['width']/2,r['y']+r['height']/2)
        pg.goto(B);pg.wait_for_timeout(350);return pg,tap,button
    pg,tap,button=phone();st=lambda:pg.evaluate("JSON.stringify(GAME.S)");msg=lambda:pg.inner_text('#msg');card=lambda i:pg.evaluate(CENTER,i);go=lambda n:(pg.evaluate("n=>GAME.go(n)",n),pg.wait_for_timeout(330))
    nxt=lambda:pg.evaluate("()=>{const m=GAME.step(GAME.S.g);return m<0?GAME.S.g.s.at(-1):m}")
    if sys.argv[1]=='rules':
        ok('first message',msg()=='Tap a card one higher or one lower.' and pg.locator('#veil').is_hidden());a=st()
        x=pg.evaluate("()=>{const g=GAME.S.g,P=GAME.P;return[g.p.findIndex((_,i)=>!P.free(g,i)),g.p.findIndex((_,i)=>P.free(g,i)&&!P.near(g.c[i],P.open(g)))]}")
        r=pg.locator(f"[data-i='{x[0]}']").bounding_box();tap(r['x']+25,r['y']+20);ok('a covered card stays put',st()==a and 'covered' in msg())
        if x[1]>=0:tap(*card(x[1]));ok('a card that does not fit stays put: '+msg(),st()==a and 'You need' in msg())
        i=nxt();tap(*card(i),wob=14);pg.wait_for_timeout(330);ok('a slightly wobbly tap takes a card',pg.evaluate("GAME.S.g.w.at(-1)")==i)
        z=st();pg.reload();pg.wait_for_timeout(300);ok('reload keeps the position',st()==z);button('#undo');pg.wait_for_timeout(330);ok('undo works even after a reload',st()==a and pg.locator('#undo').is_disabled())
        # hints alone, from start to finish, never go in circles
        go(120);k=0
        while pg.locator('#veil').is_hidden() and k<60:
            if pg.evaluate("GAME.busy"):pg.wait_for_timeout(100);continue
            button('#hint');g=pg.evaluate("()=>{const e=document.querySelector('.card.hint');return e&&+e.dataset.i}");t=msg();tap(*card(g));k+=1;pg.wait_for_timeout(280)
        ok(f'hints alone win level 121 in {k} taps',k<60 and 'Well done' in pg.inner_text('#sheet'));pg.wait_for_timeout(500);pg.screenshot(path=OUT+'/win.png');ok('win is saved',json.loads(pg.evaluate("localStorage['tripeaks-1']"))['n']==121);button('#sheet .big:not(.plain)')
        # use up the whole pile on purpose, then take the help
        traps=pg.evaluate("()=>[0,47,190].map(n=>{for(;;n++){const P=GAME.P,g=GAME.level(n);while(g.s.length)P.draw(g);while(P.moves(g).length)P.take(g,P.moves(g)[0]);if(!P.won(g))return n}})")
        for lv in traps:
            go(lv);n=pg.evaluate("GAME.S.g.s.length")
            for _ in range(n):tap(*card(pg.evaluate("GAME.S.g.s.at(-1)")));pg.wait_for_timeout(30)
            while pg.evaluate("GAME.P.moves(GAME.S.g).length"):tap(*card(pg.evaluate("GAME.P.moves(GAME.S.g)[0]")));pg.wait_for_timeout(280)
            pg.wait_for_selector('#sheet h2:has-text("No more moves")',timeout=3000)
            if lv==traps[1]:
                pg.wait_for_timeout(300);pg.screenshot(path=OUT+'/stuck.png');pg.reload();pg.wait_for_timeout(400);ok('reopening while stuck: no pop-up, still helpful',pg.locator('#veil').is_hidden() and '+5' in msg());pg.screenshot(path=OUT+'/stuck2.png');ok('stuck screen fits',not pg.evaluate(FITS)[1]);button('#hint');ok('hint points at the help','+5' in msg());button('#more')
            else:button('#sheet .big:not(.plain)')
            pg.wait_for_timeout(330);f=pg.evaluate(FITS);ok(f'five more cards on level {lv+1}: {msg()}',pg.evaluate("GAME.S.g.s.length")==5 and not f[1])
            if lv==traps[1]:pg.screenshot(path=OUT+'/five.png')
            k=0
            while pg.locator('#veil').is_hidden() and k<40:
                if pg.evaluate("GAME.busy"):pg.wait_for_timeout(100);continue
                tap(*card(nxt()));k+=1;pg.wait_for_timeout(40)
            ok(f'and it is won from there ({k} taps)','Well done' in pg.inner_text('#sheet'));button('#sheet .big:not(.plain)')
    elif sys.argv[1]=='saves':
        # undo all the way back; many +5s
        go(60);a=st()
        for _ in range(12):tap(*card(nxt()));pg.wait_for_timeout(30)
        for _ in range(12):button('#undo');pg.wait_for_timeout(30)
        ok('undo goes all the way back',st()==a)
        for _ in range(9):button('#more')
        ok('extra cards stop when there are plenty: '+msg(),pg.evaluate("GAME.S.g.s.length")<=36 and 'plenty' in msg())
        # settings
        button('#title');pg.wait_for_timeout(200);pg.screenshot(path=OUT+'/settings.png');button('#sSound');ok('sound switch',pg.evaluate("GAME.S.sound")==False);button('text=Start this level again');ok('start again',pg.evaluate("GAME.S.g.w.length")==1 and pg.evaluate("GAME.S.n")==60)
        button('#title');button('text=Start over from level 1');pg.wait_for_timeout(200);pg.screenshot(path=OUT+'/sure.png');button('#sheet .big:not(.plain)');ok('second thoughts keep her place',pg.evaluate("GAME.S.n")==60);button('#title');button('text=Start over from level 1');button('text=Yes, start over');ok('start over',pg.evaluate("GAME.S.n")==0 and pg.inner_text('#title')=='Level 1')
        # damaged saves
        good=json.loads(st());hurt=['','{','null','[]','{"n":-3}','{"n":"x","g":5}','{"n":4,"g":{"p":[],"c":[],"s":[],"w":[]}}']
        for f in("g['w']=[]","g['w']=[0]","g['s'][0]=g['s'][1]","g['c'][0]=99","g['p'][0]=[40,1]","g['c'].pop()","g['s'].append(777)","g['w'].append(0)","g['p']=None","g['s'].append(0)"):
            o=json.loads(json.dumps(good));exec(f,{'g':o['g']});hurt.append(json.dumps(o))
        bads=[]
        for h in hurt:
            pg.evaluate("h=>localStorage.setItem('tripeaks-1',h)",h);pg.reload();pg.wait_for_timeout(120)
            if not pg.evaluate("GAME.P.sound(GAME.S.g)&&GAME.S.g.w.length===1&&document.querySelectorAll('.card').length===GAME.S.g.c.length"):bads.append(h[:80])
        ok(f'{len(hurt)} kinds of damaged saves start fresh {bads}',not bads)
        late=pg.evaluate("()=>{let bad=0,m=0;for(let n=200;n<1500;n++){const t=performance.now(),g=GAME.level(n);if(!GAME.P.sound(g)||!GAME.P.solve(g))bad++;m=Math.max(m,performance.now()-t)}return[bad,m]}");ok(f'levels 201 to 1500 can all be won (slowest {late[1]:.0f} ms)',late[0]==0)
        for w,h in((384,750),(360,600),(412,860)):
            q,_,_=phone(w,h,calm=True);small=99;wrong=[]
            for n in range(200):
                q.evaluate("n=>GAME.go(n)",n);f=q.evaluate(FITS);small=min(small,f[0]);wrong+=[(n+1,f[1])] if f[1] else []
            ok(f'all 200 levels fit {w}x{h}, smallest card {small:.0f}px wide {wrong[:3]}',not wrong);q.context.close()
        pg.set_viewport_size({'width':360,'height':600});pg.wait_for_timeout(400);ok('turning or resizing redraws',not pg.evaluate(FITS)[1])
    else:
        A,Z=int(sys.argv[1]),int(sys.argv[2]);step=int(sys.argv[3]) if len(sys.argv)>3 else 1;won=0
        for lv in range(A,Z+1,step):
            pg.evaluate("n=>GAME.go(n)",lv-1);pg.wait_for_timeout(40);k=0
            while not pg.evaluate("GAME.busy") and k<70:tap(*card(nxt()));k+=1
            pg.wait_for_selector('#sheet h2:has-text("Well done")',timeout=4000)
            if pg.evaluate("GAME.S.n")==lv:won+=1
            else:ok(f'level {lv}',False)
            button('#sheet .big:not(.plain)')
        ok(f'levels {A}-{Z} step {step}: {won} played to the end by touch',won==len(range(A,Z+1,step)))
    ok(f'no page errors {er[:3]}',not er);print('failed:',bad);b.close();sys.exit(bool(bad))
