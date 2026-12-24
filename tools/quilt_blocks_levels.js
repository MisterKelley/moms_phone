// Makes content/games/quilt-blocks/levels.js, or checks it:  node quilt_blocks_levels.js [check]
// Each quilt is cut at random into fabric pieces, so it can always be filled. Of many cuts it keeps one with few answers and friendly shapes.
const fs=require('fs'),path=require('path'),D=path.join(__dirname,'../content/games/quilt-blocks/'),Q=require(D+'solver.js');
let s=20481;const R=n=>(s=s*48271%2147483647)%n;
const rect=(w,h)=>['Patch',Array(h).fill('#'.repeat(w)).join('/')];
const SHAPES=[rect(3,3),rect(4,3),rect(3,4),rect(4,4),rect(5,3),rect(5,4),rect(4,5),rect(5,5),rect(6,4),rect(6,5),rect(5,6),rect(6,6),rect(7,5),rect(5,7),rect(7,6),rect(6,7),
['Little house','.##./####/####/####'],['Little cross','.##./####/####/.##./.##.'],['Little heart','.#.#./#####/#####/.###./..#..'],['Pebble','.##./####/####/.##.'],['Cottage','..#../.###./#####/#####/#####'],
['Little tree','..#../.###./#####/#####/..#..'],['Round patch','.###./#####/#####/#####/.###.'],['Plus','..##../..##../######/######/..##../..##..'],
['Cross','..##../######/######/..##../..##../..##../..##..'],['Tulip','#.#.#/#####/#####/.###./..#../#.#.#/#####'],['Toadstool','.#####./#######/#######/..###../..###..'],['Sailboat','...#.../...##../...###./...####/#######/.#####.'],
['House','..#../.###./#####/#####/#####/##.##'],['Star','...#.../..###../#######/.#####./.#####./##...##'],['Diamond','...#.../..###../.#####./#######/.#####./..###../...#...'],['Pine tree','...#.../..###../.#####./..###../.#####./#######/...#...'],
['Heart','.##.##./#######/#######/.#####./..###../...#...'],['Fish','..###.#/.######/#######/.######/..###.#'],['Bell','...#.../..###../.#####./.#####./.#####./#######/...#...'],['Umbrella','..###../.#####./#######/#######/...#.../...#.../...##..'],
['Teacup','#####../#######/#####.#/#######/.###...'],['Wreath','.####./######/##..##/##..##/######/.####.'],['Crown','#..#..#/##.#.##/#######/#######/#######'],['Big house','...#.../..###../.#####./#######/.#####./.#####./.#####.'],
['Basket','.#####./.#...#./#######/#######/.#####./.#####.'],['Butterfly','##...##/###.###/#######/.#####./###.###/##...##'],['Kitty','#.....#/##...##/#######/#######/#######/.#####.'],['Round quilt','.####./######/######/######/######/.####.'],
['Big cross','..###../..###../#######/#######/#######/..###../..###..'],['Big heart','.##.##./#######/#######/#######/.#####./..###../...#...'],['Apple','...##../...#.../.#####./#######/#######/#######/.#####.'],['Barn','.#####./#######/#######/#######/###.###/###.###'],
['Big star','...#.../..###../#######/#######/#######/.#####./##...##']].map(([n,g])=>({n,g:g.split('/'),a:g.split('#').length-1}));

// Cut a quilt into k joined pieces of nearly even size. Null when the cut is not nice.
function cut(sh,k){const w=sh.g[0].length,h=sh.g.length,b=[...sh.g.join('')].map(c=>c==='#'?-1:-2),near=i=>[i%w?i-1:-1,(i+1)%w?i+1:-1,i-w,i+w].filter(j=>j>=0&&j<w*h&&b[j]!==-2),cells=b.map((c,i)=>i).filter(i=>b[i]===-1);
 const avg=sh.a/k,big=Math.min(7,Math.ceil(avg+1)),small=Math.max(2,Math.floor(avg-1));
 for(let p=0;p<k;p++){const free=cells.filter(i=>b[i]===-1);if(!free.length)return null;
  // start in the tightest corner so nothing is left stranded
  const open=i=>near(i).filter(j=>b[j]===-1).length,m=Math.min(...free.map(open)),c=free.filter(i=>open(i)===m),want=p===k-1?free.length:small+R(big-small+1);if(want>big)return null;
  let mine=[c[R(c.length)]];b[mine[0]]=p;while(mine.length<want){const e=[...new Set(mine.flatMap(near).filter(j=>b[j]===-1))];if(!e.length)break;
   // like filling in: squares touching more of this piece are likelier, which gives chunky shapes
   const bag=e.flatMap(j=>Array(near(j).filter(q=>b[q]===p).length**2*2+(open(j)?0:4)).fill(j)),j=bag[R(bag.length)];b[j]=p;mine.push(j)}
  if(mine.length<small)return null}
 if(b.includes(-1))return null;
 return Array.from({length:h},(_,y)=>b.slice(y*w,y*w+w).map(c=>c<0?'.':'ABCDEFGHI'[c]).join('')).join('/')}
