"""Checks every Verse Tiles verse against a full King James text, and that every level can be dealt and solved.
Usage: check_verse_tiles.py en_kjv.json   (from github.com/thiagobodruk/bible, json/en_kjv.json)   Needs Node."""
import json, os, re, subprocess, sys
kjv = {b['name']: b['chapters'] for b in json.load(open(sys.argv[1], encoding='utf-8-sig'))}
home = os.path.abspath(os.path.join(os.path.dirname(__file__), '../content/games/verse-tiles')); page = open(home + '/index.html', encoding='utf-8').read()
rows = json.loads(subprocess.check_output(['node', '-e', f'console.log(JSON.stringify(require({json.dumps(home + "/verses.js")})))']))
# the source has a stray space after LORD and braces round added words; nothing else is allowed to differ
norm = lambda s: re.sub(r'\s+([;,.:?!])', r'\1', re.sub(r'\s+', ' ', re.sub(r'[{}]', '', s))).strip()
bad = 0; checked = 0
for ref, text in rows:
    book, c, v = re.fullmatch(r'(.+) (\d+):(\d+)', ref).groups(); real = norm(kjv['Psalms' if book == 'Psalm' else book][int(c) - 1][int(v) - 1]); mine = re.sub(r'[/|]', ' ', text); err = []; checked += 1
    if mine != real: err.append(f'\n   ours: {mine}\n   text: {real}')
    main = [t.replace('|', ' ') for t in text.split('/')]
    err += [f'long tile: {t}' for t in main if len(t.split()) > 4 or len(t) > 27]
    if len(main) < 2 or len(re.split(r'[/|]', text)) < 3: err.append('too few tiles')
    if err: bad += 1; print(ref, *err)
if len({r for r, _ in rows}) != len(rows): bad += 1; print('a verse is there twice')
print(f'{checked} of {len(rows)} verses compared with the King James text, {bad} to fix')
# the page's own dealing code, run three times round the verses, thirty deals of each level
code = page[page.index('/* ---------- What a tile says'):page.index('/* ---------- Drawing')]
js = f'''const TILED=require({json.dumps(home + "/verses.js")}),N=TILED.length;{page[page.index("const plain="):page.index("/* ---------- What a tile says")]}{code}
let bad=[],odd=new Set(),most=0,wide=0,twins=0,count={{}};const words=q=>q.reduce((m,[a,b])=>m+b-a,0),shown=[];
for(let n=0;n<4*N;n++)for(let t=0;t<30;t++){{const g=make(n);if(!sound(g)){{bad.push([n,'not sound']);break}}
 g.s.forEach((_,k)=>{{const l=label(g,k);wide=Math.max(wide,l.length);if(/[^A-Za-z’ ]/.test(l))bad.push([n,l])}});most=Math.max(most,g.s.length);
 if(!t){{const w=g.t.split(' ');shown[n]=w.length-words(g.s);const m=n%N,b=shown[n-N];if(n>=N&&b<shown[n])bad.push([n,'shows more than last time']);w.forEach((x,i)=>{{const c=word(w,i);if(i&&/^[A-Z]/.test(bare(x))&&!/[.?!]$/.test(w[i-1])&&!/^[A-Z]/.test(c))odd.add(x)}});if(new Set(g.s.map((_,k)=>label(g,k).toLowerCase())).size<g.s.length)twins++;const z=Math.min(4,step(n))+' round '+(n/N|0);(count[z]=count[z]||[]).push(g.s.length)}}
 /* solve by trying tiles as she would: whatever fits the next gap */
 while(!done(g)){{const j=g.o.findIndex((q,i)=>!g.p.includes(i)&&same(g,q,g.at));if(j<0){{bad.push([n,'stuck']);break}}g.p[g.at]=j;if(!done(g))while(g.p[g.at]>=0)g.at=(g.at+1)%g.s.length}}}}
console.log(4*N+' levels dealt 30 times each and solved; most tiles '+most+', longest tile '+wide+' letters, levels with two identical tiles '+twins);
for(const z in count)console.log('  stage '+z+': '+count[z].length+' levels, '+Math.min(...count[z])+' to '+Math.max(...count[z])+' tiles');
console.log('  whole verses in the first round with no words shown: '+shown.slice(107,N).filter(x=>!x).length+' of '+(N-107));
console.log('  capitals inside a verse that tiles show small: '+[...odd].join(' '));if(bad.length){{console.log('BAD',JSON.stringify(bad.slice(0,20)));process.exit(1)}}'''
r = subprocess.run(['node', '-e', js], text=True, capture_output=True); print(r.stdout, r.stderr[-1500:]); sys.exit(bool(bad or r.returncode))
