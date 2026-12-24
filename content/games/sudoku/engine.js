/* Sudoku rules and the simple reasoning behind Hint. Also used by tools/sudoku_levels.js.
   A grid is a list of numbers, 0 = empty. s is the size: 4, 6 or 9. */
const Sud=(()=>{
const BOX={4:[2,2],6:[3,2],9:[3,3]},memo={};
/* rows, columns and boxes, and for each square the squares it can see */
function shape(s){if(memo[s])return memo[s];const [w,h]=BOX[s],units=[],R=[...Array(s).keys()];
 for(const y of R)units.push({k:'box',c:R.map(i=>((y/(s/w)|0)*h+(i/w|0))*s+(y%(s/w))*w+i%w)});
 for(const y of R)units.push({k:'row',c:R.map(x=>y*s+x)});for(const x of R)units.push({k:'column',c:R.map(y=>y*s+x)});
 const of=Array.from({length:s*s},(_,i)=>units.filter(u=>u.c.includes(i))),peers=of.map((us,i)=>[...new Set(us.flatMap(u=>u.c))].filter(j=>j!==i));
 return memo[s]={s,w,h,units,of,peers}}
/* what could go in each empty square, as bits */
const cands=(v,s)=>{const {peers}=shape(s),all=(1<<s)-1;return v.map((d,i)=>{if(d)return 0;let m=all;for(const j of peers[i])if(v[j])m&=~(1<<(v[j]-1));return m})};
const bits=m=>{let n=0;while(m){m&=m-1;n++}return n},low=m=>32-Math.clz32(m&-m);
/* Every square that can be worked out right now, easiest reason first.
   0 last empty square of a row, column or box; 1 only place in a box; 2 only place in a row or column; 3 only number that fits */
function singles(v,s){const {units}=shape(s),c=cands(v,s),out=new Map(),add=(i,d,why,u)=>{if(!out.has(i))out.set(i,{i,d,why,u})};
 for(const u of units){const e=u.c.filter(i=>!v[i]);if(e.length===1&&c[e[0]])add(e[0],low(c[e[0]]),0,u)}
 for(const why of[1,2])for(const u of units)if((u.k==='box')===(why===1))for(let d=1;d<=s;d++){let at=-1,n=0;for(const i of u.c)if(c[i]>>(d-1)&1){at=i;n++}if(n===1)add(at,d,why,u)}
 c.forEach((m,i)=>{if(m&&!(m&(m-1)))add(i,low(m),3,null)});
 return[...out.values()].sort((a,b)=>a.why-b.why)}
/* 4: two squares share the same two numbers, which leaves one number for a square that sees them both */
function pair(v,s){const {units}=shape(s),c=cands(v,s);
 for(const u of units){const t=u.c.filter(i=>bits(c[i])===2);for(let a=0;a<t.length;a++)for(let b=a+1;b<t.length;b++)if(c[t[a]]===c[t[b]])for(const i of u.c){if(i===t[a]||i===t[b]||!c[i])continue;const m=c[i]&~c[t[a]];
   if(m&&!(m&(m-1)))return{i,d:low(m),why:4,u,two:[t[a],t[b]],has:[low(c[t[a]]),low(c[t[a]]&(c[t[a]]-1))]}}}
 return null}
function step(v,s,want=-1){const a=singles(v,s);return a.find(q=>q.i===want)||a[0]||pair(v,s)}
return{shape,cands,singles,pair,step,bits}})();
if(typeof module!=='undefined')module.exports=Sud;
