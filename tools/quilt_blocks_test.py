"""Plays Quilt Blocks with real touches. Usage: quilt_blocks_test.py rules | sizes | <first level> <last level> [small]   Needs Playwright and Chrome."""
import os,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/quilt-blocks/index.html';OUT=tempfile.gettempdir();bad=[];er=[]
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
def fits(pg):return pg.evaluate("""()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),t=q('#tray'),k=q('#quilt'),h=q('header'),m=q('#msg'),z=q('#tools'),out=[];
 if(k.top+14<h.bottom)out.push('quilt under header');if(k.bottom-14>t.top+2)out.push('quilt over basket');if(k.left+12<0||k.right-12>innerWidth)out.push('quilt off side');if(t.bottom>m.top+7)out.push('basket over message');
 if(z.bottom>innerHeight||document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight)out.push('page scrolls');
 const p=[...document.querySelectorAll('.pc')].filter((e,i)=>GAME.G.at[i]<0).map(e=>e.getBoundingClientRect());p.forEach((a,i)=>{if(a.left<t.left||a.right>t.right||a.top<t.top||a.bottom>t.bottom)out.push('piece outside basket');
  p.slice(i+1).forEach(b=>{if(a.left+4<b.right&&b.left+4<a.right&&a.top+4<b.bottom&&b.top+4<a.bottom)out.push('pieces touch')})});
 GAME.G.p.forEach((_,i)=>{const b=GAME.home(i).box;if(b[2]-b[0]<44||b[3]-b[1]<44)out.push('small target '+Math.round(b[2]-b[0])+'x'+Math.round(b[3]-b[1]))});
 document.querySelectorAll('button').forEach(b=>{if(b.offsetWidth&&(b.scrollWidth>b.clientWidth+1||b.scrollHeight>b.clientHeight+1))out.push('text cut: '+b.id)});return out}""")
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def page(calm=False):
        cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True,reduced_motion='reduce' if calm else 'no-preference')
        pg=cx.new_page();pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg);pg.goto(B);pg.wait_for_timeout(350)
        touch=lambda t,*q:cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':q[0],'y':q[1]}] if q else []})
        def drag(a,c,shot=None):
            touch('touchStart',*a)
            for k in range(1,6):touch('touchMove',a[0]+(c[0]-a[0])*k/5,a[1]+(c[1]-a[1])*k/5)
            if shot:pg.wait_for_timeout(250);pg.screenshot(path=OUT+shot)
            touch('touchEnd')
        def piece(i,at,shot=None):drag(pg.evaluate('i=>GAME.from(i)',i),pg.evaluate('([i,a])=>GAME.to(i,a)',[i,at]),shot)
        return pg,drag,piece
    AT="JSON.stringify(GAME.G.at)";WAY="Quilt.finish(GAME.G)[0]"
    if sys.argv[1]=='sizes':
        pg,drag,piece=page(True)
        for w,h in((384,750),(360,600),(412,860)):
            pg.set_viewport_size({'width':w,'height':h});n=0;f=set()
            for v in range(0,240,3):
                pg.evaluate('n=>GAME.go(n)',v);r=fits(pg);n+=1
                for x in r:f.add(f'level {v+1}: {x}')
            ok(f'{n} levels fit {w}x{h} {sorted(f)[:6]}',not f);print('  smallest square',pg.evaluate("()=>{let m=99;for(let n=0;n<240;n+=3){GAME.go(n);m=Math.min(m,GAME.C)}return m}"),'px')
            for q,s in((None,'win'),('#title','set')):
                if q:pg.click(q)
                else:
                    pg.evaluate("()=>{GAME.go(2)}");wy=pg.evaluate(WAY)
                    for i,a in enumerate(wy):piece(i,a)
                    pg.wait_for_selector('#sheet h2:has-text("Lovely")',timeout=5000)
                s2=pg.evaluate("(()=>{const r=document.querySelector('#sheet').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()");ok(f'{s} sheet fits {w}x{h}',s2)
                pg.screenshot(path=f'{OUT}/qb-{s}-{h}.png');pg.click('#sheet .big')
    elif sys.argv[1]=='rules':
        pg,drag,piece=page();ok('first words',pg.inner_text('#msg')=='Slide each piece onto the quilt.')
        way=pg.evaluate(WAY);start=pg.evaluate(AT)
        piece(0,way[0],'/qb-drag.png');ok('dragging places a piece',pg.evaluate('GAME.G.at[0]')==way[0]);one=pg.evaluate(AT)
        piece(1,way[0]);ok('a piece in the way does no harm',pg.evaluate(AT)==one and 'does not fit' in pg.inner_text('#msg'))
        a=pg.evaluate('GAME.from(1)');drag(a,(a[0]+30,a[1]+40));ok('dropping in the basket does nothing',pg.evaluate(AT)==one)
        a=pg.evaluate('GAME.from(0)');drag(a,(200,560));ok('dragging off puts it back in the basket',pg.evaluate('GAME.G.at[0]')==-1);ok('its place in the basket is the same',pg.evaluate(AT)==start)
        pg.click('#undo');ok('undo puts it on again',pg.evaluate(AT)==one);pg.click('#undo');ok('undo again takes it off',pg.evaluate(AT)==start);ok('undo rests at the start',pg.is_disabled('#undo'))
        # tap a piece, then a square
        pg.evaluate('GAME.go(60)');way=pg.evaluate(WAY);pg.touchscreen.tap(*pg.evaluate('GAME.from(2)'));ok('a tap picks a piece up',pg.locator('.pc.pick').count()==1);pg.wait_for_timeout(250);pg.screenshot(path=OUT+'/qb-pick.png')
        sq=pg.evaluate("a=>Quilt.cover(GAME.G,2,a)[0]",way[2]);pg.touchscreen.tap(*pg.evaluate('c=>GAME.square(c)',sq));ok('then a tap places it over that square',pg.evaluate("c=>{const a=GAME.G.at[2];return a>=0&&Quilt.cover(GAME.G,2,a).includes(c)}",sq))
        q=pg.evaluate(AT);pg.touchscreen.tap(*pg.evaluate('GAME.from(2)'));pg.touchscreen.tap(192,560);
        r=pg.evaluate(AT);ok('tap a placed piece, then the basket, takes it back or picks another',r!=q or pg.locator('.pc.pick').count()==1)
        # every place can be reached by tapping
        n=pg.evaluate("""()=>{let miss=0,all=0;const T=document.querySelector('#table');for(const n of[5,60,130]){GAME.go(n);const g=GAME.G;for(let i=0;i<g.p.length;i++)for(let at=0;at<g.w*g.h;at++){if(!Quilt.fits(g,i,at))continue;all++;let hit=false;
          for(const c of Quilt.cover(g,i,at)){const [ax,ay]=GAME.from(i),[bx,by]=GAME.square(c);for(const [x,y] of[[ax,ay],[bx,by]])for(const t of['pointerdown','pointerup'])T.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:y,isPrimary:true,pointerId:1,pointerType:'touch'}));hit=hit||g.at[i]===at;document.querySelector('#undo').click()}if(!hit)miss++}}return[miss,all]}""");ok(f'tapping can reach every place ({n[1]} tried, {n[0]} missed)',n[0]==0)
        # hint
        pg.evaluate('GAME.go(75)');pg.click('#hint');ok('hint glows and moves nothing',pg.locator('.pc.pick').count()==1 and pg.is_visible('#spot') and pg.evaluate('GAME.G.at.every(a=>a<0)'));pg.wait_for_timeout(250);pg.screenshot(path=OUT+'/qb-hint.png')
        c=0
        while pg.evaluate("GAME.S.n")==75 and c<30:pg.click('#hint');c+=1
        ok(f'hints alone finish the quilt ({c+1} presses)',pg.evaluate("GAME.S.n")==76);pg.wait_for_timeout(1000);pg.screenshot(path=OUT+'/qb-sew.png');pg.wait_for_timeout(1000);pg.screenshot(path=OUT+'/qb-done.png');pg.wait_for_selector('#sheet h2:has-text("Lovely")',timeout=5000);pg.wait_for_timeout(300);pg.screenshot(path=OUT+'/qb-win.png');pg.click('text=Next quilt')
        # a hint is never false: put a piece where the quilt cannot be finished
        w=pg.evaluate("""()=>{GAME.go(80);const g=GAME.G;for(let i=0;i<g.p.length;i++)for(let at=0;at<g.w*g.h;at++)if(Quilt.fits(g,i,at)){const a=g.at.map((v,j)=>j===i?at:v);if(!Quilt.finish(g,a).length)return[i,at]}}""");piece(*w);pg.click('#hint');ok('a wrong piece: hint offers to take it back',pg.is_visible('text=Shall I take it back'));pg.wait_for_timeout(300);pg.screenshot(path=OUT+'/qb-almost.png')
        pg.click('text=keep trying');ok('and leaves it if she likes',pg.evaluate(f'GAME.G.at[{w[0]}]')==w[1]);pg.click('#hint');pg.click('text=Yes, please');ok('or takes it back',pg.evaluate(f'GAME.G.at[{w[0]}]')==-1)
        # save, close, open
        way=pg.evaluate(WAY);piece(0,way[0]);piece(3,way[3]);s=pg.evaluate("JSON.stringify(GAME.S)");pg.reload();pg.wait_for_timeout(300);ok('reload keeps everything',s==pg.evaluate("JSON.stringify(GAME.S)"));pg.click('#undo');ok('undo still works after closing',pg.evaluate('GAME.G.at[3]')==-1)
        pg.click('#clear');ok('take all off',pg.evaluate('GAME.G.at.every(a=>a<0)'));pg.click('#undo');ok('and undo that',pg.evaluate('GAME.G.at[0]')==way[0])
        pg.click('#title');pg.click('#sSound');pg.click('text=Done');ok('sound off is saved',pg.evaluate("JSON.parse(localStorage.getItem('quilt-blocks-1')).sound")==False)
        pg.click('#title');pg.click('text=Start over from');pg.click('text=No, keep');ok('start over asks first',pg.evaluate('GAME.S.n')==80);pg.click('#title');pg.click('text=Start this level');ok('start the level again',pg.evaluate('GAME.S.n==80&&GAME.G.at.every(a=>a<0)'))
        # damaged saves
        good=pg.evaluate("localStorage.getItem('quilt-blocks-1')");res=[]
        for x in["'{oops'","'null'","'[]'","'7'","J({n:-3})","J({n:'9',g:{}})","J({...G,g:null})","J({...G,g:{...G.g,p:'x'}})","J({...G,g:{...G.g,m:G.g.m.replace('1','0')}})","J({...G,g:{...G.g,at:G.g.at.map(()=>0)}})","J({...G,g:{...G.g,at:[99]}})","J({...G,g:{...G.g,f:[77]}})","J({...G,g:{...G.g,p:G.g.p.map(()=>[[0,0]])}})","J({...G,g:{...G.g,p:[null]}})","J({...G,g:{...G.g,w:1e9}})","J({...G,hist:[[1],null,'q',7]})","J({...G,hist:{}})"]:
            pg.evaluate("([x,s])=>{const G=JSON.parse(s),J=JSON.stringify;localStorage.setItem('quilt-blocks-1',new Function('G','J','return '+x)(G,J))}",[x,good]);pg.reload();pg.wait_for_timeout(80)
            if not pg.evaluate("GAME.G&&Quilt.finish(GAME.G).length>0&&document.querySelectorAll('.pc').length===GAME.G.p.length&&(GAME.S.n===80||GAME.S.n===0)"):res.append(x)
        ok(f'damaged saves start cleanly {res}',not res)
        pg.click('#title');pg.click('text=Start over from');pg.click('text=Yes, start');ok('start over',pg.evaluate('GAME.S.n')==0)
        # closing while the quilt is being stitched
        for i,a in enumerate(pg.evaluate(WAY)):piece(i,a)
        pg.wait_for_timeout(500);pg.reload();pg.wait_for_timeout(300);ok('closing during the reward keeps the win',pg.evaluate('GAME.S.n')==1 and pg.inner_text('#title')=='Level 2')
        # every level and what comes after, both in the page and by eye of the solver
        r=pg.evaluate("()=>{let bad=0,f=0;for(let n=0;n<800;n++){const g=GAME.level(n),t=performance.now(),w=Quilt.finish(g);f=Math.max(f,performance.now()-t);if(!w.length||new Set(g.f).size!==g.p.length||g.f.some(x=>x===undefined))bad++}return[bad,QUILTS.length,f]}");ok(f'{r[1]} levels, and what follows up to 800, can all be finished (slowest {r[2]:.1f} ms)',r[0]==0)
        # hint speed when many pieces are wrong
        r=pg.evaluate("""()=>{let worst=0,slow=0,k=0;for(let n=100;n<240;n++)for(let z=0;z<4;z++){const g=GAME.level(n);for(let i=0;i<g.p.length;i++)for(let q=0;q<40;q++){const a=Math.floor(Math.random()*g.w*g.h);if(Quilt.fits(g,i,a)){g.at[i]=a;break}}
          const t=performance.now(),f=Quilt.finish(g);if(!f.length){const w=Quilt.wrong(g);k=Math.max(k,w.length);g.at=g.at.map((a,i)=>w.includes(i)?-1:a);if(!Quilt.finish(g).length)worst=1}slow=Math.max(slow,performance.now()-t)}return[worst,slow,k]}""");ok(f'taking back always leads on (up to {r[2]} pieces, slowest {r[1]:.0f} ms)',r[0]==0 and r[1]<50)
    else:
        A,Z=int(sys.argv[1]),int(sys.argv[2]);pg,drag,piece=page(True);pg.set_viewport_size({'width':360,'height':600} if len(sys.argv)>3 else {'width':384,'height':750});pg.wait_for_timeout(200);pg.evaluate('n=>GAME.go(n)',A)
        for n in range(A,Z+1):
            way=pg.evaluate(WAY);N=len(way);order=[(i*5+n)%N if N%5 else (i*3+n)%N if N%3 else i for i in range(N)]
            for j,i in enumerate(order):
                piece(i,way[i])
                if j<N-1 and pg.evaluate('i=>GAME.G.at[i]',i)!=way[i]:ok(f'level {n+1} piece {i}',False)
            pg.wait_for_selector('#sheet h2:has-text("Lovely")',timeout=5000)
            if pg.evaluate('GAME.S.n')!=n+1:ok(f'level {n+1} counted',False)
            pg.click('text=Next quilt')
        ok(f'levels {A+1} to {Z+1} played to the end',pg.evaluate('GAME.S.n')==Z+1)
    ok(f'no page errors {er[:3]}',not er);print('failed:',bad);b.close()
sys.exit(1 if bad else 0)
