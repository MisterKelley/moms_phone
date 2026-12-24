/* TriPeaks rules and solver. No drawing here, so the level maker and the tests can use the very same code.
   A card is 0-51: its number is c%13 (0 ace ... 12 king), its suit c/13.
   Shapes are rows of left edges counted in half cards, so 4/35/246 is a little peak. Nothing is wider than five cards. */
const Peaks=(()=>{
const rank=c=>c%13,suit=c=>c/13|0,near=(a,b)=>{const d=Math.abs(a%13-b%13);return d===1||d===12};
const places=t=>t.split('/').flatMap((r,y)=>[...r].map(x=>[+x,y]));
/* what lies on top of each place: the next row down, when it is less than a card's width to the side */
const covers=p=>p.map(([x,y])=>p.reduce((m,[a,b],j)=>b===y+1&&Math.abs(a-x)<2?m|1<<j:m,0));
/* A position g: p places, c every card (places first, then the stock cards), s stock (next one last), w open pile (top last) */
const deal=(shape,cards)=>{const p=places(shape),n=p.length;return{p,c:cards.slice(),s:cards.map((_,i)=>i).slice(n+1).reverse(),w:[n]}};
const left=g=>{let m=(1<<g.p.length)-1;for(const i of g.w)if(i<g.p.length)m&=~(1<<i);return m};
const free=(g,i,m=left(g),k=covers(g.p))=>!!(m>>i&1)&&!(k[i]&m);
const open=g=>g.c[g.w[g.w.length-1]];
const moves=g=>{const m=left(g),k=covers(g.p),o=open(g);return g.p.map((_,i)=>i).filter(i=>free(g,i,m,k)&&near(g.c[i],o))};
const won=g=>!left(g);
const take=(g,i)=>{g.w.push(i)},draw=g=>{g.w.push(g.s.pop())};
/* Depth first, remembering every position already seen. extra: cards still to be chosen, which come after the stock.
   Returns {way:[place or -1 for the stock], pick:[numbers chosen]}, null when there is no way, or 0 when it ran out of steps. */
function solve(g,limit=20000,extra=0){
 const n=g.p.length,k=covers(g.p),R=g.c.map(rank),S=g.s.map(i=>R[i]).reverse(),seen=new Set(),way=[],pick=[];let steps=0;
 /* cards that free the most others go first */
 const weight=k.map((_,i)=>{let t=0;for(let j=0;j<n;j++)if(k[j]>>i&1)t+=1+(k[j]===1<<i);return t});
 const order=[...Array(n).keys()].sort((a,b)=>weight[b]-weight[a]||g.p[b][1]-g.p[a][1]);
 function go(m,s,o,x){
  if(!m)return true;const key=((m*64+s)*8+x)*13+o;if(seen.has(key))return false;if(++steps>limit)return false;seen.add(key);
  const up=[];for(const i of order)if(m>>i&1&&!(k[i]&m))up.push(i);
  for(const i of up){const d=Math.abs(R[i]-o);if(d===1||d===12){way.push(i);if(go(m&~(1<<i),s,R[i],x))return true;way.pop()}}
  if(s<S.length){way.push(-1);if(go(m,s+1,S[s],x))return true;way.pop()}
  else if(x){let tried=0;for(const i of up)for(const q of[(R[i]+1)%13,(R[i]+12)%13])if(!(tried>>q&1)){tried|=1<<q;way.push(-1);pick.push(q);if(go(m,s,q,x-1))return true;way.pop();pick.pop()}}
  return false}
 return go(left(g),0,rank(open(g)),extra)?{way,pick}:steps>limit?0:null}
const mix=(a,r=Math.random)=>{for(let i=a.length;i-->1;){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
/* Five more cards under the stock, chosen so that there is a way to win from here. Returns that way.
   If five cards alone can't do it, the cards still in play trade places too. */
function more(g,r=Math.random){
 const n=g.p.length,add=(ranks)=>{const at=ranks.map(q=>{g.c.push(q+13*Math.floor(r()*4));return g.c.length-1});g.s=[...at.reverse(),...g.s]},fill=a=>{while(a.length<5)a.push(Math.floor(r()*13));return a};
 let a=solve(g,3000,0),mixed=false;if(!a)a=solve(g,6000,5);
 if(!a){mixed=true;const on=g.p.map((_,i)=>i).filter(i=>left(g)>>i&1);
  for(let t=0;t<12&&!a;t++){const v=mix(on.map(i=>g.c[i]),r);on.forEach((i,j)=>g.c[i]=v[j]);a=solve(g,1500,5)}
  /* can't fail: number the cards one step apart in the order they come free */
  if(!a){let m=left(g),q=rank(open(g));const k=covers(g.p),way=[];while(m){const i=on.find(i=>m>>i&1&&!(k[i]&m));q=(q+(r()<.5?1:12))%13;g.c[i]=q+13*Math.floor(r()*4);way.push(i);m&=~(1<<i)}a={way,pick:[]}}}
 add(fill(a.pick.slice()));return{way:a.way,mixed}}
/* Saved games are only trusted if every card is in exactly one place and nothing is gone from under another card */
function sound(g){try{const n=g.p.length,int=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b;
 if(!int(n,1,30)||!g.p.every(q=>q.length===2&&int(q[0],0,8)&&int(q[1],0,6))||g.c.length>5000||!g.c.every(c=>int(c,0,51))||!g.w.length||g.w[0]!==n)return false;
 const all=[...g.s,...g.w],on=new Set(all);if(on.size!==all.length||!all.every(i=>int(i,0,g.c.length-1))||g.s.some(i=>i<n))return false;
 for(let i=n;i<g.c.length;i++)if(!on.has(i))return false;
 const k=covers(g.p);let m=(1<<n)-1;for(const i of g.w)if(i<n){if(k[i]&m)return false;m&=~(1<<i)}return true}catch(e){return false}}
return{rank,suit,near,places,covers,deal,left,free,open,moves,won,take,draw,solve,more,mix,sound}})();
if(typeof module!=='undefined')module.exports=Peaks;
