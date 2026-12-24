"""Plays Verse Tiles with real touches. Usage: verse_tiles_test.py play | care | fit [width]   Needs Playwright and Chrome."""
import json,os,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/verse-tiles/index.html';OUT=os.path.join(tempfile.gettempdir(),'verse-tiles');os.makedirs(OUT,exist_ok=True);bad=[];K='verse-tiles-1'
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
FIT="""()=>{const R=e=>e.getBoundingClientRect(),v=R(document.querySelector('#verse')),m=R(document.querySelector('#mid')),t=[...document.querySelectorAll('.tile')].map(R),h=R(document.querySelector('header')),q=R(document.querySelector('#tools')),s=R(document.querySelector('#msg'));
 const f=parseFloat(getComputedStyle(document.querySelector('#words')).fontSize),tf=parseFloat(getComputedStyle(document.querySelector('.tile')).fontSize);
 let hit=0;t.forEach((a,i)=>t.forEach((b,j)=>{if(j>i&&a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom)hit++}));
 const w=document.querySelector('#words');
 return{ok:v.top>=h.bottom&&t.every(a=>a.top>=v.bottom+4&&a.bottom<=s.top+1&&a.left>=4&&a.right<=innerWidth-4&&a.height>=44)&&q.bottom<=innerHeight&&!hit&&w.scrollWidth<=w.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth,f,tf}}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);er=[]
    def phone(w=384,h=750,**k):
        cx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True,is_mobile=True,**k);pg=cx.new_page();pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));pg.goto(B);pg.wait_for_timeout(300);return pg
    def tapper(pg):
        cd=pg.context.new_cdp_session(pg)
        def tap(x,y):cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        return tap
    mid=lambda pg,s,i:pg.evaluate("([s,i])=>{const r=document.querySelectorAll(s)[i].getClientRects()[0];return[r.left+r.width/2,r.top+r.height/2]}",[s,i])
    G=lambda pg:pg.evaluate("GAME.S.g");shot=lambda pg,n:pg.screenshot(path=f'{OUT}/{n}.png')
    if sys.argv[1]=='play':
        pg=phone();tap=tapper(pg);shot(pg,'start');wins=0
        for lv in [0,1,2,12,21,33,46,57,69,80,98,107,130,170,206,249,250,300,420,510,760]:
            pg.evaluate("n=>GAME.go(n)",lv);pg.wait_for_timeout(120);g=G(pg);n=len(g['s']);f=pg.evaluate(FIT)
            if not f['ok']:ok(f'level {lv+1} fits {f}',False)
            for i in range(n):
                j=pg.evaluate("GAME.want()")
                if i==0:   # a wrong tile first: nothing may change
                    w=next((x for x in range(n) if pg.evaluate("j=>GAME.label(GAME.S.g,GAME.S.g.o[j]).toLowerCase()!==GAME.label(GAME.S.g,GAME.S.g.at).toLowerCase()",x)),None)
                    if w is not None:
                        a=json.dumps(G(pg));tap(*mid(pg,'.tile',w))
                        if json.dumps(G(pg))!=a or not pg.inner_text('#msg'):ok(f'level {lv+1} wrong tile harmless',False)
                tap(*mid(pg,'.tile',j))
                if sum(t>=0 for t in G(pg)['p'])!=i+1:ok(f'level {lv+1} tile {i+1} went home',False)
                if i==n//2 and lv in(0,33,98,206,249,300):pg.wait_for_timeout(500);shot(pg,f'mid-{lv+1}')
            if lv==0:pg.wait_for_timeout(700);shot(pg,'whole')
            pg.wait_for_selector('#sheet h2',timeout=5000)
            says=pg.inner_text('#sheet');good=g['t'] in says and g['r']+', KJV' in says and pg.evaluate("GAME.S.n")==lv+1
            if not good:ok(f'level {lv+1} finish shows the exact verse',False)
            wins+=good
            if lv in(0,57,249):pg.wait_for_timeout(900);shot(pg,f'win-{lv+1}')
            pg.click('text=Next verse')
        ok(f'{wins} of 21 levels played to the end by touch',wins==21);pg.click('#kbtn');shot(pg,'kept');k=pg.locator('#kept p').all_inner_texts();ok('My verses lists them newest first',len(k)==len(set(k)) and k[0].endswith(pg.evaluate("TILED[760%GAME.N][0]")) and len(k)==len(pg.evaluate("GAME.S.seen")))
    if sys.argv[1]=='care':
        pg=phone();tap=tapper(pg);ok('first message',pg.inner_text('#msg')=='Tap the word that comes next.');ok('My verses waits for the first verse',pg.is_disabled('#kbtn'))
        pg.evaluate("GAME.go(110)");pg.wait_for_timeout(100)
        for _ in range(2):tap(*mid(pg,'.tile',pg.evaluate("GAME.want()")))
        pg.wait_for_timeout(500);a=G(pg);pg.reload();pg.wait_for_timeout(400);ok('reload keeps the exact position',a==G(pg) and pg.locator('.gap.in').count()==2 and pg.locator('.tile.out').count()==2)
        tap(*mid(pg,'.gap',0));g=G(pg);ok('a placed tile goes back when touched',g['p'][0]==-1 and g['p'][1]>=0 and g['at']==0);pg.wait_for_timeout(500);ok('and is ready to use again',pg.locator('.tile.out').count()==1)
        pg.click('#hint');h=G(pg);ok('hint fills the next gap rightly',h['p'][0]>=0 and pg.evaluate("GAME.sound(GAME.S.g)") and h['at']==2);pg.wait_for_timeout(450)
        tap(*mid(pg,'.gap',3));ok('she may choose another gap',G(pg)['at']==3);pg.click('#hint');ok('and it carries on from there',G(pg)['p'][3]>=0 and G(pg)['at']==2)
        # two tiles that read the same may go either way round
        n=pg.evaluate("()=>{for(let n=0;n<500;n++){const g=GAME.make(n),l=g.s.map((_,k)=>GAME.label(g,k).toLowerCase());if(new Set(l).size<l.length)return n}}");pg.evaluate("n=>GAME.go(n)",n)
        x=pg.evaluate("()=>{const g=GAME.S.g,l=g.s.map((_,k)=>GAME.label(g,k).toLowerCase()),b=l.findIndex((q,i)=>l.indexOf(q)<i),a=l.indexOf(l[b]);g.at=a;return[a,b,g.o.indexOf(b)]}");pg.wait_for_timeout(100);tap(*mid(pg,'.tile',x[2]));ok('identical tiles are interchangeable',G(pg)['p'][x[0]]==x[2]);
        pg.reload();pg.wait_for_timeout(300);ok('and that is remembered',G(pg)['p'][x[0]]==x[2])
        while pg.evaluate("GAME.want()")>=0 and pg.evaluate("GAME.S.g.p.some(t=>t<0)"):pg.click('#hint')
        t=G(pg)['t'];pg.reload();pg.wait_for_selector('#sheet h2',timeout=4000);ok('closing just after the last tile still counts',t in pg.inner_text('#sheet') and pg.evaluate("GAME.S.n")==n+1);pg.reload();pg.wait_for_timeout(300);ok('reopening after a win starts the next level',pg.is_hidden('#veil') and pg.inner_text('#title')==f'Level {n+2}')
        # quick taps while tiles are still gliding
        pg.evaluate("GAME.go(249)");pg.wait_for_timeout(100);m=len(G(pg)['s'])
        for _ in range(m):
            j=pg.evaluate("GAME.want()");q=mid(pg,'.tile',j);tap(*q);tap(*q)
        pg.wait_for_selector('#sheet h2',timeout=5000);ok('quick double taps finish cleanly',pg.evaluate("GAME.S.n")==250 and '250 verses' in pg.inner_text('#sheet'));shot(pg,'round');pg.click('text=Next verse');pg.wait_for_timeout(500);ok('no gliding copies left behind',pg.locator('.fly').count()==0);shot(pg,'round2')
        pg.click('#title');shot(pg,'settings');ok('Done comes first',pg.locator('#sheet .big').first.inner_text()=='Done');pg.click('#sSound');ok('sound setting saved',json.loads(pg.evaluate("localStorage['verse-tiles-1']"))['sound'] is False)
        seen=pg.evaluate("GAME.S.seen.length");pg.click('text=Start over from level 1');shot(pg,'sure');pg.click('text=Keep my place');ok('start over asks first',pg.evaluate("GAME.S.n")==250);pg.click('#title');pg.click('text=Start this level again');ok('start again keeps the level',pg.evaluate("GAME.S.n")==250)
        pg.click('#title');pg.click('text=Start over from level 1');pg.click('#sheet >> text="Start over"');ok('start over goes to level 1 and keeps her verses',pg.evaluate("GAME.S.n")==0 and pg.evaluate("GAME.S.seen.length")==seen>0)
        good=pg.evaluate("GAME.S");n0=0;cases=['{','null','[]','5','{"n":-3}','{"n":"x"}','{"n":1.5}','{"n":7}','{"n":3,"g":{}}','{"n":3,"g":5,"seen":"no"}']
        for ch in [{'r':'Psalm 999:1'},{'t':'wrong words'},{'s':[[0,1]]},{'s':[[2,1],[0,1],[3,4]]},{'s':[1,2,3]},{'o':[0,0,1]},{'o':None},{'p':[9,9,9]},{'p':[1,1,1]},{'p':'abc'},{'at':50},{'at':None}]:cases.append(json.dumps({**good,'n':4,'g':{**good['g'],**ch}}))
        for c in cases:
            pg.evaluate("c=>localStorage.setItem('verse-tiles-1',c)",c);pg.reload();pg.wait_for_timeout(120);n0+=bool(pg.evaluate("GAME.sound(GAME.S.g)&&document.querySelectorAll('.tile').length>1&&Number.isInteger(GAME.S.n)&&document.querySelector('#veil').hidden"))
        ok(f'{n0} of {len(cases)} kinds of damaged saved data open to a sound level',n0==len(cases));ok('damaged board keeps her level',pg.evaluate("GAME.S.n")==4)
        ms=pg.evaluate("()=>{let m=0;for(let n=0;n<750;n+=3){const t=performance.now();GAME.go(n);m=Math.max(m,performance.now()-t)}return m}");ok(f'opening a level takes {ms:.0f} ms at most',ms<50)
        pc=phone(reduced_motion='reduce');t2=tapper(pc)
        for _ in range(3):t2(*mid(pc,'.tile',pc.evaluate("GAME.want()")))
        pc.wait_for_selector('#sheet h2',timeout=3000);ok('works with reduced motion',pc.evaluate("GAME.S.n")==1)
    if sys.argv[1]=='fit':
        for w,h in[q for q in((360,600),(384,750),(412,860)) if len(sys.argv)<3 or str(q[0])==sys.argv[2]]:
            pg=phone(w,h);r=pg.evaluate("(()=>{const f="+FIT+";let bad=[],lo=99,tl=99;for(let n=0;n<750;n++){GAME.go(n);const q=f();lo=Math.min(lo,q.f);tl=Math.min(tl,q.tf);if(!q.ok)bad.push(n+1)}return[bad,lo,tl]})()")
            ok(f'{w}x{h}: 750 levels fit; smallest verse text {r[1]}px, tile text {r[2]}px; not fitting {len(r[0])} {r[0][:25]}',not r[0] and r[1]>=19 and r[2]>=19)
            for n in(0,56,98,206,232,250+53,500+206):pg.evaluate("n=>GAME.go(n)",n);pg.wait_for_timeout(60);shot(pg,f'{w}-{n+1}')
            pg.evaluate("GAME.go(57)")
            for _ in range(5):pg.click('#hint')
            pg.wait_for_selector('#sheet h2');pg.wait_for_timeout(700);shot(pg,f'{w}-win');q=pg.evaluate("()=>{const r=document.querySelector('#sheet').getBoundingClientRect();return[r.top,innerHeight-r.bottom]}");ok(f'{w}x{h}: win sheet on screen {q}',min(q)>=0)
    ok(f'no page errors {er[:3]}',not er);print('failed:',bad);b.close();sys.exit(bool(bad))
