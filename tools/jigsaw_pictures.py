"""Paints the jigsaw pictures (content/games/jigsaw/pics) from the scenery and tile art the games already use.
Usage: jigsaw_pictures.py [name ...]   Needs Playwright, Chrome and Pillow."""
import io, os, re, sys
from PIL import Image
from playwright.sync_api import sync_playwright
G = os.path.abspath(os.path.join(os.path.dirname(__file__), '../content/games'))
tiles = open(G + '/garden-tiles/index.html', encoding='utf8').read()
arts = dict(re.findall(r"^\['(\w+)',(.*?)\],?(?:\];)?$", tiles[tiles.index('const ART=['):tiles.index('const P={1')], re.M))
own = r'''
const bal=(a,b,c)=>G2(`<path d="M34 92L42 112M66 92L58 112" stroke="#5a2e12" stroke-width="2"/>`+F('M50 4C14 4 4 34 10 54c5 18 20 28 26 40h28c6-12 21-22 26-40C96 34 86 4 50 4z',a)+F('M50 4C30 4 22 34 27 54c3 18 10 28 14 40h18c4-12 11-22 14-40C78 34 70 4 50 4z',b)+F('M50 4c-8 0-10 30-9 50 1 18 4 28 5 40h8c1-12 4-22 5-40C60 34 58 4 50 4z',c)+F('M40 112h20l-3 16H43z','brn'));
const G2=x=>x;
const MORE={
balloon:bal('red','yel','red'),balloon2:bal('blu','wht','blu'),balloon3:bal('pur','pnk','yel'),
snowman:F('M50 58a28 28 0 1 0 .1 0z','wht')+F('M50 22a21 21 0 1 0 .1 0z','wht')+F('M30 58q20 10 40 0l2 9q-22 10-44 0z','red')+F('M58 64l10 24-10 2-8-22z','red')+F('M34 24h32v-22H34z','blu')+F('M26 24h48v6H26z','blu')+'<circle cx="43" cy="38" r="3" fill="#222"/><circle cx="58" cy="38" r="3" fill="#222"/>'+F('M50 42l20 5-20 3z','org')+'<path d="M42 54q8 5 16 0" stroke="#222" stroke-width="2" fill="none"/><circle cx="50" cy="78" r="3" fill="#222"/><circle cx="50" cy="92" r="3" fill="#222"/>',
umbrella:`<path d="M50 14L58 112" stroke="#a8763e" stroke-width="5" stroke-linecap="round"/>`+F('M2 52Q8 8 50 8t48 44q-12-8-24 0-12-8-24 0-12-8-24 0-12-8-24 0z','red')+F('M26 52Q30 14 50 8q20 6 24 44-12-8-24 0-12-8-24 0z','wht')+F('M40 50Q42 20 50 8q8 12 10 42-5-3-10 2-5-5-10-2z','red'),
boat:F('M54 6q40 34 36 72H54z','wht')+F('M48 16Q18 50 16 78h32z','org')+`<path d="M51 2V88" stroke="#5a2e12" stroke-width="4"/>`+F('M4 84h92q-8 24-22 24H24Q10 108 4 84z','blu'),
basket:`<path d="M12 48Q50-24 88 48" fill="none" stroke="#7a451d" stroke-width="7"/>`+F('M4 46h92l-10 56q-36 10-72 0z','brn')+[56,68,80,92].map(y=>`<path d="M8 ${y}q42 12 84 0" fill="none" stroke="#e8b67c" stroke-width="3" opacity=".7"/>`).join(''),
cloth:'<path d="M0 40Q150 10 300 40L300 160H0z" fill="#fffdf4"/>'+Array.from({length:10},(_,i)=>`<path d="M${i*30} ${40-Math.sin((i*30+7)/300*3.14)*15}h15V160h-15z" fill="#e5273a" opacity=".5"/>`).join('')+[52,82,112,142].map(y=>`<path d="M0 ${y}Q150 ${y-28} 300 ${y}v14Q150 ${y-14} 0 ${y+14}z" fill="#e5273a" opacity=".45"/>`).join(''),
rainbow:['#e5273a','#fb8a1e','#ffd23c','#46a83c','#2f86e0','#8d4bd0'].map((c,i)=>`<path d="M${-60+i*4} 160A${110-i*4} ${130-i*4} 0 0 1 ${160-i*4} 160" fill="none" stroke="${c}" stroke-width="4.4" opacity=".8"/>`).join('')};
Object.assign(ART,MORE);
function scatter(names,x0,x1,y0,y1,rows,per,s0,s1,seed){let s=seed;const r=()=>(s=s*16807%2147483647)/2147483647,o=[];for(let j=0;j<rows;j++){const t=rows>1?j/(rows-1):1;for(let i=0;i<per;i++)o.push([names[Math.floor(r()*names.length)],x0+(x1-x0)*(i+.5+(j%2?.25:-.25))/per+r()*14-7,y0+(y1-y0)*t+r()*14-7,s0+(s1-s0)*t,r()*16-8])}return o}
/* name: [scene, [art, middle x, middle y, width, turn]...] on a 600 x 800 picture */
const PICS={
balloons:[0,['balloon',190,170,190,-4],['balloon2',430,120,130,5],['balloon3',480,330,100,-3],['bluebird',330,330,60,0],['house',300,500,120,0],...scatter(['tulip','sunflower','daisy','rose'],0,600,620,760,2,6,80,115,7),['butterfly',120,430,56,12]],
seaside:[1,['boat',170,415,170,-2],['bluebird',420,150,80,-6],['bluebird',300,230,52,6],['umbrella',455,600,240,8],['star',120,690,74,-14],['fish',330,475,64,-24],['basket',330,720,120,0],['watermelon',225,745,90,-8],['star',545,755,56,20]],
harvest:[2,['basket',300,650,330,0],['apple',215,560,120,-8],['grapes',300,535,130,0],['orange',390,560,120,8],['lemon',300,610,110,-10],['cherries',175,620,90,-10],['strawberry',425,625,90,12],['mushroom',80,730,100,-4],['apple',520,745,90,14],['bluebird',130,270,90,0],['butterfly',470,330,70,14]],
cottage:[3,['house',300,430,270,0],['butterfly',110,250,76,-10],['butterfly',480,220,60,14],['bluebird',300,190,80,0],...scatter(['rose','daisy','tulip'],0,600,610,760,2,6,84,120,23)],
snowman:[4,['snowman',210,540,270,0],['house',470,450,170,0],['lantern',430,660,110,0],['bluebird',330,360,76,0],['bell',85,720,90,-12],['heart',540,730,76,10]],
moonlight:[5,['lantern',140,250,110,-6],['lantern',300,150,80,4],['lantern',400,330,96,6],['lantern',230,400,66,-3],['star',80,110,50,10],['star',520,250,44,-12],['boat',360,520,130,2],...scatter(['daisy','tulip','clover'],0,600,680,760,1,6,95,95,41)],
teatime:[0,['cloth',300,640,640,0,300,160],['teapot',220,470,210,0],['cupcake',400,500,140,0],['strawberry',480,590,90,10],['rose',90,480,130,-4],['cherries',330,610,96,-6],['lemon',130,620,90,8],['cupcake',235,650,120,0],['butterfly',430,280,80,12],['bluebird',150,250,90,0]],
flowers:[3,...scatter(['sunflower','rose','tulip','daisy'],0,600,330,740,4,5,110,165,99),['butterfly',150,190,90,-12],['butterfly',440,150,76,14],['ladybug',330,560,60,10],['bluebird',300,230,84,0]],
rainbow:[0,['rainbow',300,250,540,0],['house',150,500,130,0],['bluebird',300,250,90,0],['bluebird',430,330,60,6],['clover',90,680,100,-6],['tulip',210,700,115,0],['sunflower',345,700,140,0],['clover',460,720,90,10],['rose',545,690,110,0],['ladybug',270,765,56,0]]};
function make(n){painted='';paint(PICS[n][0]);document.getElementById('o')?.remove();
 document.body.insertAdjacentHTML('beforeend','<svg id="o" viewBox="0 0 600 800" style="position:fixed;inset:0;width:600px;height:800px"><defs>'+HUEDEFS+'</defs>'+PICS[n].slice(1).map(([a,x,y,w,t,bw=100,bh=110])=>`<g ${/cloth|rainbow/.test(a)?'':'style="filter:drop-shadow(0 5px 5px rgba(10,40,40,.35))"'} transform="translate(${x} ${y}) rotate(${t}) scale(${w/bw}) translate(${-bw/2} ${-bh/2})">${ART[a]}</g>`).join('')+'</svg>')}
'''
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 600, 'height': 800}, device_scale_factor=1.5)
    err = []; pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('file://' + G + '/index.html')
    pg.evaluate("document.querySelector('main').remove()")
    pg.add_script_tag(content='Object.assign(ART,{' + ',\n'.join(f'{k}:{v}' for k, v in arts.items()) + '});' + own)
    for n in sys.argv[1:] or pg.evaluate('Object.keys(PICS)'):
        pg.evaluate('n=>make(n)', n)
        Image.open(io.BytesIO(pg.screenshot())).convert('RGB').save(f'{G}/jigsaw/pics/{n}.webp', quality=82, method=4)
        print(n, os.path.getsize(f'{G}/jigsaw/pics/{n}.webp'))
    print(err); b.close()
