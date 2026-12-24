"""Plays Memory Match with real touches, and checks its levels and verses. Usage: memory_test.py [rules | play <first level> <last level> [step]]
   Levels count from 1. Needs Playwright and Chrome. Verses are compared with a full King James text when one is at $KJV (JSON) or /root/kjv/en_kjv.json."""
import json,os,re,sys,tempfile
from playwright.sync_api import sync_playwright
G=os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games/memory'));B='file://'+G+'/index.html';OUT=tempfile.gettempdir()+'/memory';os.makedirs(OUT,exist_ok=True)
mode=sys.argv[1] if len(sys.argv)>1 else 'rules';bad=[];SIZES=((360,600),(384,750),(412,860))
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
def verses():
    f=os.environ.get('KJV','/root/kjv/en_kjv.json')
    if not os.path.exists(f):return print('SKIP verses: no King James text here')
    K={b['name'].lower():b['chapters'] for b in json.load(open(f,encoding='utf-8-sig'))};wrong=[];n=0
    tidy=lambda s:re.sub(r'\s+([,.;:?!])',r'\1',re.sub(r'\s+',' ',re.sub(r'[{}]','',s))).strip()
    for l in open(G+'/levels.js',encoding='utf-8'):
        if not re.match(r"\['.* \d+:\d+'",l):continue
        q=re.findall(r"'([^']*)'",l);b,c,v=re.match(r'(.*) (\d+):(\d+)',q[0]).groups();n+=1
        if len(q)!=4 or ' '.join(q[1:]) not in tidy(K[{'psalm':'psalms'}.get(b.lower(),b.lower())][int(c)-1][int(v)-1]):wrong.append(q[0])
    ok(f'{n} verses match the King James text {wrong}',n==40 and not wrong)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True);cx.route('**/photos/list.js',lambda r:r.fulfill(body='',content_type='text/javascript'))  # only the app has this one
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg);J=pg.evaluate
    def tap(sel):
        q=J("s=>{const r=(typeof s==='number'?document.querySelectorAll('.card')[s]:document.querySelector(s)).getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]}",sel)
        cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':q[0],'y':q[1]}]});cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    st=lambda:J('GAME.S');up=lambda:J("[...document.querySelectorAll('.card.up')].map(e=>+e.dataset.i)");msg=lambda:pg.inner_text('#msg');wait=pg.wait_for_timeout;shot=lambda n:pg.screenshot(path=f'{OUT}/{n}.png')
    groups=lambda g:{x:[i for i,q in enumerate(g['p']) if q==x and i not in g['f']] for x in dict.fromkeys(g['p'])}
    FITS="""()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),h=q('header').bottom,m=q('#msg').top,c=[...document.querySelectorAll('.card')].map(e=>{const s=e.style,b=q('#board');return[parseFloat(s.left)+b.left,parseFloat(s.top)+b.top,parseFloat(s.width),parseFloat(s.height)]});
      return[Math.min(...c.flatMap(r=>[r[2],r[3]])),c.every(r=>r[0]>=0&&r[0]+r[2]<=innerWidth&&r[1]>=h&&r[1]+r[3]<=m)&&q('#tools').bottom<=innerHeight&&document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight
      &&c.every((a,i)=>c.every((b,j)=>i>=j||a[0]+a[2]<=b[0]+.1||b[0]+b[2]<=a[0]+.1||a[1]+a[3]<=b[1]+.1||b[1]+b[3]<=a[1]+.1))]}"""
    pg.goto(B);wait(400)
    if mode=='rules':
        verses()
        q=J("""()=>{const bad=[],sizes=[],names=Object.keys(PICS);for(const k in SETS)for(const x of SETS[k].pics)if(!PICS[x])bad.push(k+' '+x);
          for(let n=0;n<1000;n++){const v=level(n);if(!v.rows||v.rows.reduce((a,b)=>a+b)!==v.k*v.sets||Math.max(...v.rows)>5||v.rows.length>6)bad.push('level '+n);if(n<130)sizes.push(v.k*v.sets);
           for(let t=0;t<3;t++){const g=deal(n),c={};g.p.forEach(p=>c[p]=(c[p]||0)+1);if(g.p.length!==v.k*v.sets||Object.values(c).some(x=>x!==v.k)||Object.keys(c).length!==v.sets||g.f.length||g.u.length)bad.push('deal '+n)}}
          return{bad,sizes,names:names.length,titles:new Set(names.map(n=>PICS[n][0])).size,three:Array.from({length:130},(_,i)=>level(i).k).filter(k=>k>2).length}}""")
        print('cards on levels 1 to 130:',q['sizes']);print('pictures',q['names'],'; levels with three of a kind',q['three']);ok(f"1000 levels can all be finished {q['bad'][:3]}",not q['bad'] and q['names']==q['titles'])
        ok('level 1 opens with a look',J('GAME.looking') and len(up())==6 and 'look' in msg());shot('start');wait(3300);ok('then the cards turn over',not up() and 'match' in msg())
        g=st()['g'];s=list(groups(g).values());a,c=s[0][0],s[1][0]
        tap(a);ok('one tap turns one card',up()==[a]);tap(a);ok('the same card again changes nothing',up()==[a] and st()['g']['u']==[a])
        pg.reload();wait(300);x=st()['g'];ok('reload keeps the open card and the layout',up()==[a] and x['p']==g['p'] and not J('GAME.looking'))
        tap(c);wait(1000);ok('two that differ are still up after a second',sorted(up())==sorted([a,c]));wait(600);ok('then they turn back, nothing lost',not up() and not st()['g']['f'])
        tap(a);tap(c);wait(150);d=s[2][0];tap(d);wait(50);ok('tapping another card moves on at once',up()==[d]);wait(1500);ok('and that card stays up',up()==[d])
        tap(a);pg.reload();wait(200);ok('reload with two up shows them',len(up())==2);wait(1500);ok('and turns them back',not up())
        tap(s[0][0]);tap(s[0][1]);wait(300);ok('a pair stays up',sorted(st()['g']['f'])==sorted(s[0]) and 'pair' in msg())
        tap(s[0][0]);ok('tapping a found card is harmless',sorted(up())==sorted(s[0]) and not st()['g']['u'])
        tap(c);tap('#peek');wait(1500);ok('Peek shows every card',len(up())==6);shot('peek');wait(900);ok('for two seconds, and keeps the open card',sorted(up())==sorted(s[0]+[c]))
        tap('#peek');wait(200);tap(d);wait(50);ok('a tap during Peek works right away',not J('GAME.looking') and st()['g']['u']==[c,d]);wait(1500)
        for _ in range(3):tap('#peek');wait(60)
        wait(2300);ok('Peek again and again is fine',sorted(up())==sorted(s[0]));pg.reload();wait(300);ok('reload keeps the found pair',sorted(up())==sorted(s[0]) and st()['g']['p']==g['p'])
        for q2 in s[1:]:tap(q2[0]);tap(q2[1])
        wait(300);pg.reload();pg.wait_for_selector('#sheet h2:has-text("Well done")',timeout=4000);ok('closing right after the last pair still gives the win',st()['n']==1);wait(900);shot('win')
        pg.reload();wait(300);ok('reopening after a win is on level 2',pg.inner_text('#title')=='Level 2' and pg.locator('#veil').is_hidden())
        tap('#title');wait(100);shot('settings');ok('Done comes first',pg.locator('#sheet .big').first.inner_text()=='Done');tap('#sSound');ok('sounds switch off',st()['sound'] is False)
        pg.click('text=Start this level again');ok('start again keeps the level',st()['n']==1 and not st()['g']['f']);tap('#title');pg.click('text=Start over from level 1');ok('starting over asks first',st()['n']==1);wait(200);shot('sure');pg.click('text=No, keep');ok('and can be refused',st()['n']==1)
        tap('#title');pg.click('text=Start over from level 1');pg.click('text=Yes, start over');ok('start over goes to level 1 and keeps sound off',st()['n']==0 and st()['sound'] is False and pg.inner_text('#title')=='Level 1')
        # three of a kind
        J('GAME.go(14)');wait(100);tap('#title');pg.click('text=Done');g=st()['g'];s=list(groups(g).values());ok('level 15 asks for three alike',g['k']==3 and 'three' in msg())
        tap(s[0][0]);tap(s[0][1]);ok('two of three wait for the third','One more' in msg() and not st()['g']['f']);pg.reload();wait(300);ok('reload keeps two of three',sorted(up())==sorted(s[0][:2]));wait(1500);tap(s[1][0]);wait(1700);ok('a wrong third turns them back',not up());[tap(i) for i in s[0]];ok('all three are found',sorted(st()['g']['f'])==sorted(s[0]))
        # damaged saves
        good=json.dumps(st());n0=st()['n']
        def load(t):
            # leaving the page never writes, so what is put here is what gets loaded
            J("t=>localStorage.setItem('memory-1',t)",t);pg.reload();wait(120);return st()
        ok('a good save is taken as it is',json.dumps(load(good))==good);fails=[]
        for t in ['','{','null','[]','5','"x"','{"n":-1}','{"n":"a"}','{"n":1.5}','{"n":null,"g":{}}']:
            if load(t)['n']!=0 or pg.locator('.card').count()!=6:fails.append(t)
        for k,v in [('rows',[9,9]),('rows',None),('rows',[4,'x']),('p',['rose']),('p',None),('p',['constructor']*9),('p',[None]*9),('k',4),('set','toString'),('back',99),('back','0'),('f',[0]),('f',[0,0,0]),('f','abc'),('f',[99]),('u',[0,1,2,3]),('u',[-1]),('u',s[0][:1]),('u',None)]:
            o=json.loads(good);o['g'][k]=v;r=load(json.dumps(o))
            if r['n']!=n0 or r['g']['f'] or r['g']['u'] or len(r['g']['p'])!=9:fails.append((k,v))
        ok(f'damaged saves start the level afresh {fails}',not fails)
        # longest message, every size
        w=J("""()=>{const s=document.querySelector('#msg span'),was=s.textContent,n=Object.keys(PICS).filter(k=>!/^[qb](nine|star|pin|heart|log|diamond|plate|geese|bow|rail|round|square|flower|oval|three)$/.test(k)).map(k=>PICS[k][0]).sort((a,b)=>b.length-a.length);let m=0,h=0;for(const t of [n[0]+' and '+n[1].toLowerCase()+'.','Triangle button and diamond button.','Triangle button and spool of thread.','Log cabin quilt and pinwheel quilt.','Triangle button. One more to find.',...Object.values(SETS).map(x=>x.say)]){s.textContent=t;const r=s.getBoundingClientRect();m=Math.max(m,r.width);h=Math.max(h,r.height)}s.textContent=was;return[m,h]}""")
        ok(f'messages fit on one line (widest {w[0]:.0f}, tallest {w[1]:.0f})',w[1]<38);small={}
        for W,H in SIZES:
            pg.set_viewport_size({'width':W,'height':H});low=999;f=[]
            for n in range(130):
                J('n=>GAME.go(n)',n);r=J(FITS);low=min(low,r[0])
                if not r[1]:f.append(n+1)
            small[f'{W}x{H}']=round(low);ok(f'all 130 levels fit at {W}x{H} (smallest card side {low:.0f}px) {f[:4]}',not f and low>=44)
        pg.set_viewport_size({'width':360,'height':600});J('GAME.go(115)');wait(200);pg.set_viewport_size({'width':412,'height':860});wait(200);r=J(FITS);ok('a change of size lays the cards out again',r[1] and r[0]>65)
        pg.set_viewport_size({'width':360,'height':600});tap('#title');wait(200);ok('settings fit the small screen',J("document.querySelector('#veil').scrollHeight<=innerHeight+1"));shot('settings-small')
        t=J("()=>{const t=performance.now();for(let i=0;i<20;i++)GAME.go(94+i);return(performance.now()-t)/20}");ok(f'a level is set up in {t:.0f} ms',t<50)
        # reduced motion
        c2=b.new_context(viewport={'width':384,'height':750},reduced_motion='reduce',has_touch=True,is_mobile=True);p2=c2.new_page();p2.on('pageerror',lambda e:er.append(str(e)));p2.goto(B);p2.wait_for_timeout(3400);p2.locator('.card').first.tap();ok('works with reduced motion',p2.locator('.card.up').count()==1 and p2.evaluate("getComputedStyle(document.querySelector('.card')).transitionDuration")=='0s');c2.close()
    else:
        A,Z=int(sys.argv[2]),int(sys.argv[3]);step=int(sys.argv[4]) if len(sys.argv)>4 else 1;played=0
        for L in range(A,Z+1,step):
            if st()['n']!=L-1:J('n=>GAME.go(n)',L-1)
            wait(60);g=st()['g'];s=list(groups(g).values());k=g['k']
            if len(s)>1:   # one honest mistake first
                # noted inside the page as the tap lands, because on a busy machine the cards may be back down before we can ask
                J("()=>{window.LOG=[];if(!window.LOGS){LOGS=1;document.addEventListener('click',()=>LOG.push([GAME.S.g.u.length,GAME.S.g.f.length]))}}")
                tap(s[0][0]);tap(s[1][0]);x=J('LOG')
                if x!=[[1,0],[2,0]]:ok(f'level {L} mistake {x}',False)
            for j,q in enumerate(s):
                for i in (q if j%2 else q[::-1]):tap(i)
                if len(st()['g']['f'])!=k*(j+1):ok(f'level {L} {g["p"][q[0]]}',False);break
                if j==len(s)//2 and L%10==5:wait(700);shot(f'mid-{L}')
            pg.wait_for_selector('#sheet h2:has-text("Well done")',timeout=4000)
            if st()['n']!=L:ok(f'level {L} counted',False)
            if L%30==3:wait(700);shot(f'win-{L}')
            wait(30);tap('#sheet .big');played+=1
        ok(f'played {played} levels to the end, {A} to {Z}',st()['n']>=Z-step+1)
    ok(f'no page errors {er[:3]}',not er);print('FAILED' if bad else 'ALL GOOD',bad);b.close()
sys.exit(bool(bad))
