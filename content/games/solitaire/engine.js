/* Klondike rules, a solver and shuffling. No drawing here, so it can also run in Node (tools/solitaire_deals.js).
   Card = 0..51: rank = card % 13 (0 is the ace), suit = card / 13 | 0: spades, hearts, diamonds, clubs.
   Game: t = seven columns (last card is on top), d = how many cards in each column are face down,
         s = stock and w = waste (last card is on top), f = how many cards are on each suit's pile. */
const Eng=(()=>{
const rank=c=>c%13,suit=c=>c/13|0,red=c=>(suit(c)===1||suit(c)===2);
const fits=(c,col)=>col.length?rank(col[col.length-1])===rank(c)+1&&red(col[col.length-1])!==red(c):rank(c)===12;
const home=(c,f)=>f[suit(c)]===rank(c);
const clone=g=>({t:g.t.map(c=>c.slice()),d:g.d.slice(),s:g.s.slice(),w:g.w.slice(),f:g.f.slice()});
const rng=n=>()=>{n=(n+0x6D2B79F5)|0;let t=Math.imul(n^n>>>15,1|n);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const mixUp=(a,r)=>{for(let i=a.length;i>1;){const j=Math.floor(r()*i--);[a[i],a[j]]=[a[j],a[i]]}return a};
function deal(seed){const k=mixUp(Array.from({length:52},(_,i)=>i),rng(seed)),t=[];for(let i=0;i<7;i++)t.push(k.splice(0,i+1));return{t,d:[0,1,2,3,4,5,6],s:k,w:[],f:[0,0,0,0]}}
const turn=(g,i)=>{if(g.t[i].length&&g.d[i]>=g.t[i].length)g.d[i]=g.t[i].length-1};

/* Useful moves only. from: column number or 'k' (stock and waste, where every card can be reached). to: column number or 'f'. */
function moves(g){
 const out=[],k=[...g.s,...g.w],low=c=>{const f=g.f,o=red(c)?[0,3]:[1,2];return rank(c)<=Math.min(f[o[0]],f[o[1]])+1};
 for(let i=0;i<7;i++){const c=g.t[i][g.t[i].length-1];if(c!==undefined&&home(c,g.f)){const m={from:i,card:c,to:'f',p:g.d[i]===g.t[i].length-1&&g.d[i]?88:60};if(low(c))return[m];out.push(m)}}
 for(const c of k)if(home(c,g.f)){const m={from:'k',card:c,to:'f',p:50};if(low(c))return[m];out.push(m)}
 const empty=g.t.findIndex(c=>!c.length),kings=k.some(c=>rank(c)===12)||g.t.some((c,i)=>g.d[i]&&rank(c[g.d[i]])===12);
 for(let i=0;i<7;i++){const col=g.t[i];if(!col.length)continue;
  for(let j=g.d[i];j<col.length;j++)for(let n=0;n<7;n++){if(n===i||(!g.t[n].length&&n!==empty)||!fits(col[j],g.t[n]))continue;
   if(j===g.d[i]){if(j)out.push({from:i,card:col[j],to:n,p:80+j});else if(kings&&rank(col[j])!==12)out.push({from:i,card:col[j],to:n,p:35})}
   else if(home(col[j-1],g.f))out.push({from:i,card:col[j],to:n,p:30})}}
 for(const c of k)for(let n=0;n<7;n++)if((g.t[n].length||n===empty)&&fits(c,g.t[n]))out.push({from:'k',card:c,to:n,p:rank(c)===12?45:40-rank(c)/13});
 return out.sort((a,b)=>b.p-a.p)}
/* Makes a move from moves() or from the player. */
function play(g,m){let run;
 if(m.from==='k'){for(const p of[g.w,g.s]){const i=p.indexOf(m.card);if(i>=0)p.splice(i,1)}run=[m.card]}
 else if(m.from==='h')run=[(g.f[suit(m.card)]--,m.card)];
 else{run=g.t[m.from].splice(g.t[m.from].indexOf(m.card));turn(g,m.from)}
 if(m.to==='f')g.f[suit(m.card)]++;else g.t[m.to].push(...run);return g}
/* Once nothing is face down, sending cards home in order always works. */
const easy=g=>g.d.every(n=>!n),won=g=>g.f.every(n=>n===13);
/* Depth first search. Gives the list of moves to the point where the rest is easy, or null if none was found within the limit. */
function solve(start,limit=20000){const seen=new Set();let n=0;const path=[];
 const go=g=>{if(easy(g))return true;const key=g.t.map((c,i)=>g.d[i]+':'+c).sort().join('|')+g.f;if(seen.has(key))return false;seen.add(key);if(++n>limit||path.length>160)return false;
  for(const m of moves(g)){path.push(m);if(go(play(clone(g),m)))return true;path.pop();if(n>limit)return false}return false};
 const ok=go(clone(start));api.nodes=n;return ok?path:null}
/* Rearranges only the cards the player cannot see yet, into an order that can be won. */
function reshuffle(g,ms=900){const end=Date.now()+ms;let best=null;
 for(let k=0;k<400&&(Date.now()<end||!best);k++){const n=clone(g),pool=mixUp([...n.s,...n.w,...n.t.flatMap((c,i)=>c.slice(0,n.d[i]))],Math.random);
  n.t.forEach((c,i)=>{for(let j=0;j<n.d[i];j++)c[j]=pool.pop()});n.s=pool;n.w=[];if(moves(n).length)best=best||n;if(solve(n,1500))return n}
 return best||g}
const api={rank,suit,red,fits,home,clone,deal,moves,play,easy,won,solve,reshuffle,nodes:0};return api})();
if(typeof module!=='undefined')module.exports=Eng;
