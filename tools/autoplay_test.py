from playwright.sync_api import sync_playwright
from pathlib import Path
# Plays 13 boards of each game at phone size. Needs: pip install playwright, and Google Chrome.
U=(Path(__file__).resolve().parents[1]/'content/games/garden-tiles/index.html').as_uri()
OUT=Path(__file__).parent/'shots';OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    pg=b.new_page(viewport={'width':384,'height':730},device_scale_factor=2)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    # old-format save must migrate
    pg.goto(U);pg.evaluate("localStorage.setItem('garden-tiles-1',JSON.stringify({mj:{level:2,tiles:[{x:0,y:0,z:0,f:33,id:0}],tray:[],w:8,h:8},tm:null,set:{gentle:true,sound:false},v:'mj'}))");pg.reload();pg.wait_for_timeout(600)
    print('migrated:',pg.inner_text('#mjLine'));pg.screenshot(path=str(OUT/('home.png')))
    lay=lambda:pg.evaluate("(()=>{const b=document.getElementById('board').getBoundingClientRect();let m=0;const e=[...document.querySelectorAll('.t')];e.forEach(x=>{const r=x.getBoundingClientRect();m=Math.max(m,b.left-r.left-1,r.right-b.right-1,b.top-r.top,r.bottom-b.bottom)});return [e.length,e[0].offsetWidth,Math.round(m)]})()")
    step='''()=>{const s=document.getElementById('veil');if(!s.hidden){const h=s.querySelector('h2').textContent;s.querySelector('.big').click();return h}
     const h=[...document.querySelectorAll('.t.hint')];if(h.length){h[0].click();return 'tap'}
     if(document.querySelector('#mix.call')){document.getElementById('mix').click();return 'mix'}
     document.getElementById('hint').click();return 'hint'}'''
    for v,btn in (('mj','#goMj'),('tm','#goTm')):
        pg.click(btn);pg.wait_for_timeout(200);wins=0;log={};seen=set()
        for _ in range(9000):
            if wins>=13:break
            lv=pg.evaluate("JSON.parse(localStorage['garden-tiles-1'])."+v+".level")
            if lv not in seen and pg.evaluate("document.getElementById('veil').hidden"):
                seen.add(lv);pg.wait_for_timeout(120);print(v,lv,lay())
                if lv in(1,4,7,10,12,13):pg.screenshot(path=str(OUT/(f'{v}{lv}.png')))
            r=pg.evaluate(step);log[r]=log.get(r,0)+1
            if r=='Well done!':wins+=1
            pg.wait_for_timeout(25)
        print(v,'wins',wins,log)
        if pg.evaluate("!document.getElementById('veil').hidden"):pg.click('#sheet .big')
        n=pg.locator('.t').count();pg.click('#mix');pg.click('#undo');pg.reload();pg.wait_for_timeout(300);print('reload keeps',n==pg.locator('.t').count())
        # random clumsy play: fills holder, gentle rescue
        ends=0
        for _ in range(400):
            if pg.evaluate("!document.getElementById('veil').hidden"):
                if ends==0:pg.wait_for_timeout(300);pg.screenshot(path=str(OUT/(v+'full.png')))
                ends+=1;pg.click('#sheet .big')
            pg.evaluate("()=>{const t=[...document.querySelectorAll('.t:not(.no)')];t[Math.floor(Math.random()*t.length)]?.click()}");pg.wait_for_timeout(15)
        print('sheets in clumsy play',ends);
        if pg.evaluate("!document.getElementById('veil').hidden"):pg.click('#sheet .big')
        pg.wait_for_timeout(600)
        if pg.evaluate("!document.getElementById('veil').hidden"):pg.click('#sheet .big')
        pg.click('#back');pg.wait_for_timeout(100)
    print('errors',errs);b.close()
