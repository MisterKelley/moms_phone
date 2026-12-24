"""Plays Solitaire by following hints, then taps at random. Usage: solitaire_test.py <deal 0-399> [slow]
"slow" keeps the animations on. Needs Playwright and Chrome."""
from playwright.sync_api import sync_playwright
import sys,os,tempfile
OUT=tempfile.gettempdir()
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);pg=b.new_page(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,reduced_motion='reduce' if len(sys.argv)<3 else 'no-preference')
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    pg.goto(B+'solitaire/index.html');pg.wait_for_timeout(500);pg.screenshot(path=OUT+'/solitaire-s1.png')
    # play with real taps, following Hint
    def play(maxn=350):
        n=0;fin=0
        for n in range(maxn):
            if pg.evaluate("!document.getElementById('veil').hidden"):return n,pg.inner_text('#sheet h2')
            if pg.is_visible('#fin'):pg.click('#fin');pg.wait_for_selector('#veil:not([hidden])',timeout=30000);continue
            if len(sys.argv)>2:pg.wait_for_timeout(330)
            pg.click('#hint')
            if len(sys.argv)>2:pg.wait_for_timeout(40)
            q=pg.evaluate("""()=>{if(!document.getElementById('veil').hidden)return null;const h=[...document.querySelectorAll('.hint')];if(!h.length)return null;const g=GAME.S.g;
              const cs=h.filter(e=>e.dataset.c).map(e=>+e.dataset.c);const s=h.find(e=>e.dataset.slot==='s');if(s||cs.length===1&&g.s.includes(cs[0])&&h.length===1){const r=(s||h[0]).getBoundingClientRect();return [r.x+20,r.y+20]}
              const src=cs[0]!==undefined&&(cs.find(c=>g.w.at(-1)===c)??null);
              // the run is the glowing cards that are not the target: drag it to be exact
              const tgt=h.map(e=>e.dataset.slot).find(x=>x);let run,to;
              const R=e=>{const r=e.getBoundingClientRect();return [r.x+12,r.y+10]};const E=c=>document.querySelector('.card[data-c="'+c+'"]');
              const col=c=>g.t.findIndex(t=>t.includes(c));
              if(tgt){run=src??cs.sort((a,b)=>b%13-a%13)[0];to=document.querySelector('.slot[data-slot="'+tgt+'"]')}
              else{const inF=cs.find(c=>g.f[c/13|0]-1===c%13);if(inF!==undefined){to=E(inF);run=cs.find(c=>c!==inF)}
                else if(src!=null){run=src;to=E(cs.find(c=>c!==src))}
                else{const hi=cs.sort((a,b)=>b%13-a%13);to=E(hi[0]);run=hi[1]}}
              return [...R(E(run)),...R(to)]}""")
            if q is None:continue
            if len(q)==2:pg.mouse.click(*q)
            else:pg.mouse.move(q[0],q[1]);pg.mouse.down();pg.mouse.move((q[0]+q[2])/2,(q[1]+q[3])/2);pg.mouse.move(q[2],q[3]);pg.mouse.up()
        return n,'gave up'
    pg.evaluate("n=>{const s=GAME.S;s.n=n;s.g=Eng.deal(DEALS[n]);GAME.draw()}",int(sys.argv[1]))
    for i in range(1 if len(sys.argv)>2 else 3):
        print('hint play',play())
        if i==0:pg.wait_for_timeout(500);pg.screenshot(path=OUT+'/solitaire-s3.png')
        
        if pg.is_visible('#sheet .big'):pg.click('#sheet .big')
        pg.wait_for_timeout(100)
    # tapping at random: no crash, always 52 cards, everything on the board
    st=0
    for i in range(500):
        if pg.evaluate("!document.getElementById('veil').hidden"):
            st+=1;pg.click('#sheet .big')
        pg.evaluate("""()=>{const c=[...document.querySelectorAll('.card:not(.down)')],g=GAME.S.g;const all=[...document.querySelectorAll('.card')];const top=g.s.at(-1);const e=Math.random()<.4&&top!==undefined?document.querySelector('.card[data-c="'+top+'"]'):c[Math.floor(Math.random()*c.length)]||document.querySelector('.slot[data-slot=s]');
          const r=e.getBoundingClientRect(),o={bubbles:true,isPrimary:true,clientX:r.x+5,clientY:r.y+5,pointerId:1};e.dispatchEvent(new PointerEvent('pointerdown',o));e.dispatchEvent(new PointerEvent('pointerup',o))}""")
        if i==120:pg.wait_for_timeout(400);pg.screenshot(path=OUT+'/solitaire-s2.png')
        if i%20==0:
            bad=pg.evaluate("""()=>{const g=GAME.S.g,a=[...g.t.flat(),...g.s,...g.w];const n=a.length+g.f.reduce((x,y)=>x+y);const B=document.getElementById('board').getBoundingClientRect();const out=[...document.querySelectorAll('.card')].filter(e=>e.y+e.offsetHeight>B.height+1||e.x+e.offsetWidth>B.width+1).length;return n!==52||new Set(a).size!==a.length||out?[n,out]:0}""")
            if bad:print('BAD',i,bad)
    print('random play ok, stuck sheets',st)
    if pg.evaluate("!document.getElementById('veil').hidden"):pg.click('#sheet .big')
    a=pg.evaluate("JSON.stringify(GAME.S.g)");pg.reload();pg.wait_for_timeout(300);print('reload keeps',a==pg.evaluate("JSON.stringify(GAME.S.g)"))
    t=pg.evaluate("()=>{const r=[];for(let i=0;i<40;i++){const g=Eng.deal(9000+i);const a=performance.now();const n=Eng.reshuffle(g);r.push([performance.now()-a,!!Eng.solve(n,6000)])}return [Math.max(...r.map(x=>x[0])),r.filter(x=>x[1]).length]}");print('shuffle: slowest ms, winnable of 40',t)
    # longest possible pile fits
    pg.evaluate("()=>{const g=GAME.S.g;g.f=[0,0,0,0];g.w=[];const u=[];for(let r=12;r>=0;r--)u.push(r+(r%2?0:13));const rest=[...Array(52).keys()].filter(c=>!u.includes(c));g.t=[[...rest.splice(0,6),...u],[],[],[],[],[],[]];g.d=[6,0,0,0,0,0,0];g.s=rest;GAME.draw()}");pg.wait_for_timeout(300);pg.screenshot(path=OUT+'/solitaire-s4.png')
    print('errors',errs);b.close()
