/* Calico prints, each a 96 x 96 tile that repeats without a seam. They differ in pattern as well as color. */
const FABRICS=(()=>{
 const T=96,dot=(c,x,y,a,b=a,r=0)=>{c.beginPath();c.ellipse(x,y,a,b,r,0,7);c.fill()},
 /* draw something at a spot and again wherever it runs over the edge of the tile */
 wrap=(c,x,y,f)=>{for(const dx of[-T,0,T])for(const dy of[-T,0,T])if(x+dx>-30&&x+dx<T+30&&y+dy>-30&&y+dy<T+30){c.save();c.translate(x+dx,y+dy);f(c);c.restore()}},
 bloom=(p,m,z=1,n=5)=>c=>{c.fillStyle=p;for(let j=0;j<n;j++){const a=j*6.283/n-1.57;dot(c,Math.cos(a)*7.5*z,Math.sin(a)*7.5*z,5.6*z)}c.fillStyle=m;dot(c,0,0,4.4*z)},
 leaf=(col,a,z=1)=>c=>{c.rotate(a);c.fillStyle=col;c.beginPath();c.moveTo(0,-13*z);c.quadraticCurveTo(10*z,-2*z,0,13*z);c.quadraticCurveTo(-10*z,-2*z,0,-13*z);c.fill()},
 heart=(col,z=1)=>c=>{c.fillStyle=col;c.beginPath();c.moveTo(0,11*z);c.bezierCurveTo(-20*z,-3*z,-9*z,-15*z,0,-6*z);c.bezierCurveTo(9*z,-15*z,20*z,-3*z,0,11*z);c.fill()},
 star=(col,z=1)=>c=>{c.fillStyle=col;c.beginPath();for(let i=0;i<10;i++){const a=i*.6283-1.57,r=(i%2?5:12)*z;c.lineTo(Math.cos(a)*r,Math.sin(a)*r)}c.fill()},
 gingham=(c,col)=>{c.fillStyle=col;c.globalAlpha=.5;for(let i=0;i<2;i++){c.fillRect(i*48,0,24,T);c.fillRect(0,i*48,T,24)}c.globalAlpha=1},
 half=(f,g=f)=>c=>{wrap(c,24,24,f);wrap(c,72,72,g)};
 /* name, color, print */
 return[
 ['coral with dots','#e8604c',c=>{c.fillStyle='#fff3e2';for(const [x,y] of[[16,16],[48,16],[80,16],[0,48],[32,48],[64,48],[96,48],[16,80],[48,80],[80,80]])dot(c,x,y,5.6)}],
 ['blue gingham','#eaf4ff',c=>gingham(c,'#2468bd')],
 ['yellow with daisies','#ffcf4d',half(bloom('#fff','#d8611f',1.45,7))],
 ['green with leaves','#2f8f62',half(c=>sprig(c,.5),c=>sprig(c,-.5))],
 ['purple stripes','#8a5cc4',c=>{for(let i=0;i<3;i++){c.fillStyle='#e9d8ff';c.fillRect(i*32+4,0,10,T);c.fillStyle='#c9a3f0';c.fillRect(i*32+20,0,3,T)}}],
 ['pink with hearts','#ffb9cd',half(heart('#c62b62',1.25))],
 ['navy with stars','#2b4377',c=>{half(star('#ffe08a',1.2))(c);c.fillStyle='#b9cdf5';dot(c,72,24,3.4);dot(c,24,72,3.4)}],
 ['red plaid','#c5383f',c=>{c.fillStyle='rgba(90,10,25,.42)';c.fillRect(0,30,T,36);c.fillRect(30,0,36,T);c.fillStyle='#ffe3b0';c.fillRect(0,8,T,4);c.fillRect(8,0,4,T);c.fillStyle='rgba(255,227,176,.75)';c.fillRect(0,46,T,4);c.fillRect(46,0,4,T)}],
 ['teal zigzag','#1a9a98',c=>{c.strokeStyle='#d9fbf2';c.lineWidth=8;c.lineJoin='miter';for(let y=-24;y<=T+24;y+=32){c.beginPath();for(let i=-1;i<=9;i++)c.lineTo(i*12,y+(i%2?12:0));c.stroke()}}],
 ['orange diamonds','#f39231',c=>{c.fillStyle='#ffe6bd';for(const [x,y] of[[0,0],[48,0],[96,0],[24,48],[72,48],[0,96],[48,96],[96,96]]){c.beginPath();c.moveTo(x,y-19);c.lineTo(x+11,y);c.lineTo(x,y+19);c.lineTo(x-11,y);c.fill()}}],
 ['cocoa with roses','#8a5a3c',half(c=>{c.fillStyle='#8fc489';dot(c,-15,7,8,4,.5);dot(c,15,7,8,4,-.5);c.fillStyle='#ff9db0';dot(c,0,0,12);c.strokeStyle='#b8324f';c.lineWidth=2.6;c.lineCap='round';c.beginPath();c.arc(0,0,7.5,.4,4.6);c.stroke();c.beginPath();c.arc(1,0,3.2,3.4,7.6);c.stroke()})],
 ['mint with cross stitch','#a8dfc0',c=>{c.strokeStyle='#1d6b57';c.lineWidth=5;c.lineCap='round';for(const [x,y] of[[24,24],[72,24],[24,72],[72,72]]){c.beginPath();c.moveTo(x-8,y-8);c.lineTo(x+8,y+8);c.moveTo(x+8,y-8);c.lineTo(x-8,y+8);c.stroke()}}]];
 function sprig(c,a){c.rotate(a);c.strokeStyle='#d3f3ae';c.lineWidth=2.8;c.lineCap='round';c.beginPath();c.moveTo(0,-8);c.lineTo(0,19);c.stroke();for(const [x,y,t] of[[0,-13,0],[-9,-1,-.95],[9,-1,.95],[-9,11,-.95],[9,11,.95]]){c.save();c.translate(x,y);leaf('#d3f3ae',t,.72)(c);c.restore()}}
})();
/* The print as a brush for a canvas whose squares are z wide */
const cloth={};function fabric(c,k,z){if(!cloth[k]){const t=document.createElement('canvas');t.width=t.height=96;const q=t.getContext('2d');q.fillStyle=FABRICS[k][1];q.fillRect(0,0,96,96);FABRICS[k][2](q);cloth[k]=t}
 const p=c.createPattern(cloth[k],'repeat');p.setTransform(new DOMMatrix().scale(z/96));return p}
