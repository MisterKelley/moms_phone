/* Makes content/games/tripeaks/deals.js: node tools/tripeaks_deals.js    Checks the finished file: node tools/tripeaks_deals.js check
   Every deal is won by the solver. How hard it is: how often a player who takes any card that fits wins without help. */
const fs=require('fs'),path=require('path'),dir=path.join(__dirname,'../content/games/tripeaks/'),P=require(dir+'engine.js'),OUT=dir+'deals.js';
const AZ='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz';
let seed=20240611;const r=()=>{seed=(seed+0x6D2B79F5)|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const SHAPES=`4/35/246 17/0268 246/1357 35/26/35 17/0268/17 4/35/246/35/4 048/048/048 26/35/4/35/26 35/246/1357 4/35/246/1357 1357/246/35 4/35/246/26/26
26/1357/02468 246/35/4/35/246 08/08/1357/246 4/35/26/35/4/35/4 26/1357/246/35/4 0268/1357/0268 048/1357/02468 246/17/08/17/246 048/048/048/048 35/246/1357/246/35 17/0268/17/0268/17
4/35/246/1357/02468 246/147/048/147/246 246/1357/0268/08/08 02468/02468/02468 4/35/246/1357/246/35/4 4/35/246/35/246/1357/4 4/35/246/02468/1357/246 17/0268/1357/0268/17 246/1357/0268/17/0268 4/35/02468/1357/246/17
02468/1357/02468/1357 246/1357/02468/1357/246 1357/246/35/4/35/246/1357 0268/1357/246/1357/0268 26/1357/02468/1357/02468 048/048/02468/1357/02468 02468/02468/02468/02468 26/1357/02468/1357/246/35/4 02468/1357/02468/1357/246
4/35/246/1357/02468/1357/246 1357/02468/1357/02468/1357 35/246/1357/02468/1357/246/35 02468/1357/02468/1357/02468 246/1357/02468/1357/02468/1357 02468/1357/02468/1357/02468/1357`.split(/\s+/);
function shapeOk(s){const p=P.places(s),k=P.covers(p);
 for(let i=0;i<p.length;i++)for(let j=0;j<p.length;j++){if(i===j)continue;const dx=Math.abs(p[i][0]-p[j][0]),dy=p[j][1]-p[i][1];
  if(!dy&&dx<2)return'side by side cards touch';
  /* cards two rows apart may only overlap when a card between them already covers it */
  if(dy===2&&dx<2&&!p.some((_,m)=>k[i]>>m&1&&k[m]>>j&1))return'hidden overlap'}
 return p.length>30||p.some(q=>q[0]>8||q[1]>6)?'too big':''}
const ease=(g,n=200)=>{const k=P.covers(g.p),c=g.c.map(P.rank),N=g.p.length;let w=0;for(let t=0;t<n;t++){let m=(1<<N)-1,o=c[N],s=N+1;for(;;){if(!m){w++;break}
  const a=[];for(let i=0;i<N;i++)if(m>>i&1&&!(k[i]&m)){const d=Math.abs(c[i]-o);if(d===1||d===12)a.push(i)}
  if(a.length){const i=a[Math.floor(r()*a.length)];m&=~(1<<i);o=c[i]}else if(s<c.length)o=c[s++];else break}}return w/n};
const card=s=>[...s].map(c=>AZ.indexOf(c));
if(process.argv[2]==='check'){const D=new Function(fs.readFileSync(OUT,'utf8')+';return{SHAPES,DEALS}')();let bad=0,max=0,rows=[];
 D.SHAPES.forEach(s=>{const e=shapeOk(s);if(e){bad++;console.log('FAIL shape',s,e)}});
 D.DEALS.forEach(([s,c],i)=>{const g=P.deal(D.SHAPES[s],card(c)),t=performance.now(),a=P.solve(g);max=Math.max(max,performance.now()-t);
  /* play the solver's answer through the real rules */
  let ok=!!a&&P.sound(g)&&new Set(c).size===c.length;const q={...g,s:g.s.slice(),w:g.w.slice()};if(ok)for(const m of a.way){if(m<0){if(!q.s.length){ok=false;break}P.draw(q)}else{if(!P.moves(q).includes(m)){ok=false;break}P.take(q,m)}}
  if(!ok||!P.won(q)){bad++;console.log('FAIL level',i+1)}rows.push([g.p.length,g.s.length,ease(g,200)])});
 for(let i=0;i<rows.length;i+=20){const k=rows.slice(i,i+20),av=j=>(k.reduce((a,q)=>a+q[j],0)/k.length).toFixed(2);console.log(`levels ${i+1}-${i+k.length}: cards ${av(0)}, stock ${av(1)}, won without help ${av(2)}`)}
 console.log(`${D.DEALS.length} levels, ${D.SHAPES.length} shapes, ${new Set(D.DEALS.map(d=>d.join())).size} different, slowest solve ${max.toFixed(1)} ms, bad ${bad}`);process.exit(bad?1:0)}
SHAPES.forEach(s=>{const e=shapeOk(s);if(e)throw s+': '+e});
const N=200,size=SHAPES.map(s=>P.places(s).length),last=SHAPES.map(()=>-99),deals=[];
for(let L=0;L<N;L++){const t=L/(N-1),want=L?7+19*t**.8:6,aim=.97-.5*t;
 /* a shape of about the right size that has not been seen for a while */
 const s=L?SHAPES.map((_,i)=>i).sort((a,b)=>Math.abs(size[a]-want)*1.6-Math.min(L-last[a],40)*.5-(Math.abs(size[b]-want)*1.6-Math.min(L-last[b],40)*.5))[0]:0;last[s]=L;
 const n=size[s],stock=Math.min(51-n,Math.round(7+n*.62));
 /* begin with a random deal, then trade two cards at a time while that brings it nearer to how easy it should be */
 const c=P.mix([...Array(52).keys()],r),used=n+1+stock,rate=()=>{const g=P.deal(SHAPES[s],c.slice(0,used)),e=ease(g,80);return Math.abs(e-aim)+(P.solve(g,3000)?0:1)};
 let d=rate();for(let k=0;k<3000&&d>.02;k++){const i=Math.floor(r()*used),j=Math.floor(r()*52);[c[i],c[j]]=[c[j],c[i]];const q=rate();if(q<=d)d=q;else[c[i],c[j]]=[c[j],c[i]]}
 if(d>=1)throw'no deal for level '+(L+1);if(d>.1)console.log('level',L+1,SHAPES[s],'off by',d.toFixed(2));
 deals.push([s,c.slice(0,used).map(x=>AZ[x]).join('')])}
fs.writeFileSync(OUT,'/* Made by tools/tripeaks_deals.js, easiest first. Every deal can be won. [shape, cards: places, the open card, then the stock] */\nconst SHAPES='+JSON.stringify(SHAPES)+';\nconst DEALS='+JSON.stringify(deals).replace(/\],\[/g,'],\n[')+';\n');
