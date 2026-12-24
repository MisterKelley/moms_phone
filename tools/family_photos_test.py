"""Plays Jigsaw and Memory Match with made-up family photos, served the way the app serves them. Usage: family_photos_test.py [first photo] [pieces], or without arguments for everything else. Needs Playwright, Chrome and Pillow."""
import io,json,os,re,sys,tempfile
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'../content'));OUT=tempfile.gettempdir();H='https://moms-phone.invalid'
photos=[{'id':'photo-1-0','wide':False},{'id':'photo-1-1','wide':True},{'id':'photo-2-0','wide':True}]
def picture(i,w,h):
    m=Image.new('RGB',(w,h),[(90,150,190),(200,150,90),(120,170,110)][i]);d=ImageDraw.Draw(m)
    for k in range(4):x=w*(k+.5)/4;d.ellipse((x-70,h*.35-70,x+70,h*.35+70),fill=(240-k*25,200-k*20,170));d.rectangle((x-90,h*.35+70,x+90,h),fill=(60+k*50,80,160-k*30))
    b=io.BytesIO();m.save(b,'JPEG');return b.getvalue()
def ok(n,c):print('PASS' if c else 'FAIL',n)
TYPES={'html':'text/html','js':'text/javascript','css':'text/css','webp':'image/webp','png':'image/png','woff2':'font/woff2'}
def serve(r):
    p=re.sub(r'^https://[^/]+/','',r.request.url).split('?')[0].split('#')[0]
    if p=='photos/list.js':return r.fulfill(body='window.PHOTOS='+json.dumps(photos)+';',content_type='text/javascript')
    m=re.fullmatch(r'photos/(photo-[\d-]+?)(-face)?\.jpg',p)
    if m:
        i=[q['id'] for q in photos].index(m[1]);return r.fulfill(body=picture(i,*((480,480) if m[2] else (1200,900) if photos[i]['wide'] else (900,1200))),content_type='image/jpeg')
    f=os.path.join(ROOT,p);r.fulfill(body=open(f,'rb').read(),content_type=TYPES[p.rsplit('.',1)[1]]) if os.path.isfile(f) else r.fulfill(status=404)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);cx=b.new_context(viewport={'width':384,'height':750},device_scale_factor=2,has_touch=True,is_mobile=True);cx.route('**/*',serve)
    pg=cx.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));J=pg.evaluate
    pg.goto(H+'/games/jigsaw/index.html');pg.wait_for_timeout(500);pg.screenshot(path=OUT+'/fam-menu.png');ok('photos come first, then the 25 pictures',pg.locator('#pics button').count()==28 and pg.locator('#pics button').first.get_attribute('data-k')=='photo-1-0')
    for which,size in([(int(sys.argv[1]),int(sys.argv[2]))] if len(sys.argv)>2 else []):
        pg.locator('#pics button').nth(which).click();pg.click(f'#sheet button:has-text("{size} pieces")',timeout=5000);pg.wait_for_timeout(400)
        r=J("(()=>{const b=document.getElementById('board').getBoundingClientRect(),t=document.getElementById('tray').getBoundingClientRect();return[b.width/b.height,b.left>=0&&b.right<=innerWidth&&b.bottom<=t.top]})()");ok(f'photo {which} with {size} pieces has the right shape and fits',abs(r[0]-(4/3 if photos[which]['wide'] else 3/4))<.01 and r[1])
        pg.screenshot(path=f'{OUT}/fam-{which}-{size}.png');n=size
        while n:
            i=J("(()=>{const e=document.querySelector('#tray canvas');e.scrollIntoView({inline:'center'});const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2,+e.dataset.i]})()");pg.touchscreen.tap(i[0],i[1]);pg.touchscreen.tap(*J('i=>GAME.rect(i)',i[2]));k=J("GAME.S.at?GAME.S.p[GAME.S.at].order.length:0")
            if k!=n-1:ok(f'piece {i[2]} goes in',False);break
            n=k
            if n==size//2:
                pg.screenshot(path=f'{OUT}/fam-{which}-{size}-half.png');a=J('JSON.stringify(GAME.S)');pg.reload();pg.wait_for_timeout(400);ok('reload keeps it',a==J('JSON.stringify(GAME.S)'))
        pg.wait_for_selector('#sheet h2:has-text("Beautiful")',timeout=5000);ok(f'photo {which} with {size} pieces can be finished',True);pg.click('text=Choose a picture')
    if len(sys.argv)>2:print('errors',er);b.close();sys.exit()
    J("localStorage.setItem('jigsaw-1',JSON.stringify({p:{},won:{'photo-1-1':48},wins:1}))");pg.reload();pg.wait_for_timeout(300)
    pg.locator('#pics button').nth(0).click();pg.click('#sheet button:has-text("12 pieces")',timeout=5000);pg.wait_for_timeout(300);photos.pop(0);pg.reload();pg.wait_for_timeout(400);ok('a photo that was taken away: back to the list, the rest kept',pg.locator('#pics button').count()==27 and J("GAME.S.won['photo-1-1']")==48)
    pg.goto(H+'/games/memory/index.html');pg.wait_for_timeout(300);J('GAME.go(12)');pg.wait_for_timeout(500)
    g=J('GAME.S.g');ok('an even level uses the photos',sum(x.startswith('photo-') for x in g['p'])==2*len(photos));pg.click('#peek');pg.wait_for_timeout(700);ok('photos load',J("[...document.querySelectorAll('.pic img')].every(i=>i.naturalWidth>0)"));pg.screenshot(path=OUT+'/fam-memory.png');pg.wait_for_timeout(1800)
    pg.reload();pg.wait_for_timeout(300);ok('reload keeps the board',J('GAME.S.g.p')==g['p']);J('GAME.go(13)');ok('an odd level does not',not any(x.startswith('photo-') for x in J('GAME.S.g.p')))
    J('GAME.go(12)');photos.clear();pg.reload();pg.wait_for_timeout(300);ok('photos taken away: the level is dealt again',J('GAME.S.n')==12 and not any(x.startswith('photo-') for x in J('GAME.S.g.p')))
    pg.goto(H+'/games/jigsaw/index.html');pg.wait_for_timeout(300);ok('without photos, the 25 pictures',pg.locator('#pics button').count()==25);print('errors',er);b.close()
