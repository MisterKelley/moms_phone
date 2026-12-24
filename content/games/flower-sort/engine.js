/* Rules and solver for Flower Sort, shared by the page and tools/flower_sort_levels.js.
   A position is a list of vases; a vase is a list of kinds (0 to 9), bottom flower first, at most four. */
const Vase=(()=>{
const CAP=4,run=v=>{let i=v.length;while(i&&v[i-1]===v[v.length-1])i--;return v.length-i};
const done=v=>v.length===CAP&&run(v)===CAP,won=p=>p.every(v=>!v.length||done(v));
/* how many flowers would travel from vase a to vase b; 0 means the move is not allowed */
const fits=(p,a,b)=>{const s=p[a],t=p[b];if(a===b||!s||!t||!s.length||t.length===CAP||done(s)||t.length&&t[t.length-1]!==s[s.length-1])return 0;return Math.min(run(s),CAP-t.length)};
const pour=(p,a,b,n)=>{p[b].push(...p[a].splice(-n))};
/* moves that change something: carrying a whole matching bunch to another empty vase does not */
const moves=p=>{const out=[],e=p.findIndex(v=>!v.length);p.forEach((s,a)=>{if(!s.length||done(s))return;const r=run(s);p.forEach((t,b)=>{if(!t.length&&(b!==e||r===s.length))return;const n=fits(p,a,b);if(n)out.push([a,b,n])})});return out};
/* Best-first search that can stop and carry on, so a slow phone never freezes.
   step(limit) returns the list of moves, false when it is proven that there is no way, or null for "not finished yet". */
const search=p0=>{
 const key=p=>p.map(v=>{let k=0;for(const c of v)k=k*16+c+1;return k}).sort((a,b)=>a-b).map(k=>String.fromCharCode(k)).join('');
 const piles=p=>{let h=0;for(const v of p)for(let i=0;i<v.length;i++)if(!i||v[i]!==v[i-1])h++;return h};
 const seen=new Set([key(p0)]),q=[],add=n=>{const f=n.g+3*piles(n.p);(q[f]=q[f]||[]).push(n);if(f<low)low=f};let low=0,ans=null;add({p:p0.map(v=>v.slice()),g:0});
 return{seen,step(limit){while(ans===null){while(low<q.length&&!(q[low]&&q[low].length))low++;if(low>=q.length)return ans=false;if(limit--<=0)return null;
  const n=q[low].pop();if(won(n.p)){const w=[];for(let x=n;x.m;x=x.up)w.unshift(x.m);return ans=w}
  for(const m of moves(n.p)){const p=n.p.slice();p[m[0]]=p[m[0]].slice();p[m[1]]=p[m[1]].slice();pour(p,...m);const k=key(p);if(!seen.has(k)){seen.add(k);add({p,g:n.g+1,m,up:n})}}}return ans}}};
const solve=(p,limit=2e6)=>search(p).step(limit);
return{CAP,run,done,won,fits,pour,moves,search,solve}})();
if(typeof module!=='undefined')module.exports=Vase;