function look(t){const g=Q.read(t);g.at=g.p.map(()=>-1);const st={n:0},ans=Q.finish(g,g.at,60,st).length;return{t,g,ans,work:st.n}}
const key=p=>p.map(c=>c.join()).sort().join(';'),box=p=>[Math.max(...p.map(c=>c[0]))+1,Math.max(...p.map(c=>c[1]))+1];
function nice(g){return g.p.every(p=>{const [a,b]=box(p);return Math.max(a,b)<=4&&a*b<=p.length*2+1})&&new Set(g.p.map(key)).size>=g.p.length-1}
function make(sh,k,used){let best=null,sc=1e9,found=0;for(let t=0;t<20000&&found<60;t++){const c=cut(sh,k);if(!c||used.has(c))continue;const l=look(c);if(!nice(l.g))continue;found++;
  // few answers, but not a cruel search: the bigger quilts get a handful, so she isn't hunting for the only one
  const v=Math.max(0,l.ans-4-k)*2+Math.max(0,k-4-l.ans)*1.5+Math.log2(l.work+1)*(k>6?1.6:.6)+R(100)/50;if(v<sc){sc=v;best=l}}return best}

function check(LEVELS){const seen=new Set();let bad=0,ms=0,few=0;LEVELS.forEach((t,n)=>{for(const f of[0,1]){const g=Q.read(t,f);g.at=g.p.map(()=>-1);const q=process.hrtime.bigint(),a=Q.finish(g);ms=Math.max(ms,Number(process.hrtime.bigint()-q)/1e6);
  const area=g.p.reduce((x,p)=>x+p.length,0),okay=a.length&&Q.board(g,a[0]).every(c=>c!==-1)&&area===g.m.split('1').length-1&&g.w<=7&&g.h<=7&&g.p.length>=3&&g.p.length<=9;if(!okay){bad++;console.log('BAD',n,t)}if(!f&&Q.finish(g,g.at,5).length<5)few++}
  if(seen.has(t)){bad++;console.log('REPEAT',n)}seen.add(t)});
 console.log(`${LEVELS.length} levels, ${bad} bad, ${few} with fewer than 5 answers, slowest first answer ${ms.toFixed(1)} ms`);return bad}

if(process.argv[2]==='check'){const m={};new Function('m',fs.readFileSync(D+'levels.js','utf8')+';m.L=QUILTS')(m);process.exit(check(m.L)?1:0)}
const PLAN=[[3,12],[4,28],[5,40],[6,50],[7,50],[8,36],[9,24]],LEVELS=[],used=new Set();const last=[];
for(const [k,count] of PLAN){const lo=k===3?3:k===4?3.4:k<8?4:3.65,hi=k===3?5.4:k===4?5.1:5,fit=SHAPES.filter(q=>q.a/k>=lo&&q.a/k<=hi);let bag=[],got=[];
 for(let i=0,tries=0;i<count&&tries<999;tries++){if(!bag.length)bag=[...fit].sort((a,b)=>R(3)-1);const sh=bag.pop(),l=make(sh,k,used);if(!l)continue;used.add(l.t);got.push({...l,n:sh.n,a:sh.a,h:sh.a*.35+Math.log2(l.work)*1.2-Math.min(l.ans,8)*.3});i++}
 // gentle climb inside each group, never the same shape twice close together
 got.sort((a,b)=>a.h-b.h);const seq=[];while(got.length){let j=got.findIndex(q=>!last.slice(-4).includes(q.n+(q.n==='Patch'?q.g.w+'x'+q.g.h:'')));if(LEVELS.length+seq.length<8){const z=got.findIndex(q=>q.n==='Patch');if(z>=0)j=z}if(j<0)j=0;const q=got.splice(j,1)[0];last.push(q.n+(q.n==='Patch'?q.g.w+'x'+q.g.h:''));seq.push(q)}
 console.log(k,'pieces:',seq.length,'shapes',[...new Set(seq.map(q=>q.n))].join(', '),'| answers',seq.map(q=>q.ans).join(' '),'| work',seq.map(q=>q.work).join(' '));LEVELS.push(...seq.map(q=>q.t))}
// after the first few of a bigger size, a smaller quilt now and then is a rest
for(let i=59;i<LEVELS.length;i+=10){const t=LEVELS.splice(i-18,1)[0];LEVELS.splice(i,0,t)}
fs.writeFileSync(D+'levels.js','/* Made by tools/quilt_blocks_levels.js. Each letter is one piece; this is one way to fill the quilt. */\nconst QUILTS=`\n'+LEVELS.join('\n')+'`.trim().split(\'\\n\');\n');check(LEVELS);
