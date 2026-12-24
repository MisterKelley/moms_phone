/* Fruit Basket rules, without any drawing, so a simulator can play them too.
   A board is 7 wide. Cell: -1 outside the board, 0 to 6 a fruit, +10 the fruit clears its row, +20 it clears everything around it, 99 a pie.
   Every column is one unbroken stretch (lo to hi), so fruit always falls straight down.
   g: {h rows, lo, hi, k fruits in play, b cells, leaf 0/1 per cell, goal [{t:'f' fruit | 'l' leaves | 'p' pies, k, need, left}],
   m moves made, q moves since a leaf or pie last made progress} */
const Fru=(()=>{
const W=7,PIE=99,NAMES=['strawberry','lemon','orange','watermelon','pear','grapes','blueberry'];
const kind=c=>c<0||c===PIE?-1:c%10,spec=c=>c<0||c===PIE?0:c/10|0,inside=(g,i)=>i>=0&&i<W*g.h&&(i/W|0)>=g.lo[i%W]&&(i/W|0)<=g.hi[i%W];
const seeded=s=>()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const near=(a,b)=>Math.abs(a%W-b%W)+Math.abs((a/W|0)-(b/W|0))===1;

/* does the fruit at i sit in a line of three? */
function lined(g,i){const b=g.b,k=kind(b[i]);if(k<0)return false;const x=i%W,y=i/W|0;let n=1,p;
 for(p=x-1;p>=0&&kind(b[y*W+p])===k;p--)n++;for(p=x+1;p<W&&kind(b[y*W+p])===k;p++)n++;if(n>2)return true;
 n=1;for(p=y-1;p>=0&&kind(b[p*W+x])===k;p--)n++;for(p=y+1;p<g.h&&kind(b[p*W+x])===k;p++)n++;return n>2}
const flip=(g,a,c)=>{const t=g.b[a];g.b[a]=g.b[c];g.b[c]=t};
const good=(g,a,c)=>{if(!inside(g,a)||!inside(g,c)||!near(a,c)||g.b[a]===g.b[c])return false;flip(g,a,c);const r=lined(g,a)||lined(g,c);flip(g,a,c);return r};
const moves=g=>{const out=[];for(let i=0;i<W*g.h;i++){if(i%W<W-1&&good(g,i,i+1))out.push([i,i+1]);if(good(g,i,i+W))out.push([i,i+W])}return out};

/* groups of lined up fruit: crossing lines count as one group */
function groups(g){const runs=[],scan=(start,step,n)=>{let s=0;for(let j=1;j<=n;j++){const k=kind(g.b[start+s*step]);if(j<n&&k>=0&&kind(g.b[start+j*step])===k)continue;if(k>=0&&j-s>2)runs.push({c:Array.from({length:j-s},(_,q)=>start+(s+q)*step),max:j-s,cross:false});s=j}};
 for(let y=0;y<g.h;y++)scan(y*W,1,W);for(let x=0;x<W;x++)scan(x,W,g.h);
 for(let i=0;i<runs.length;i++)for(let j=i+1;j<runs.length;j++)if(runs[i].c.some(c=>runs[j].c.includes(c))){runs[i]={c:[...new Set([...runs[i].c,...runs[j].c])],max:Math.max(runs[i].max,runs[j].max),cross:true};runs.splice(j,1);j=i}
 return runs}
/* what goes when these groups pop, including what the special fruits take with them */
function blast(g,gs,hot=[]){const out=new Set(),fx=[],made=[],todo=[];
 for(const q of gs){q.c.forEach(c=>{if(!out.has(c)){out.add(c);todo.push(c)}});if(q.max>3||q.cross)made.push([hot.find(h=>q.c.includes(h))??q.c[q.c.length>>1],kind(g.b[q.c[0]])+(q.max>4||q.cross?20:10)])}
 while(todo.length){const c=todo.pop(),s=spec(g.b[c]);if(!s)continue;fx.push([c,s]);const x=c%W,y=c/W|0;
  for(let i=0;i<W*g.h;i++)if(!out.has(i)&&kind(g.b[i])>=0&&(s===1?(i/W|0)===y:Math.abs(i%W-x)<2&&Math.abs((i/W|0)-y)<2)){out.add(i);todo.push(i)}}
 return{out:[...out],fx,made}}

/* A new fruit. Fruit she still needs comes a little more often, most of all when only a few are left. */
function pick(g,R){const w=g.k.map(k=>{const q=g.goal.find(o=>o.t==='f'&&o.k===k);return q&&q.left?q.left<7?1.6:1.2:1});let r=R()*w.reduce((a,b)=>a+b);for(let i=0;i<w.length;i++)if((r-=w[i])<0)return g.k[i];return g.k[0]}
/* One beat: pop, fall, refill. calm: the new fruit makes no more lines, so a long run comes to rest. */
function beat(g,hot,R,calm){const gs=groups(g),home=[];for(let x=0;x<W;x++){const i=g.hi[x]*W+x;if(g.b[i]===PIE)home.push(i)}if(!gs.length&&!home.length)return null;
 const {out,fx,made}=blast(g,gs,hot),pop=[],leaf=[],use=(t,k)=>{const q=g.goal.find(o=>o.t===t&&(t!=='f'||o.k===k));if(q&&q.left){q.left--;return g.goal.indexOf(q)}return-1};
 for(const i of out){pop.push([i,use('f',kind(g.b[i]))]);if(g.leaf[i]){g.leaf[i]=0;use('l');leaf.push(i)}g.b[i]=-2}
 for(const i of home){pop.push([i,use('p')]);g.b[i]=-2}for(const [i,c] of made)g.b[i]=c;
 const fall=[],add=[];for(let x=0;x<W;x++){let to=g.hi[x];for(let y=to;y>=g.lo[x];y--){const c=g.b[y*W+x];if(c===-2)continue;if(y!==to){g.b[to*W+x]=c;g.b[y*W+x]=-2;fall.push([y*W+x,to*W+x])}to--}
  const d=to-g.lo[x]+1;for(;to>=g.lo[x];to--)add.push([to*W+x,0,d])}
 for(const a of add){let t=0;do g.b[a[0]]=a[1]=pick(g,R);while((calm||R()<.35)&&lined(g,a[0])&&t++<30)}
 return{pop,leaf,fx,made,fall,add,left:g.goal.map(q=>q.left)}}
/* Mix the fruit where it lies; pies stay put. Never leaves a line, always leaves a move. Returns [from, to, fruit]. */
function shuffle(g,R){const at=[];g.b.forEach((c,i)=>{if(kind(c)>=0)at.push(i)});const was=at.map(i=>g.b[i]);
 for(let t=0;t<300;t++){const o=at.map((_,i)=>i);for(let i=o.length-1;i>0;i--){const j=R()*(i+1)|0;[o[i],o[j]]=[o[j],o[i]]}
  o.forEach((f,i)=>g.b[at[i]]=was[f]);
  /* too few of a kind to work with: swap in some new plain fruit */
  if(t>150)at.forEach((i,j)=>{if(!spec(g.b[i])&&R()<.4)g.b[i]=g.k[R()*g.k.length|0]});
  /* mend stray lines by trading places */
  for(let m=0;m<60;m++){const l=at.filter(i=>lined(g,i));if(!l.length)break;const a=R()*at.length|0,b=at.indexOf(l[R()*l.length|0]);flip(g,at[a],at[b]);[o[a],o[b]]=[o[b],o[a]]}
  if(!at.some(i=>lined(g,i))&&moves(g).length)return at.map((i,j)=>[at[o[j]],i,g.b[i]])}
 return[]}
const won=g=>g.goal.every(q=>!q.left);
/* A whole move, played to rest at once. Returns the beats to show, or null (and nothing changed) if it makes no line. */
function play(g,a,c,R=Math.random){if(!good(g,a,c))return null;const f0=far(g);flip(g,a,c);const beats=[];for(let q,n=0;n<60&&(q=beat(g,n?[]:[c,a],R,n>2));n++)beats.push(q);
 if(won(g))return beats;if(!moves(g).length)beats.push({mix:shuffle(g,R)});
 /* a few moves in a row without a leaf cleared or a pie coming down: she gets a helping fruit */
 g.m++;const f=far(g);if(f!==f0||!f)g.q=0;else if(++g.q>=(g.m>34?1:g.m>20?2:4)){const h=gift(g);if(h){g.q=0;beats.push({gift:h})}}
 return beats}
/* how much leaf and pie work is left */
const far=g=>{let s=0;for(let i=0;i<W*g.h;i++){if(g.leaf[i])s++;if(g.b[i]===PIE)s+=g.hi[i%W]-(i/W|0)}return s};
/* Turn a plain fruit special where matching it right away would clear a leaf or lower a pie. Returns [cell, fruit]. */
function gift(g){let top=null,ts=0;for(const [a,c] of moves(g)){flip(g,a,c);const gs=groups(g);for(const i of gs.flatMap(q=>q.c)){const was=g.b[i];if(was>9)continue;
   for(const s of[10,20]){g.b[i]=was+s;let v=0;for(const o of blast(g,gs).out){if(g.leaf[o])v++;for(let y=(o/W|0)-1;y>=0;y--)if(g.b[y*W+o%W]===PIE)v++}if(v>ts){ts=v;top=[i===a?c:i===c?a:i,was+s]}}g.b[i]=was}
  flip(g,a,c)}
 if(top)g.b[top[0]]=top[1];return top}

/* The most useful move: what she still needs first, then pies coming down, special fruit, and getting close to the last leaves */
function best(g){let top=null,ts=-1;const leaves=[];g.leaf.forEach((l,i)=>l&&leaves.push(i));const need=k=>g.goal.some(q=>q.t==='f'&&q.k===k&&q.left);
 for(const [a,c] of moves(g)){flip(g,a,c);const {out,made}=blast(g,groups(g),[c,a]);let s=made.length*2+out.length*.15;
  for(const i of out){if(need(kind(g.b[i])))s+=3;if(g.leaf[i])s+=4;else if(leaves.length)s+=.5/Math.min(...leaves.map(l=>Math.abs(l%W-i%W)+Math.abs((l/W|0)-(i/W|0))));
   for(let y=(i/W|0)-1;y>=0;y--)if(g.b[y*W+i%W]===PIE)s+=3;if((i/W|0)>0)s+=(i/W|0)*.02}
  flip(g,a,c);if(g.b[a]===PIE&&c>a+1)s+=3;if(g.b[c]===PIE&&c>a+1)s-=3;if(s>ts){ts=s;top=[a,c]}}
 return top}

/* ---------- Levels: a formula, so they never run out ---------- */
/* how much is cut from the top and the bottom of each column */
const SHAPES=[['0000000','0000000'],['1000001','0000000'],['1000001','1000001'],['0000000','1000001'],['1001001','2100012'],['3210123','0000000'],['2100012','2100012'],['0122210','0000000'],['0000000','2100012'],['0100010','0000000'],['0001122','2211000'],['1010101','0000000'],['0112110','0112110'],['2100012','1000001'],['0011100','1100011']];
/* the order in which squares get leaves, always the same left and right */
const LEAFY=[(x,y,h)=>Math.hypot(x-3,y-h/2+.5),(x,y,h)=>-y*8+Math.abs(x-3),(x,y,h)=>(x+y)%2*50+Math.hypot(x-3,y-h/2),(x,y,h)=>Math.abs(x-3)*8-y,(x,y,h)=>Math.abs(y-h/2+.5)*8+Math.abs(x-3),(x,y,h)=>Math.abs(Math.abs(x-3)-1.5)*9+Math.abs(y-h/2)];
function level(n){const R=seeded(n*7919+17),r=(a,b)=>a+Math.floor(R()*(b-a+1)),mix=a=>{for(let i=a.length-1;i>0;i--){const j=r(0,i);[a[i],a[j]]=[a[j],a[i]]}return a};
 const t=Math.min(1,n/200),rest=n>9&&n%5===4,
  what=n<7?'f':n<14?'lfflfff'[n-7]:n<56?['p','f','l','f','fl','f','fp'][n%7]:['l','f','fp','fff','fl','p','f','lp'][n%8],
  /* about how many moves this level should take */
  M=(10+20*t**.75)*(rest?.7:1);
 const berry=R()<.65?5:6,k=n<2?[0,1,5,2,3]:mix([0,1,2,3,4,berry]).slice(0,n<25||rest||n<60&&n%2?5:6);
 let sh=n<5?0:SHAPES[r(0,Math.min(SHAPES.length-1,2+n/5|0))]||0;if(!sh)sh=SHAPES[0];const h=n<8?7:8,g={h,lo:[],hi:[],k:[...k].sort(),b:[],leaf:Array(W*h).fill(0),goal:[],m:0,q:0},turn=R()<.5;
 for(let x=0;x<W;x++){const q=turn?W-1-x:x;g.lo.push(+sh[0][q]);g.hi.push(h-1-sh[1][q])}
 const cells=[...Array(W*h).keys()].filter(i=>inside(g,i)),extras=(what.includes('l')?1:0)+(what.includes('p')?1:0),nf=what.includes('f')?extras?1:n<2?1:n<20?2:what==='fff'||n>99&&n%3===0?3:2:0,part=1/(extras+(nf?1:0)),slow=k.length===6?.88:1.3;
 /* the numbers below come from playing thousands of games with tools/fruit_basket_sim.js */
 if(nf){const all=M*part*[0,1.75,2.25,2.5][nf]*slow*(extras?1.35:1);for(let i=0;i<nf;i++)g.goal.push({t:'f',k:k[i],need:Math.max(6,Math.round(all/nf*(1+(i?-.12:.12)*(nf>1))))})}
 if(what.includes('l')){const o=LEAFY[r(0,LEAFY.length-1)],q=Math.max(6,Math.min(cells.length-8,Math.round(M*(extras+nf>1?.7:1.05)*slow)));cells.slice().sort((a,b)=>o(a%W,a/W|0,h)-o(b%W,b/W|0,h)||a%W-b%W).slice(0,q).forEach(i=>g.leaf[i]=1);g.goal.push({t:'l',need:q})}
 const pies=what.includes('p')?Math.max(1,Math.min(3,Math.round(M*(extras+nf>1?.055:.1)))):0;if(pies)g.goal.push({t:'p',need:pies});
 g.goal.forEach(q=>q.left=q.need);
 const spots=pies===1?[3]:pies===2?[1,5]:pies===3?[1,3,5]:[];
 /* no lines to begin with, and several moves waiting */
 for(let y=0;y<200;y++){g.b=Array(W*h).fill(-1);for(const x of spots)g.b[g.lo[x]*W+x]=PIE;for(const i of cells)if(g.b[i]<0){let q=0;do g.b[i]=g.k[r(0,g.k.length-1)];while(lined(g,i)&&q++<40)}
  if(!groups(g).length&&moves(g).length>=(n<10?7:4))break}
 return g}

/* Is this a real, settled board? Guards against damaged saved data. */
function sane(g){try{const num=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b;
 if(!g||!num(g.h,7,8)||g.lo.length!==W||g.hi.length!==W||g.b.length!==W*g.h||g.leaf.length!==W*g.h||!num(g.m,0,1e6)||!num(g.q,0,99))return false;
 for(let x=0;x<W;x++)if(!num(g.lo[x],0,3)||!num(g.hi[x],g.lo[x]+2,g.h-1))return false;
 if(!Array.isArray(g.k)||!num(g.k.length,4,6)||new Set(g.k).size!==g.k.length||!g.k.every(k=>num(k,0,6)))return false;
 if(!Array.isArray(g.goal)||!num(g.goal.length,1,3)||!g.goal.every(q=>'flp'.includes(q.t)&&q.t.length===1&&num(q.need,1,99)&&num(q.left,0,q.need)&&(q.t!=='f'||g.k.includes(q.k))))return false;
 let pies=0,leaves=0;for(let i=0;i<W*g.h;i++){const c=g.b[i],l=g.leaf[i],inn=inside(g,i);if(l!==0&&l!==1||l&&!inn)return false;leaves+=l;
  if(!inn){if(c!==-1)return false}else if(c===PIE)pies++;else if(!num(c,0,29)||!g.k.includes(c%10))return false}
 const of=t=>g.goal.filter(q=>q.t===t).reduce((a,q)=>a+q.left,0);
 return pies===of('p')&&leaves===of('l')&&new Set(g.goal.map(q=>q.t+q.k)).size===g.goal.length&&!groups(g).length}catch(e){return false}}
return{W,PIE,NAMES,kind,spec,inside,near,seeded,lined,good,moves,groups,play,shuffle,won,best,level,sane}})();
if(typeof module!=='undefined')module.exports=Fru;
