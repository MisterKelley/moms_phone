"""Plays Sudoku with real touches. Usage: sudoku_test.py rules | play <first level> <last level> [step]   Needs Playwright and Chrome.
The levels themselves are checked by: node tools/sudoku_levels.js check"""
import json,os,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/sudoku/index.html';OUT=tempfile.gettempdir()+'/sudoku';os.makedirs(OUT,exist_ok=True);bad=[]
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
FITS="""()=>{const r=q=>document.querySelector(q).getBoundingClientRect(),g=r('#grid'),m=r('#msg'),p=r('#pad'),t=r('#tools'),s=r('#msg span'),o=[];
 if(g.top<m.bottom-1)o.push('board over message');if(g.bottom>p.top+1)o.push('board over numbers');if(p.bottom>t.top+1)o.push('numbers over tools');if(t.bottom>innerHeight)o.push('tools off screen');
 if(g.left<0||g.right>innerWidth||document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight)o.push('scrolls');
 for(const b of document.querySelectorAll('button'))if(b.offsetWidth&&!b.closest('#veil')){const q=b.getBoundingClientRect();if(q.left<-1||q.right>innerWidth+1)o.push('button off side')}
 if(s.width&&(s.height>40||s.left<0||s.right>innerWidth))o.push('message too long: '+document.querySelector('#msg').innerText);return o}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg)
    ev=pg.evaluate;touch=lambda t,*q:cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':q[0],'y':q[1]}] if q else []})
    def tap(sel,i=0,wobble=0):
        x,y=ev("([s,i])=>{const r=document.querySelectorAll(s)[i].getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]}",[sel,i]);touch('touchStart',x,y)
        if wobble:touch('touchMove',x+wobble,y+wobble)
        touch('touchEnd')
    sq=lambda i,w=0:tap('.c',i,w);num=lambda d:tap('#pad button',d-1);V=lambda:ev("GAME.S.g.v");A=lambda:ev("GAME.A");S=lambda:ev("JSON.stringify(GAME.S)");msg=lambda:pg.inner_text('#msg')
    empty=lambda:[i for i,d in enumerate(V()) if not d]
    def fits(n):
        o=ev(FITS)
        if o:ok(f'{n}: {o}',False)
    pg.goto(B);pg.wait_for_timeout(400);mode=sys.argv[1]
    if mode=='play':
        a,z,st=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 1;n=0;texts=set()
        for lv in range(a,z+1,st):
            ev("n=>GAME.go(n)",lv-1);fits(f'level {lv}');an=A();sz=ev("GAME.size");way=n%3;n+=1
            if way==0:                                   # square first, then number
                for i in empty():sq(i,8 if i%4==0 else 0);num(an[i])
            elif way==1:                                 # number first, then its squares
                for d in range(1,sz+1):
                    e=[i for i in empty() if an[i]==d]
                    if e:
                        num(d)
                        for i in e:sq(i)
            else:                                        # nothing but Hint
                for _ in range(len(empty())):
                    tap('#hint');t=ev("[GAME.tip.i,GAME.tip.d,GAME.tip.why]")
                    if an[t[0]]!=t[1]:ok(f'level {lv} hint is true',False)
                    if t[2] not in texts:texts.add(t[2]);print('  hint:',msg());pg.screenshot(path=f'{OUT}/hint{t[2]}.png')
                    fits(f'level {lv} hint');tap('#hint')
            try:pg.wait_for_selector('#sheet h2:has-text("Well done")',timeout=4000)
            except Exception:ok(f'level {lv} finishes',False);break
            if ev("GAME.S.n")!=lv:ok(f'level {lv} is counted',False)
            if n<4:pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/win{n}.png')
            tap('#sheet .big');pg.wait_for_timeout(30)
            if ev("GAME.S.n")!=lv or not empty():ok(f'Next after level {lv}',False)
        ok(f'{n} levels between {a} and {z} played to the end',True)
    else:
        ok('opens on level 1 with pictures',pg.inner_text('#title')=='Level 1' and pg.locator('.c svg.p').count()>0 and pg.locator('#notes').is_hidden())
        for lv in(1,40,150):                             # a wrong entry, undo, hint, reload on each size
            ev("n=>GAME.go(n)",lv-1);an=A();sz=ev("GAME.size");e=empty();s0=S();given=next(i for i,d in enumerate(V()) if d)
            sq(e[0]);num(an[e[0]]%sz+1);pg.wait_for_timeout(100);t=msg();fits(f'wrong {lv}');pg.screenshot(path=f'{OUT}/wrong{lv}.png');ok(f'{lv}: a wrong one is shown and does not stay ({t})',pg.locator('.no').count()==1 and S()==s0 and bool(t))
            pg.wait_for_timeout(1600);ok(f'{lv}: then it fades away',pg.locator('.no').count()==0 and S()==s0)
            num(an[e[0]]);v1=V();ok(f'{lv}: the right one stays',v1[e[0]]==an[e[0]])
            r=S();pg.reload();pg.wait_for_timeout(250);ok(f'{lv}: reload keeps everything',S()==r)
            tap('#undo');ok(f'{lv}: undo still works after a reload',V()==json.loads(s0)['g']['v'] and pg.locator('#undo').is_disabled())
            num(an[given]) if ev("d=>GAME.S.g.v.filter(x=>x===d).length<GAME.size",an[given]) else None
            sq(given);ok(f'{lv}: given squares never change',V()==json.loads(s0)['g']['v'])
            pg.tap('#title');pg.wait_for_timeout(50);pg.tap('text=Start this level again');ok(f'{lv}: start again',pg.inner_text('#title')==f'Level {lv}' and len(empty())==len(e))
        an=A();e=empty();tap('#notes');sq(e[0]);d=an[e[0]];num(d);num(d%9+1);ok('notes are small marks, not entries',V()[e[0]]==0 and pg.locator('.c u s:not(:empty)').count()==2);pg.screenshot(path=OUT+'/notes.png')
        r=S();pg.reload();pg.wait_for_timeout(250);ok('notes are kept',S()==r and pg.locator('.c u').count()==1);tap('#undo');ok('undo takes back a note',pg.locator('.c u s:not(:empty)').count()==1)
        pg.tap('#title');pg.tap('#sShow');pg.tap('text=Done');an=A();e=empty();w=an[e[0]]%9+1;sq(e[0]);num(w);ok('Show mistakes off: it stays for now',V()[e[0]]==w);sq(e[0]);num(w);ok('the same number again clears it',V()[e[0]]==0)
        num(w);
        for i in e[1:]:sq(i);num(an[i])
        fits('full board');ok(f'a full board with a mistake is no dead end ({msg()})',pg.locator('#veil').is_hidden());tap('#hint');fits('wrong hint');h=msg();tap('#hint');ok(f'hint clears it ({h})',V()[e[0]]==0);tap('#hint');tap('#hint')
        pg.wait_for_selector('#sheet h2:has-text("Well done")',timeout=4000);ok('and then the level is finished',ev("GAME.S.n")==150);pg.reload();pg.wait_for_timeout(250);ok('closing on the last sheet opens the next level',pg.inner_text('#title')=='Level 151')
        an=A();e=empty();sq(e[0]);num(an[e[0]]%9+1);pg.tap('#title');pg.tap('#sShow');pg.tap('text=Done');ok('turning Show mistakes on clears wrong ones',V()[e[0]]==0);tap('#undo');ok('undo never brings one back',V()[e[0]]==0)
        ev("GAME.go(24)");pg.tap('#title');pg.tap('#sPics');pg.tap('text=Done');ok('pictures can be used on 6x6',pg.locator('.c svg.p').count()>0);pg.screenshot(path=OUT+'/six.png');ev("GAME.go(2)");pg.tap('#title');pg.tap('#sPics');pg.wait_for_timeout(80);pg.tap('text=Done');ok('and numbers on 4x4',pg.locator('.c svg.p').count()==0);pg.screenshot(path=OUT+'/four.png')
        pg.tap('#title');pg.tap('text=Start over from level 1');pg.screenshot(path=OUT+'/sure.png');pg.tap('text=Keep my level');ok('start over asks first',ev("GAME.S.n")==2);pg.tap('#title');pg.tap('text=Start over from level 1');pg.tap('text=Yes, start over');ok('start over',ev("GAME.S.n")==0)
        ev("GAME.go(100)");good=json.loads(S());g=good['g'];ch=lambda **k:json.dumps({**good,'g':{**g,**k}})
        for n,x,keep in[('not JSON','{oops',0),('null','null',0),('a list','[1,2]',0),('bad n','{"n":"x","g":5}',0),('no board',json.dumps({'n':100}),100),('short board',ch(v=g['v'][:-1]),100),('odd values',ch(v=['a']*81),100),('given changed',ch(v=[0]*81),100),('bad answers',ch(q='1'*81),100),('bad notes',ch(m=[9999]*81),100),('bad picture set',ch(p=77),100),('bad undo list',json.dumps({**good,'h':['zz',4,None]}),100),('huge n',json.dumps({'n':1e300}),0)]:
            ev("x=>localStorage.setItem('sudoku-1',x)",x);pg.reload();pg.wait_for_timeout(120);v=ev("[GAME.S.n,GAME.sound(GAME.S.g),GAME.S.h.length]");ok(f'damaged save: {n}',v==[keep,True,0])
        t=ev("""()=>{const u=s=>Sud.shape(s).units,L=[];let bad=0;for(let n=240;n<900;n++){const q=GAME.level(n),v=[...q].map(c=>c>'9'?0:+c),a=[...q].map(c=>c>'9'?c.charCodeAt(0)-96:+c);if(!u(9).every(k=>new Set(k.c.map(i=>a[i])).size===9)){bad++;continue}
          while(v.includes(0)){const h=Sud.step(v,9);if(!h||h.d!==a[h.i]){bad++;break}v[h.i]=h.d}L.push(q)}return[bad,new Set(L).size]}""");ok(f'levels 241 to 900 can all be solved and differ ({t})',t==[0,660])
        for w,h in((384,750),(360,600),(412,860),(360,640),(800,600)):
            pg.set_viewport_size({'width':w,'height':h})
            for lv in(1,41,150):
                ev("n=>GAME.go(n)",lv-1);pg.wait_for_timeout(120);fits(f'{w}x{h} level {lv}');print(f'  {w}x{h} level {lv}: square {ev("GAME.cell")}px, number button',ev("(()=>{const r=document.querySelector('#pad button').getBoundingClientRect();return[Math.round(r.width),Math.round(r.height)]})()"))
            pg.tap('#title');r=ev("(()=>{const r=document.querySelector('#sheet').getBoundingClientRect();return[r.top,r.bottom]})()");ok(f'{w}x{h} settings fit {r}',r[0]>=0 and r[1]<=h);pg.tap('text=Done')
        # every kind of message, longest names, narrowest phone
        pg.set_viewport_size({'width':360,'height':600});ev("GAME.go(3)");wide=0
        for t in['In this column, 4 can only go here.','The only place for the watermelon.','This column just needs the watermelon.','Tap an empty square, then a picture.','Every row needs one of each.','This column already has a watermelon.','Not this one. Tap Hint to clear it.','These two are 3 and 5, so 7 goes here.','Nearly. Hint shows what to change.','Notes: small numbers to remember.']:
            ev("t=>{document.querySelector('#msg span').textContent=t}",t);q=ev("document.querySelector('#msg span').getBoundingClientRect().width");print('  ',round(q),t);wide=max(wide,q)
        ok('every message fits on one line at 360',wide<=356)
    ok('no page errors '+str(er),not er);print('failed:',bad);b.close();sys.exit(1 if bad else 0)