/* The outside edge of a set of squares, as an SVG path with round corners, drawn "inn" inside the true edge (or outside it when negative).
   Every edge is walked with the cloth on its right; where two squares only touch at a corner, the walk stays with its own square. */
function edge(cells,z,inn,r){const has=new Set(cells.map(c=>c.join())),is=(x,y)=>has.has(x+','+y),E=new Map(),D=[[1,0],[0,1],[-1,0],[0,-1]];
 const add=(x,y,d)=>E.set([x,y,d].join(),1);for(const [x,y] of cells){if(!is(x,y-1))add(x,y,0);if(!is(x+1,y))add(x+1,y,1);if(!is(x,y+1))add(x+1,y+1,2);if(!is(x-1,y))add(x,y+1,3)}
 let out='';while(E.size){const go=E.keys().next().value,c=[];let k=go;do{E.delete(k);let [x,y,d]=k.split(',').map(Number);x+=D[d][0];y+=D[d][1];
   const n=[(d+1)%4,d,(d+3)%4].find(q=>{const t=[x,y,q].join();return t===go||E.has(t)});
   if(n!==d){const a=D[(d+1)%4],b=D[(n+1)%4];c.push([x*z+(a[0]+b[0])*inn,y*z+(a[1]+b[1])*inn])}k=[x,y,n].join()}while(k!==go);
  c.forEach((p,i)=>{const a=c[(i+c.length-1)%c.length],b=c[(i+1)%c.length],t=q=>{const l=Math.hypot(q[0]-p[0],q[1]-p[1]),m=Math.min(r,l/2)/(l||1);return(p[0]+(q[0]-p[0])*m).toFixed(1)+' '+(p[1]+(q[1]-p[1])*m).toFixed(1)};out+=(i?'L':'M')+t(a)+'Q'+p[0].toFixed(1)+' '+p[1].toFixed(1)+' '+t(b)});out+='Z'}
 return out}
