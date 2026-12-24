/* Makes content/games/flower-sort/levels.js.  node tools/flower_sort_levels.js          writes the file
                                               node tools/flower_sort_levels.js check    plays every stored level to the end
   A level is one word per vase, bottom flower first, letters a to j = the ten kinds. Two empty vases are added by the page. */
const fs=require('fs'),path=require('path'),V=require('../content/games/flower-sort/engine.js'),OUT=path.join(__dirname,'../content/games/flower-sort/levels.js');
const PLAN=[[3,8],[4,16],[5,26],[6,34],[7,40],[8,42],[9,38],[10,36]];
const read=w=>[...w.split(' ').map(v=>[...v].map(c=>c.charCodeAt(0)-97)),[],[]];
if(process.argv[2]==='check'){
 const LEVELS=new Function(fs.readFileSync(OUT,'utf8')+';return LEVELS')();let bad=0,most=0,kinds=[];
 LEVELS.forEach((w,i)=>{const p=read(w),k=p.length-2,n=Array(10).fill(0);p.flat().forEach(c=>n[c]++);const way=V.solve(p);let ok=!!way&&n.filter(x=>x===4).length===k&&n.filter(x=>x).length===k&&!p.some(V.done);
  if(ok)for(const [a,b,c] of way){if(V.fits(p,a,b)!==c)ok=false;V.pour(p,a,b,c)}if(!ok||!V.won(p)){bad++;console.log('BAD',i+1)}kinds[k]=(kinds[k]||0)+1;if(way)most=Math.max(most,way.length)});
 console.log(`${LEVELS.length} levels, ${new Set(LEVELS).size} different, ${bad} bad, longest solution ${most} moves, per kind count`,JSON.stringify(PLAN.map(([k])=>[k,kinds[k]])));process.exit(bad?1:0)}
let s=20260;const r=n=>{s=s*48271%2147483647;return s%n},shuf=a=>{for(let i=a.length;i>1;){const j=r(i--);[a[i],a[j]]=[a[j],a[i]]}return a};
/* how often a player who takes any sensible move without thinking ahead gets stuck: 0 is easy, 1 is hard */
const risk=p0=>{let lost=0;for(let t=0;t<150;t++){const p=p0.map(v=>v.slice());for(let i=0;;i++){if(V.won(p))break;const m=V.moves(p),good=m.filter(([,b])=>p[b].length);if(!m.length||i>150){lost++;break}const q=good.length&&r(10)<8?good:m;V.pour(p,...q[r(q.length)])}}return lost/150};
const out=[],seen=new Set();
for(const [k,n] of PLAN){const pool=[];while(pool.length<n*3){
  const kinds=shuf([0,1,2,3,4,5,6,7,8,9]).slice(0,k),f=shuf(kinds.flatMap(c=>[c,c,c,c])),p=Array.from({length:k},(_,i)=>f.slice(i*4,i*4+4));
  if(p.some(V.done))continue;p.push([],[]);const way=V.solve(p);if(!way)continue;const w=p.slice(0,k).map(v=>v.map(c=>String.fromCharCode(97+c)).join('')).join(' ');if(seen.has(w))continue;seen.add(w);pool.push({w,d:risk(p)+way.length/200})}
 /* leave out the nastiest third, then go gently from easy to harder */
 pool.sort((a,b)=>a.d-b.d);const keep=pool.slice(0,n*2).filter((_,i)=>i%2===0);console.log(k,'kinds',keep.length,'levels, difficulty',keep[0].d.toFixed(2),'to',keep.at(-1).d.toFixed(2));out.push(...keep.map(x=>x.w))}
fs.writeFileSync(OUT,'/* Made by tools/flower_sort_levels.js, every one solved. Easiest first. */\nconst LEVELS=`'+out.join('\n')+"`.split('\\n');\n");
