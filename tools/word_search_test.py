"""Plays the word search with real touches. Usage: word_search_test.py <first verse> <last verse> [width height]
   Verses count from 0. About 13 at a time takes under a minute.   Needs Playwright and Chrome."""
import os,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/word-search/index.html';OUT=tempfile.gettempdir();A,Z=int(sys.argv[1]),int(sys.argv[2]);VW,VH=map(int,sys.argv[3:5] or (384,750));bad=[]
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':VW,'height':VH},device_scale_factor=2,has_touch=True,is_mobile=True)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg)
    touch=lambda t,*q:cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':q[0],'y':q[1]}] if q else []})
    def slide(a,c):
        touch('touchStart',*a)
        for k in range(1,6):touch('touchMove',a[0]+(c[0]-a[0])*k/5,a[1]+(c[1]-a[1])*k/5)
        touch('touchEnd')
    got=lambda:pg.evaluate("GAME.S.g?GAME.S.g.got.length:-1");W=lambda:pg.evaluate("GAME.S.g.w.map(w=>[w[0],GAME.at(w[1]),GAME.at(GAME.last(w))])")
    pg.goto(B);pg.wait_for_timeout(400);small=[]
    if A==0:
        w=W();slide(w[0][1],w[0][2]);ok('sliding finds a word',got()==1);pg.touchscreen.tap(*w[1][1]);pg.touchscreen.tap(*w[1][2]);ok('tapping both ends finds a word',got()==2)
        g=pg.evaluate("JSON.stringify(GAME.S)");pg.reload();pg.wait_for_timeout(300);ok('reload keeps the puzzle',g==pg.evaluate("JSON.stringify(GAME.S)"))
        pg.click('#hint');h=pg.locator('.glow').count();pg.click('#hint');ok('hint shows a word',h==1 and 'Slide along' in pg.inner_text('#msg'));pg.screenshot(path=OUT+'/ws-hint.png')
        # an older save, from when there were 40 verses, goes straight on to the new ones; damaged saves start fresh
        put=lambda s:(pg.evaluate("s=>{window.onpagehide=null;localStorage.setItem('words-1',s)}",s),pg.reload(),pg.wait_for_timeout(250))
        old=pg.evaluate("()=>{const s=JSON.parse(JSON.stringify(GAME.S));delete s.h;delete s.k;return s}")
        J=lambda **k:__import__('json').dumps({**old,**k})
        put(J(n=5,g={**old['g'],'v':0}));ok('older save keeps its puzzle',pg.evaluate("[GAME.S.n,GAME.S.g.l,GAME.S.g.got.length]")==[5,old['g']['l'],2])
        put(J(n=40,g=None));ok('all 40 done: verse 41 is next',pg.evaluate("GAME.S.g.v")==40)
        put(J(n=47,g=None));ok('past 40: still verse 41 next',pg.evaluate("[GAME.S.g.v,GAME.S.n]")==[40,47]);pg.reload();pg.wait_for_timeout(250);ok('and again after closing',pg.evaluate("GAME.S.g.v")==40)
        put(J(n=43));k=pg.evaluate("()=>{document.querySelector('#kbtn').click();return document.querySelectorAll('#kept p').length}");l0=pg.evaluate("[GAME.S.g.l,GAME.S.g.got.length]");ok('repeat in progress is kept',l0==[old['g']['l'],2] and k==40);pg.evaluate("GAME.go(44)");ok('then verse 41',pg.evaluate("GAME.S.g.v")==40)
        for d in('{','null','{"n":"x"}','{"n":3,"g":{"v":3}}','{"n":3,"g":{"v":999,"s":8,"l":"","w":[],"got":[]}}','{"n":3,"k":"z","h":null}'):put(d);ok('damaged save '+d[:22],pg.evaluate("GAME.S.g.l.length>=64"))
        L=pg.evaluate("HUNT.length");put(J(n=L,g=None,h=L,k=0));ok('after the last verse it starts over',pg.evaluate("GAME.S.g.v")==0)
        t=pg.evaluate("()=>{const t=performance.now();document.querySelector('#kbtn').click();document.querySelector('#kept').getBoundingClientRect();return[document.querySelectorAll('#kept p').length,performance.now()-t]}");ok(f'all {t[0]} finished verses open in {t[1]:.0f} ms',t[0]==L and t[1]<100)
        pg.wait_for_timeout(400);pg.screenshot(path=OUT+'/ws-all.png');put(J())
        n=got();slide(pg.evaluate("GAME.at(0)"),pg.evaluate("GAME.at(2*GAME.S.g.s+2)"));ok('a wrong line changes nothing',got()==n)
    for v in range(A,Z+1):
        pg.evaluate("v=>GAME.go(v)",v);pg.wait_for_timeout(60)
        q=pg.evaluate("()=>{const r=document.querySelector('#grid').getBoundingClientRect(),t=document.querySelector('#tools').getBoundingClientRect(),h=document.querySelector('#verse').getBoundingClientRect();return[r.width/GAME.S.g.s,r.top>=h.bottom&&r.bottom<=t.top&&t.bottom<=innerHeight&&document.documentElement.scrollWidth<=innerWidth]}");small.append(q[0])
        if not q[1]:ok(f'verse {v} fits',False)
        ws=W()
        for i,(w,a,c) in enumerate(ws):
            slide(a,c) if i%2 else slide(c,a)
            if i==1 and v in(4,13,37) or i==1 and pg.evaluate("document.querySelector('#verse').innerText.length>200"):pg.wait_for_timeout(600);pg.screenshot(path=f'{OUT}/ws-{v}.png')
            if got()!=i+1:ok(f'verse {v} {w}',False)
        pg.wait_for_selector('#sheet h2:has-text("Wonderful")',timeout=4000)
        if v==4:pg.wait_for_timeout(600);pg.screenshot(path=OUT+'/ws-win.png')
        pg.click('text=Next verse')
    pg.click('#kbtn');pg.screenshot(path=OUT+f'/ws-kept.png')
    t=pg.evaluate("([a,z])=>{const t=performance.now();let bad=0,slow=0;for(let n=a;n<=z;n++)for(let r=0;r<50;r++){const q=performance.now();if(!GAME.make(n))bad++;slow=Math.max(slow,performance.now()-q)}return[bad,(performance.now()-t)/50/(z-a+1),slow]}",[A,Z])
    ok(f'every puzzle can be made ({t[1]:.1f} ms each, slowest {t[2]:.0f} ms)',t[0]==0);print(f'verses {A}-{Z}: smallest letter square {min(small):.0f}px (verse {A+small.index(min(small))}), errors {er}, failed {bad}');b.close()
