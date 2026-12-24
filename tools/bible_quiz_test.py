"""Plays Bible Quiz with real touches. Usage: bible_quiz_test.py play | layout | data | all   Needs Playwright and Chrome.
The words themselves are checked by check_bible_quiz.py."""
import json,os,sys,tempfile
from playwright.sync_api import sync_playwright
B='file://'+os.path.abspath(os.path.join(os.path.dirname(__file__),'../content/games'))+'/bible-quiz/index.html';OUT=tempfile.gettempdir()+'/bible-quiz';os.makedirs(OUT,exist_ok=True);bad=[];PART=sys.argv[1] if len(sys.argv)>1 else 'all'
def ok(n,c):
    if not c:bad.append(n)
    print('PASS' if c else 'FAIL',n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:m.type=='error' and er.append(m.text));cd=cx.new_cdp_session(pg)
    def tap(sel):
        q=pg.locator(sel).bounding_box();x,y=q['x']+q['width']/2,q['y']+q['height']/2
        cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    J=pg.evaluate;S=lambda:J('JSON.parse(localStorage.getItem("bible-quiz-1"))');msg=lambda:pg.inner_text('#msg');shot=lambda n:(pg.wait_for_timeout(650),pg.screenshot(path=f'{OUT}/{n}.png'))
    right=lambda:J('GAME.S.g.q[GAME.S.g.i][2]');wrong=lambda:J('(g=>g.q[g.i][1].map((_,i)=>i).filter(i=>i!==g.q[g.i][2]&&!g.out.includes(i)))(GAME.S.g)')
    pg.goto(B);pg.wait_for_timeout(500)
    if PART in('play','all'):
        shot('start');ok('starts with a kind instruction, 3 choices','Tap the answer' in msg() and pg.locator('#opts button').count()==3)
        w=wrong()[0];tap(f'[data-i="{w}"]');pg.wait_for_timeout(60);s=S();ok('a wrong choice is only dimmed',s['g']['out']==[w] and not s['g']['done'] and s['n']==0 and pg.locator('#opts button.out:disabled').count()==1 and len(msg())>8);shot('wrong')
        tap(f'[data-i="{w}"]');pg.wait_for_timeout(60);ok('a dimmed choice does nothing',S()==s)
        a=pg.inner_text('#opts');pg.reload();pg.wait_for_timeout(300);ok('reload keeps the question, the order and what was dimmed',S()==s and pg.inner_text('#opts')==a and pg.locator('#opts .out').count()==1)
        tap('#hint');pg.wait_for_timeout(60);ok('hint takes away a wrong choice, never the right one',len(S()['g']['out'])==2 and right() not in S()['g']['out'] and pg.locator('#hint').is_disabled());shot('hint')
        tap(f'[data-i="{right()}"]');pg.wait_for_timeout(60);v=pg.inner_text('#verse');ok('right answer shows the verse and Next',S()['g']['done'] and 'KJV' in v and pg.locator('#next').is_visible() and not pg.locator('#hint').is_visible());shot('right')
        s=S();pg.reload();pg.wait_for_timeout(300);ok('reload keeps the answered question open',S()==s and pg.inner_text('#verse')==v)
        pg.wait_for_timeout(1500);ok('it never moves on by itself',S()==s)
        q=pg.locator('#next').bounding_box();tap('#next')
        for _ in range(2):cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':q['x']+90,'y':q['y']+30}]});cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        pg.wait_for_timeout(60);ok('tapping Next too often is harmless',S()['g']['i']==1 and S()['g']['out']==[]);pg.wait_for_timeout(420)
        tap('#title');pg.wait_for_timeout(100);ok('settings: Done comes first',pg.locator('#sheet .big').first.inner_text()=='Done');shot('settings');tap('#sSound');pg.wait_for_timeout(60);ok('sound off is saved',S()['sound'] is False);tap('#sSound');pg.click('text=Start this round again');ok('start this round again',S()['g']['i']==0 and S()['g']['q']==s['g']['q'])
        pg.wait_for_timeout(420);wins=0
        def play(n,mistakes):
            """one whole round through the screen"""
            for i in range(5):
                g=S()['g']
                if g['i']!=i:ok(f'round {n+1} question {i+1}',False)
                if len(g['q'][i][1])!=(3 if n%132<21 else 4):ok(f'round {n+1} number of choices',False)
                if mistakes and i%2:
                    tap(f'[data-i="{wrong()[0]}"]')
                    if i==3:tap('#hint')
                tap(f'[data-i="{right()}"]');pg.wait_for_timeout(30)
                if not S()['g']['done']:ok(f'round {n+1} question {i+1} answered',False)
                tap('#next');pg.wait_for_timeout(420 if i<4 else 60)
            pg.wait_for_selector('#sheet h2:has-text("Well done")',timeout=3000)
        for n in(0,1,2):
            play(n,n==1);ok(f'round {n+1} won, saved at once',S()['n']==n+1 and S()['g']['i']==0)
            if n!=1:shot(f'win{n}')
            pg.click('text=Next round');pg.wait_for_timeout(420)
        shot('round4')
        for n in(20,21,60,104,131,132,263):
            J('n=>GAME.go(n)',n);play(n,n%2);wins+=S()['n']==n+1
            if n==60:shot('win60')
            pg.click('text=Next round');pg.wait_for_timeout(420)
            if n==21:shot('four')
        ok('rounds all along the way, past the last one too',wins==7)
        tap('#title');pg.wait_for_timeout(60);pg.click('text=Start over from round 1');pg.click('text=No, keep my place');ok('start over asks first',S()['n']==264);tap('#title');pg.wait_for_timeout(60);pg.click('text=Start over from round 1');shot('sure');pg.click('text=Yes, start over');ok('start over',S()['n']==0 and pg.inner_text('#title')=='Round 1')
        tap('#back');pg.wait_for_url('**/games/index.html');ok('Home',True);pg.goto(B)
    if PART in('data','all'):
        J('GAME.go(7)');g=S()
        def load(v):J('v=>localStorage.setItem("bible-quiz-1",v)',v);pg.reload();pg.wait_for_timeout(120);return J('GAME.S')
        def broken(f):
            x=json.loads(json.dumps(g));f(x);r=load(json.dumps(x));return r['n']==7 and len(r['g']['q'])==5 and r['g']['out']==[] and r['g']['i']==0 and pg.locator('#opts button').count()==3
        junk=['','{','null','[]','5','"x"','{"n":-1}','{"n":"7"}','{"n":1.5}','{"n":null,"g":{}}'];ok('damaged save starts fresh',all((lambda r:r['n']==0 and len(r['g']['q'])==5)(load(v)) for v in junk))
        def a(x):x['g']['q'][2]=None
        def c(x):x['g']['i']=5
        def d(x):x['g']['out']=[x['g']['q'][0][2]]
        def e(x):x['g']['q'][0][1]=['a',2,'c']
        def f(x):x['g']['q'].pop()
        def h(x):x['g']='no'
        def k(x):x['g']['out']=[0,0]
        def l(x):x['g']['q'][4][4]=7
        ok('a damaged round is dealt again, her round number is kept',all([broken(q) for q in(a,c,d,e,f,h,k,l)]))
        x=json.loads(json.dumps(g));x['g']['q'][0][0]='<img src=x onerror=alert(1)>';x['g']['q'][0][1][0]='<b>a</b>';load(json.dumps(x));ok('saved words are shown as words',pg.locator('#game img,#opts b').count()==0)
        r=J('''()=>{const s=new Set(),t=performance.now();let bad=0,pos=[0,0,0,0];for(let n=0;n<GAME.ROUNDS;n++){GAME.go(n);const g=GAME.S.g;for(const [q,c,a] of g.q){s.add(q);pos[a]++;if(new Set(c).size!==c.length||!c[a])bad++}}return[s.size,bad,(performance.now()-t)/GAME.ROUNDS,pos]}''');print(r);ok(f'{r[0]} different questions, {r[2]:.1f} ms a round',r[0]>=500 and r[1]==0 and r[2]<50)
    if PART in('layout','all'):
        for w,h in((384,750),(360,600),(412,860)):
            pg.set_viewport_size({'width':w,'height':h});pg.wait_for_timeout(250)
            r=J('''()=>{const out=[],low={},m=document.querySelector('#mid');for(let k=0;k<QUIZ.length;k++)for(const d of[false,true]){GAME.show(k,d);const cs=e=>parseFloat(getComputedStyle(document.querySelector(e)).fontSize),t=document.querySelector('#tools').getBoundingClientRect();
              const f={q:cs('#q'),o:cs('#opts button'),h:document.querySelector('#opts button').offsetHeight};if(d)f.v=cs('#verse');for(const i in f)low[i]=Math.min(low[i]||99,f[i]);
              const cut=[...document.querySelectorAll('#opts span,#q,#verse')].some(e=>e.scrollWidth>e.clientWidth+1&&e.clientWidth);
              if(m.scrollHeight>m.clientHeight+1||cut||t.bottom>innerHeight+1||document.documentElement.scrollWidth>innerWidth)out.push(QUIZ[k][3]+(d?' answered ':' asked ')+(m.scrollHeight-m.clientHeight))}return[out,low]}''')
            print(w,h,'smallest sizes',r[1],r[0][:20]);ok(f'{w}x{h}: every question and every verse is wholly on the screen',not r[0]);ok(f'{w}x{h}: lettering and buttons big enough',r[1]['q']>=20 and r[1]['o']>=20 and r[1]['v']>=18 and r[1]['h']>=44)
            for m in('Good try. Have another look.','Not that one. Try another.','Only one is left. Tap it.','Tap the answer you think is right.'):
                if J('m=>{const s=document.querySelector("#msg span");s.textContent=m;return s.offsetHeight>40||s.offsetWidth>innerWidth-10}',m):ok('one line: '+m,False)
        J('document.querySelector("#msg span").textContent=""')
        pg.set_viewport_size({'width':360,'height':600});L=J("QUIZ.map((r,i)=>[r[0].length+r[1].length+r[2].join('').length+0,r[4].length+r[0].length,i])")
        J('k=>GAME.show(k,false)',max(L)[2]);shot('small-ask');J('k=>GAME.show(k,true)',max(L,key=lambda x:x[1])[2]);shot('small-verse')
        pg.set_viewport_size({'width':412,'height':860});J('k=>GAME.show(k,true)',max(L,key=lambda x:x[1])[2]);shot('tall-verse')
    ok('no errors on the page '+str(er),not er);print('failed:',bad);b.close();sys.exit(bool(bad))
