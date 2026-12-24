/* Makes content/games/sudoku/levels.js.   node tools/sudoku_levels.js          make them
                                          node tools/sudoku_levels.js check    check the file that is there
   Each level is one string: a digit is a number already on the board, a letter (a=1, b=2 ...) is the answer for an empty square. */
const fs=require('fs'),path=require('path'),dir=path.join(__dirname,'../content/games/sudoku'),Sud=require(path.join(dir,'engine.js')),FILE=path.join(dir,'levels.js');
let seed=20240607;const rnd=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const shuf=a=>{for(let i=a.length;i>1;){const j=Math.floor(rnd()*i--);[a[i],a[j]]=[a[j],a[i]]}return a};
/* Plain search that knows nothing of the reasoning in engine.js: counts answers, stopping at two */
function answers(v,s,out=[]){v=v.slice();const c=Sud.cands(v,s);let at=-1,n=99;c.forEach((m,i)=>{if(!v[i]&&Sud.bits(m)<n){n=Sud.bits(m);at=i}});
 if(at<0){out.push(v);return out}for(const d of shuf([...Array(s).keys()]))if(c[at]>>d&1){v[at]=d+1;answers(v,s,out);if(out.length>1)break}return out}
function full(s){const v=Array(s*s).fill(0);shuf([...Array(s).keys()]).forEach((d,i)=>v[i]=d+1);const out=[];(function go(v){if(out.length)return;const c=Sud.cands(v,s);let at=-1,n=99;c.forEach((m,i)=>{if(!v[i]&&Sud.bits(m)<n){n=Sud.bits(m);at=i}});if(at<0){out.push(v.slice());return}
  for(const d of shuf([...Array(s).keys()]))if(c[at]>>d&1){v[at]=d+1;go(v);if(out.length)return;v[at]=0}})(v);return out[0]}
/* Works it out the way a person would. null if reasons up to `most` are not enough. */
function grade(v,s,most){v=v.slice();let left=v.filter(d=>!d).length,rounds=0,hard=0,pairs=0;while(left){let a=Sud.singles(v,s).filter(q=>q.why<=most);if(!a.length){const p=most>3&&Sud.pair(v,s);if(!p)return null;a=[p];pairs++}
  /* the hardest reason that was truly needed */
  hard=Math.max(hard,a[0].why);for(const q of a){v[q.i]=q.d;left--}rounds++}return{end:v,rounds,hard,pairs}}
function dig(s,empty,most){const a=full(s),v=a.slice(),N=s*s;let left=empty;for(const i of shuf([...Array(N).keys()])){if(left<1)break;const j=N-1-i,two=i!==j&&left>1&&v[j];if(!v[i])continue;const p=v[i],q=v[j];v[i]=0;if(two)v[j]=0;if(grade(v,s,most))left-=two?2:1;else{v[i]=p;v[j]=q}}
 return left>0?null:{s,a,v,empty,...grade(v,s,most)}}
/* takes squares away until a pair is needed */
function digPair(lo,hi){for(;;){const a=full(9),v=a.slice();let e=0;for(const i of shuf([...Array(81).keys()])){const p=v[i];v[i]=0;const g=grade(v,9,4);if(!g||g.pairs>2){v[i]=p;continue}if(++e>hi)break;if(g.pairs&&e>=lo)return{s:9,a,v,empty:e,...g}}}}
const enc=p=>p.v.map((d,i)=>d||String.fromCharCode(96+p.a[i])).join('');
const had=new Set();
/* a run of levels: empty squares rise from lo to hi, and of a few tries the gentler ones come first */
function run(s,count,lo,hi,most,tries=4){const out=[];for(let k=0;k<count;k++){const e=Math.round(lo+(hi-lo)*k/(count-1)),t=k/(count-1),c=[];while(c.length<tries){const p=dig(s,e,most);if(p&&!had.has(enc(p))){had.add(enc(p));c.push(p)}}c.sort((a,b)=>a.rounds-b.rounds);out.push(c[Math.min(tries-1,Math.floor(t*(tries-1)))])}return out}
function make(){const L=[...run(4,20,4,10,3),...run(6,50,8,22,3),...run(9,60,24,38,1),...run(9,60,36,46,3)];
 /* the last fifty: a pair is needed now and then, never twice in a row */
 const a=run(9,50,44,50,3),b=Array.from({length:16},()=>digPair(42,50)).sort((p,q)=>p.rounds-q.rounds);L.push(...a.map((p,i)=>i%3===2?b[(i-2)/3]:p));
 fs.writeFileSync(FILE,'/* Made by tools/sudoku_levels.js. Digits are given; letters are the answers for the empty squares (a=1, b=2 ...). */\nconst LEVELS=`\n'+L.map(enc).join('\n')+'`.trim().split("\\n");\n')}
function check(){const L=new Function(fs.readFileSync(FILE,'utf8')+';return LEVELS')(),seen=new Set(),tab={};let bad=0;const no=(i,m)=>{bad++;console.log('BAD level',i+1,m)};
 L.forEach((q,i)=>{const s=Math.sqrt(q.length),a=[...q].map(c=>c>'9'?c.charCodeAt(0)-96:+c),v=[...q].map(c=>c>'9'?0:+c);if(![4,6,9].includes(s))return no(i,'size');
  if(!Sud.shape(s).units.every(u=>new Set(u.c.map(j=>a[j])).size===s)||a.some(d=>d<1||d>s))no(i,'answer breaks the rules');
  const r=answers(v,s);if(r.length!==1||r[0].join()!==a.join())no(i,'answers: '+r.length);
  const g=grade(v,s,4);if(!g||g.end.join()!==a.join())return no(i,'not solvable by simple reasoning');if(seen.has(q))no(i,'repeated');seen.add(q);
  /* Hint must stay true and never run dry, whatever order she fills the squares in */
  for(let t=0;t<6;t++){const w=v.slice();for(const j of shuf(w.map((d,j)=>j)).slice(0,Math.floor(rnd()*s*s)))w[j]=a[j];while(w.includes(0)){const h=Sud.step(w,s,Math.floor(rnd()*s*s));if(!h||h.d!==a[h.i]){no(i,'hint fails');break}w[h.i]=h.d}}
  const k=s+'x'+s+' '+['last square','only place in box','only place in line','only number that fits','pairs'][g.hard],e=v.filter(d=>!d).length,o=tab[k]=tab[k]||{levels:0,from:i+1,to:0,fewest:99,most:0,rounds:0};o.levels++;o.to=i+1;o.fewest=Math.min(o.fewest,e);o.most=Math.max(o.most,e);o.rounds=Math.max(o.rounds,g.rounds)});
 console.table(tab);console.log(L.length,'levels,',bad,'bad');process.exitCode=bad?1:0}
if(process.argv[2]!=='check')make();check();
