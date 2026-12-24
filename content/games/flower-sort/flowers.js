/* Ten flower heads on a 100 x 110 face. The rose is the one from Garden Tiles; the rest are drawn to match.
   Every kind has its own outline as well as its own color. */
const FLOWERS=(()=>{
HUES.pch=['#fff6f0','#ffbfae','#c25a48'];HUES.crm=['#ffffff','#fff8e2','#b9a466'];
const turn=(n,d,k,o=0)=>Array.from({length:n},(_,i)=>F(d,k,`transform="rotate(${i*360/n+o} 50 55)"`)).join('');
/* a fan with a pinked edge, for the carnation */
const frill=(r,n,cut,a0,a1,k)=>F('M50 82'+Array.from({length:n*2+1},(_,i)=>{const a=(a0+(a1-a0)*i/(n*2))*Math.PI/180,q=r-(i%2?0:cut);return`L${(50+Math.cos(a)*q).toFixed(1)} ${(62+Math.sin(a)*q*.98).toFixed(1)}`}).join('')+'z',k);
const floret=(x,y,t)=>`<g transform="translate(${x} ${y}) rotate(${t})">`+[0,90,180,270].map(a=>`<ellipse cx="0" cy="-9.500" rx="9.500" ry="10" fill="url(#teal)" stroke="#0b6a70" stroke-width="2.200" transform="rotate(${a})"/>`).join('')+'<circle r="4.600" fill="#fff6c9" stroke="#0b6a70" stroke-width="1.500"/></g>';
const ART2=[
['roses',ART.rose],['sunflowers',ring(12,32,7.500,15,'yel')+ring(12,25,7.500,14,'yel',15)+C(50,55,22,'brn')+'<g fill="#ffcf70" opacity=".85">'+[[50,55],[42,48],[52,44],[61,51],[60,62],[49,66],[40,59]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="2.600"/>`).join('')+'</g>'],
['daisies',turn(12,'M50 55C40 40 38 12 50 8C62 12 60 40 50 55z','wht')+C(50,55,15,'yel')+G1(45,49,5,3)],
['tulips',F('M50 104Q18 100 8 62q34 6 42 42z','grn')+F('M50 104q32-4 42-42q-34 6-42 42z','grn')+F('M16 14l18 13 16-21 16 21 18-13q10 62-34 68T16 14z','pnk')+F('M50 6l15 25q4 32-15 50q-19-18-15-50z','pnk')+G1(44,34,3.500,11,10)],
['bluebells',L('M50 24Q50 8 70 7','#2f8f3c',6)+L('M42 82l-3 16M58 82l3 16M50 82v19','#d98e00',4)+C(39,98,4,'yel')+C(61,98,4,'yel')+C(50,102,4,'yel')+F('M50 18q25 3 27 34q2 18 19 24q-5 16-21 8q-11 13-25 3q-14 10-25-3q-16 8-21-8q17-6 19-24q2-31 27-34z','blu')+L('M38 34q-4 20-10 38M62 34q4 20 10 38M50 32v44','#12479c',3)+F('M32 30q2-14 18-14t18 14q-9 5-18-2q-9 7-18 2z','grn')+G1(36,44,3.500,9,14)],
['pansies',C(33,33,25,'pur',24)+C(67,33,25,'pur',24)+C(23,62,20,'pur',19)+C(77,62,20,'pur',19)+C(50,79,28,'yel',22)+F('M50 60q-26-14-34 2q14 12 34-2zM50 60q26-14 34 2q-14 12-34-2zM50 60q-17 14-9 27q9-4 9-9q0 5 9 9q8-13-9-27z','pur')+C(50,59,6.500,'yel')+G1(28,22,7,4)],
['lilies',turn(3,'M50 57C26 44 32 18 50 4C68 18 74 44 50 57z','org',60)+turn(3,'M50 57C26 44 32 18 50 4C68 18 74 44 50 57z','org')+[0,120,240].map(a=>`<g transform="rotate(${a} 50 55)" fill="#9c2f0a"><circle cx="45" cy="27" r="2.300"/><circle cx="55" cy="27" r="2.300"/><circle cx="50" cy="19" r="2.300"/></g>`+L('M50 55V37','#fff3a0',3.500).replace('/>',` transform="rotate(${a+30} 50 55)"/>`)+`<ellipse cx="50" cy="35" rx="5.500" ry="3.600" fill="#7a2a10" transform="rotate(${a+30} 50 55)"/>`).join('')+C(50,55,5,'grn')],
['hydrangeas',C(50,55,38,'teal')+[0,60,120,180,240,300].map(a=>floret(50+Math.sin(a*Math.PI/180)*30,55-Math.cos(a*Math.PI/180)*30,a+20)).join('')+floret(50,55,45)],
['carnations',F('M37 74h26q3 20-6 32H43q-9-12-6-32z','grn')+frill(52,9,8,-207,27,'pch')+frill(41,8,7,-202,22,'pch')+frill(30,6,6,-196,16,'pch')+frill(17,4,4,-190,10,'pch')],
['callas',F('M50 104C2 92 2 42 22 22Q34 40 50 46Q66 40 80 22C98 42 98 92 50 104z','grn')+L('M50 98Q24 84 20 48M50 98q26-14 30-50','#1c6a30',3)+F('M42 98Q34 72 22 56Q8 30 32 14Q54 0 74 14Q88 22 90 8Q98 44 70 62Q58 76 56 98q-7 5-14 0z','crm')+F('M32 46Q22 26 44 20Q66 16 72 30Q74 48 50 56Q38 58 32 46z','crm')+F('M44 56Q42 28 53 21Q62 24 56 56Q50 62 44 56z','yel')+G1(24,40,3,9,6)]];
const extra=['pch','crm'].map(k=>`<radialGradient id="${k}" cx=".34" cy=".26" r=".85"><stop offset="0" stop-color="${HUES[k][0]}"/><stop offset=".48" stop-color="${HUES[k][1]}"/><stop offset="1" stop-color="${k==='crm'?'#d9cfa8':HUES[k][2]}"/></radialGradient>`).join('');
return{names:ART2.map(a=>a[0]),defs:HUEDEFS+extra+ART2.map((a,i)=>`<symbol id="fl${i}" viewBox="0 3 100 104">${a[1]}</symbol>`).join('')}})();
