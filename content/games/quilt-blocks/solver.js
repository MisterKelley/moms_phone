/* Block fitting, shared by the game and tools/quilt_blocks_levels.js.
   A level is g = {w, h, m: '1' for every quilt square, p: pieces as [x,y] squares, at: where each piece's box corner is (y*w+x), or -1 in the tray}. */
const Quilt={
 /* squares a piece covers at a spot, or null if it would leave the quilt */
 cover(g,i,at){const X=at%g.w,Y=at/g.w|0,o=[];for(const [x,y] of g.p[i]){const a=X+x,b=Y+y;if(at<0||a>=g.w||b>=g.h||g.m[b*g.w+a]!=='1')return null;o.push(b*g.w+a)}return o},
 /* which piece is on each square: -1 empty, -2 not part of the quilt; null if two pieces overlap */
 board(g,at=g.at){const b=[...g.m].map(c=>c==='1'?-1:-2);for(let i=0;i<at.length;i++)if(at[i]>=0){const o=Quilt.cover(g,i,at[i]);if(!o||o.some(c=>b[c]!==-1))return null;o.forEach(c=>b[c]=i)}return b},
 fits(g,i,at){const o=Quilt.cover(g,i,at);if(!o)return false;const b=Quilt.board(g,g.at.map((a,j)=>j===i?-1:a));return o.every(c=>b[c]===-1)},
 /* Every way (up to max) to finish from these places. The first empty square in reading order must hold the first square of some piece,
    so this looks at everything: no answer really means there is no answer. */
 finish(g,at=g.at,max=1,stat={n:0}){const b=Quilt.board(g,at),out=[];if(!b)return out;const now=[...at],N=g.p.length,W=g.w;
  const first=g.p.map(p=>p.reduce((a,c)=>c[1]<a[1]||c[1]===a[1]&&c[0]<a[0]?c:a)),key=g.p.map(p=>p.map(c=>c.join()).sort().join(';'));
  const go=s=>{while(s<b.length&&b[s]!==-1)s++;if(s===b.length){if(now.every(a=>a>=0))out.push([...now]);return}
   const seen=new Set();for(let i=0;i<N&&out.length<max;i++){if(now[i]>=0||seen.has(key[i]))continue;seen.add(key[i]);stat.n++;
    const X=s%W-first[i][0],Y=(s/W|0)-first[i][1];if(X<0||Y<0)continue;const o=Quilt.cover(g,i,Y*W+X);if(!o||o.some(c=>b[c]!==-1))continue;
    o.forEach(c=>b[c]=i);now[i]=Y*W+X;go(s+1);now[i]=-1;o.forEach(c=>b[c]=-1)}};
  go(0);return out},
 /* Fewest pieces to take back so the rest can be finished; the latest ones first when there is a choice */
 wrong(g,order=[]){const on=g.at.map((a,i)=>i).filter(i=>g.at[i]>=0).sort((a,b)=>order.indexOf(b)-order.indexOf(a));
  const pick=(k,from,got)=>{if(!k){const at=g.at.map((a,i)=>got.includes(i)?-1:a);return Quilt.finish(g,at).length?got:null}
   for(let j=from;j<on.length;j++){const r=pick(k-1,j+1,[...got,on[j]]);if(r)return r}return null};
  for(let k=0;k<=on.length;k++){const r=pick(k,0,[]);if(r)return r}return null},
 /* 'AAB/.BB' to a level; the letters are one way it can be filled */
 read(s,flip){const r=s.split('/').map(l=>flip?[...l].reverse().join(''):l),w=r[0].length,q={};r.forEach((l,y)=>[...l].forEach((c,x)=>{if(c!=='.')(q[c]=q[c]||[]).push([x,y])}));
  return{w,h:r.length,m:r.join('').replace(/[^.]/g,'1').replace(/\./g,'0'),p:Object.keys(q).sort().map(k=>{const a=Math.min(...q[k].map(c=>c[0])),b=Math.min(...q[k].map(c=>c[1]));return q[k].map(([x,y])=>[x-a,y-b])})}}
};
if(typeof module!=='undefined')module.exports=Quilt;
