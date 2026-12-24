/* Shared by the card games and the Games page: painted scenery, verses, sounds, dialogs and moving around.
   Garden Tiles has its own copy of the scenery inside it. */
const $=i=>document.getElementById(i),calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
/* Inside the Moms Phone app, Home goes to the phone's home screen; in a browser it goes to the Games page */
const APP=location.hostname==='moms-phone.invalid',goHome=()=>{location.href=APP?'https://moms-phone.invalid/exit':'../index.html'};
/* ---------- Painted scenery: drawn once on a canvas each time the scene changes ---------- */
const SCENES=[
{name:'Mountain meadow',sky:['#3f8fe0','#9fd4f7','#ffe9c4'],sun:[.74,.3,'#fff6d0'],cloud:['#ffffff','#c9ddf3'],peaks:['#9db6de','#6d8cc2','#ffffff'],hills:['#8fc7a4','#5fae72','#3f9150'],trees:['pine','#2c7350','#174c3c'],ground:['#8fd05a','#3c8a3c'],flowers:['#ffffff','#ffd45e','#ff86a8','#b98cf0']},
{name:'Quiet seaside',sky:['#2f9be4','#93dcf5','#fdf3d3'],sun:[.25,.24,'#fffbe0'],cloud:['#ffffff','#d6ebf7'],hills:['#7fbfb2','#4f9f8c'],water:['#1f9ec2','#7fe0d6'],trees:0,ground:['#fbe6b4','#e2b878'],flowers:['#ff7f8f','#ffffff','#ffb14a'],beach:1},
{name:'Autumn river',sky:['#f09a4a','#ffcf86','#fff0c8'],sun:[.3,.32,'#fffbe0'],cloud:['#fff4dc','#f6c48e'],peaks:['#d9a6a0','#b57d86','#fff3e6'],hills:['#e2a552','#c97a38'],water:['#3e93a2','#a9dccb'],trees:['round','#e8892f','#b3452a'],ground:['#e3b04b','#9a5a2a'],flowers:['#fff0b8','#e5512f','#ffd45e']},
{name:'Lavender hills',sky:['#7a6fd8','#f2a7c3','#ffe3b8'],sun:[.62,.36,'#fff2cf'],cloud:['#ffe9ef','#d69ccb'],hills:['#a99be0','#8877cf','#6d8f6c'],trees:['round','#4f8f6a','#2b5f55'],ground:['#a689e6','#5a3f9e'],flowers:['#d9c2ff','#b48cf5','#8a5fdc','#ffffff']},
{name:'Snowy pines',sky:['#3d74b8','#a8d0ef','#fbe4e4'],sun:[.7,.28,'#fffaf0'],cloud:['#ffffff','#cfdcf0'],peaks:['#a9bfe2','#7892c6','#ffffff'],hills:['#dfeafa','#c3d6f0'],trees:['pine','#2f6f6a','#1d4a52',1],ground:['#ffffff','#b9cfec'],flowers:['#ffffff'],snow:1},
{name:'Moonlit lake',sky:['#14265e','#3d5aa8','#a58fd0'],sun:[.7,.2,'#fffbe6'],cloud:['#8fa2dc','#5a6cb4'],peaks:['#5a70b4','#3a4c8e','#cfd9ff'],hills:['#33508a','#28406f'],water:['#24407f','#7f9be0'],trees:['pine','#1f3f5c','#132a44'],ground:['#3d7a6a','#173f46'],flowers:['#fff3a0','#cfe0ff','#ffb8d8'],stars:1}];
let painted='';
function paint(si){
 const cv=$('scene'),d=Math.min(devicePixelRatio||1,2),W=innerWidth,H=innerHeight,key=[si,W,H].join();if(key===painted||!W)return;painted=key;
 cv.width=W*d;cv.height=H*d;const c=cv.getContext('2d');c.scale(d,d);
 let s=si*977+13;const r=(a=1,b=0)=>{s=(s*16807)%2147483647;return b+(a-b)*(s/2147483647)};for(let i=0;i<5;i++)r();
 const o=SCENES[si],k=Math.max(W/400,H/850,.7);
 const lin=(y0,y1,...cs)=>{const g=c.createLinearGradient(0,y0,0,y1);cs.forEach((q,i)=>g.addColorStop(i/(cs.length-1||1),q));return g};
 const dot=(x,y,a,b=a)=>{c.beginPath();c.ellipse(x,y,a,b,0,0,7);c.fill()};
 c.fillStyle=lin(0,H*.6,...o.sky);c.fillRect(0,0,W,H);
 if(o.stars){c.fillStyle='#fff';for(let i=0;i<110;i++){c.globalAlpha=r(1,.3);dot(r(W),r(H*.42),r(1.7,.5))}c.globalAlpha=1}
 const [sx,sy,sc]=o.sun,gx=sx*W,gy=sy*H,gl=c.createRadialGradient(gx,gy,8*k,gx,gy,210*k);
 gl.addColorStop(0,sc);gl.addColorStop(.17,sc+'cc');gl.addColorStop(.4,sc+'44');gl.addColorStop(1,sc+'00');c.fillStyle=gl;c.fillRect(0,0,W,H);c.fillStyle=sc;dot(gx,gy,34*k);
 const cloud=(x,y,w)=>{const p=Array.from({length:9},(_,i)=>{const t=i/8,m=Math.sin(t*3.14);return[x+(t-.5)*w,y-m*w*.13*r(1.2,.6),w*(.06+.11*m)*r(1.15,.85)]});
  c.save();c.beginPath();c.rect(x-w,y-w,w*2,w+w*.035);c.clip();c.fillStyle=o.cloud[1];p.forEach(q=>dot(q[0],q[1]+w*.035,q[2]*1.04));c.fillStyle=lin(y-w*.3,y+w*.06,o.cloud[0],o.cloud[0],o.cloud[1]);p.forEach(q=>dot(q[0]-w*.012,q[1]-w*.01,q[2]));c.restore()};
 c.globalAlpha=o.stars?.55:.95;cloud(W*.2,H*.16,150*k);cloud(W*.86,H*.1,170*k);cloud(W*.52,H*.27,120*k);cloud(W*.02,H*.33,190*k);c.globalAlpha=1;
 /* mountains: a light side, a shadow side and snow that follows the ridge */
 const peak=(x,b,w,h)=>{const n=7,j=(sg)=>Array.from({length:n+1},(_,i)=>{const t=i/n;return[x+sg*(t*w+(i&&i<n?r(w*.05,-w*.05):0)),b-h*(1-t)**1.12+(i&&i<n?r(h*.03,-h*.03):0)]});
  const A=j(-1),B=j(1),mid=Array.from({length:n},(_,i)=>[x+r(w*.12,-w*.04)*(i%2?1:-.4)+i*w*.02,b-h*(1-(i+1)/n)]);
  const poly=(pts,f)=>{c.fillStyle=f;c.beginPath();pts.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.closePath();c.fill()};
  poly([...A,...B.slice(1).reverse()],lin(b-h,b,o.peaks[0],o.sky[2]));poly([B[0],...B.slice(1),[x+w*.14,b],...mid.slice().reverse()],lin(b-h,b,o.peaks[1],o.peaks[0]));
  const z=(q,t)=>q.slice(0,t),zig=(a,e)=>Array.from({length:6},(_,i)=>{const t=(i+1)/7;return[a[0]+(e[0]-a[0])*t,a[1]+(e[1]-a[1])*t+(i%2?-1:1)*h*.07]});
  poly([...z(A,4),...zig(A[3],mid[1]),mid[1],mid[0]],o.peaks[2]);c.globalAlpha=.6;poly([B[0],...z(B,4).slice(1),...zig(B[3],mid[1]),mid[1],mid[0]],o.peaks[2]);c.globalAlpha=1};
 if(o.peaks){peak(W*.06,H*.56,190*k,215*k);peak(W*.95,H*.56,200*k,250*k);peak(W*.5,H*.57,240*k,320*k)}
 const wave=(y,a)=>{const p=[r(6),r(6),r(6)];return x=>y+a*(Math.sin(x/(150*k)+p[0])*.6+Math.sin(x/(67*k)+p[1])*.28+Math.sin(x/(29*k)+p[2])*.1)};
 const land=(f,g)=>{c.fillStyle=g;c.beginPath();c.moveTo(0,H);for(let x=0;x<=W+6;x+=6)c.lineTo(x,f(x));c.lineTo(W+6,H);c.fill()};
 const pine=(x,y,h)=>{const [,l,q,sn]=o.trees;c.fillStyle='#4a3428';c.fillRect(x-h*.025,y-h*.12,h*.05,h*.14);for(let i=0;i<6;i++){const t=i/6,w=h*(.23-.032*i),yy=y-h*.1-h*.88*t*.86,hh=h*.27;
   for(const [sg,f] of [[-1,l],[1,q]]){c.fillStyle=f;c.beginPath();c.moveTo(x,yy-hh);c.quadraticCurveTo(x+sg*w*.4,yy-hh*.25,x+sg*w,yy);c.lineTo(x+sg*w*.6,yy-hh*.06);c.lineTo(x+sg*w*.45,yy+hh*.1);c.lineTo(x,yy-hh*.02);c.fill()}
   if(sn){c.fillStyle='#fff';c.beginPath();c.moveTo(x,yy-hh);c.quadraticCurveTo(x-w*.4,yy-hh*.25,x-w,yy);c.quadraticCurveTo(x-w*.45,yy-hh*.22,x-w*.1,yy-hh*.42);c.quadraticCurveTo(x+w*.3,yy-hh*.25,x+w*.62,yy-hh*.12);c.quadraticCurveTo(x+w*.3,yy-hh*.4,x,yy-hh);c.fill()}}};
 const leafy=(x,y,h)=>{const [,l,q]=o.trees;c.strokeStyle='#5b3a26';c.lineWidth=h*.07;c.beginPath();c.moveTo(x,y);c.quadraticCurveTo(x+h*.03,y-h*.3,x-h*.02,y-h*.55);c.stroke();
   for(const [f,n,sz,ox] of [[q,26,.13,.03],[l,30,.1,-.02],[o.sun[2],12,.035,-.07]]){c.fillStyle=f;c.globalAlpha=f===o.sun[2]?.35:1;for(let i=0;i<n;i++){const a=r(6.28),m=Math.sqrt(r())*h*.3;dot(x+Math.cos(a)*m*1.1+ox*h,y-h*.68+Math.sin(a)*m*.85+ox*h,h*sz*r(1.1,.6))}}c.globalAlpha=1};
 const tree=(...a)=>o.trees[0]==='pine'?pine(...a):leafy(...a);
 o.hills.forEach((h,i)=>{const y=H*(.5+.055*i),f=wave(y,22*k);land(f,lin(y-22*k,y+H*.12,h,o.hills[i+1]||h));if(o.trees&&i){for(let n=0;n<13;n++){const x=r(W);tree(x,f(x)+3,(26+i*16)*k*r(1.2,.8))}}});
 if(o.water){const y=H*(o.beach?.5:.62);c.fillStyle=lin(y,H*.86,...o.water);c.fillRect(0,y,W,H-y);c.lineCap='round';for(let i=0;i<150;i++){const t=r(),yy=y+t*t*H*.28,nr=r()<.45;c.strokeStyle=nr?sc:'#ffffff';c.globalAlpha=nr?.55:.28;c.lineWidth=(.7+t*2)*k;const x=nr?gx+r(70,-70)*(.4+t)*k:r(W),l=(6+t*34)*k;c.beginPath();c.moveTo(x-l/2,yy);c.quadraticCurveTo(x,yy-2*k,x+l/2,yy);c.stroke()}c.globalAlpha=1}
 const gy0=H*(o.beach?.8:o.water?.79:.66),g=wave(gy0,20*k);
 if(o.beach){c.save();c.translate(0,-9*k);land(g,'#ffffffcc');c.restore();
  const bx=W*.78,by=H*.555;c.fillStyle='#fff';c.beginPath();c.moveTo(bx,by-62*k);c.quadraticCurveTo(bx+40*k,by-26*k,bx+36*k,by-6*k);c.lineTo(bx,by-6*k);c.fill();c.fillStyle='#ff7f6a';c.beginPath();c.moveTo(bx-4*k,by-54*k);c.quadraticCurveTo(bx-28*k,by-24*k,bx-26*k,by-6*k);c.lineTo(bx-4*k,by-6*k);c.fill();c.fillStyle='#a8492f';c.beginPath();c.moveTo(bx-34*k,by-2*k);c.lineTo(bx+42*k,by-2*k);c.quadraticCurveTo(bx+30*k,by+14*k,bx+18*k,by+13*k);c.lineTo(bx-16*k,by+13*k);c.fill()}
 land(g,lin(gy0-16*k,H,...o.ground));
 if(o.trees){tree(W*.04,g(W*.04)+24*k,(o.trees[0]==='pine'?230:250)*k);tree(W*.97,g(W*.97)+30*k,(o.trees[0]==='pine'?270:290)*k);tree(W*.17,g(W*.17)+14*k,130*k)}
 if(!o.beach&&!o.snow){c.lineCap='round';for(let i=0;i<1500;i++){const t=(i/1500)**.8,x=r(W+20,-10),y=g(x)+t*(H-gy0+20)+4,l=(5+t*22)*k*r(1.2,.7);c.strokeStyle=r()<.5?o.ground[0]:o.ground[1];c.globalAlpha=.65;c.lineWidth=(.8+t*1.8)*k;c.beginPath();c.moveTo(x,y);c.quadraticCurveTo(x+l*.1,y-l*.6,x+r(l*.5,-l*.5),y-l);c.stroke()}c.globalAlpha=1}
 const nf=o.beach?26:o.snow?90:190;for(let i=0;i<nf;i++){const t=(i/nf)**.9,x=r(W),y=g(x)+8*k+t*(H-gy0-6),z=(1.3+t*4.6)*k*r(1.2,.8),f=o.flowers[Math.floor(r(o.flowers.length))];
  if(o.snow){c.globalAlpha=.8;c.fillStyle='#fff';dot(x,y,z*.5);continue}
  c.fillStyle='#00000022';dot(x+z*.4,y+z*.7,z*1.1,z*.5);c.fillStyle=f;for(let j=0;j<5;j++){const a=j*1.257+t*9;dot(x+Math.cos(a)*z*.75,y+Math.sin(a)*z*.62,z*.62,z*.55)}c.fillStyle=f==='#ffd45e'||f==='#fff3a0'?'#e08a1c':'#ffd45e';dot(x,y,z*.42)}
 if(o.snow){c.fillStyle='#fff';for(let i=0;i<120;i++){c.globalAlpha=r(.95,.4);dot(r(W),r(H),r(2.8,.9)*k)}}
 c.globalAlpha=1;
}

/* ---------- Verses (King James Version, public domain) ---------- */
const VERSES=[
['Psalm 118:24','This is the day','which the LORD hath made;','we will rejoice and be glad in it.'],
['Psalm 119:105','Thy word is a lamp','unto my feet,','and a light unto my path.'],
['Philippians 4:13','I can do all things','through Christ','which strengtheneth me.'],
['1 Peter 5:7','Casting all your care','upon him;','for he careth for you.'],
['Psalm 23:1','The LORD','is my shepherd;','I shall not want.'],
['Proverbs 3:5','Trust in the LORD','with all thine heart;','and lean not unto thine own understanding.'],
['Psalm 56:3','What time','I am afraid,','I will trust in thee.'],
['Psalm 136:1','O give thanks unto the LORD;','for he is good:','for his mercy endureth for ever.']];


/* ---------- Drawing helpers: shaded shapes on a 100 x 110 face ---------- */
const HUES={red:['#ff8f86','#e5273a','#9c0f2a'],pnk:['#ffd0e2','#f5669f','#b92668'],org:['#ffc978','#fb8a1e','#c9520a'],yel:['#fff3a0','#ffc91f','#d98e00'],grn:['#a9e56f','#46a83c','#1c6a30'],teal:['#9df0e2','#1fb0a6','#0b6a70'],blu:['#a5dcff','#2f86e0','#12479c'],pur:['#dcb5ff','#8d4bd0','#51218f'],brn:['#dca56c','#9a5a2b','#5a2e12'],wht:['#ffffff','#f3f3fa','#bcc6dc']};
const HUEDEFS=Object.entries(HUES).map(([k,c])=>`<radialGradient id="${k}" cx=".34" cy=".26" r=".85"><stop offset="0" stop-color="${c[0]}"/><stop offset=".48" stop-color="${c[1]}"/><stop offset="1" stop-color="${c[2]}"/></radialGradient>`).join('');
const F=(d,k,x='')=>`<path d="${d}" fill="url(#${k})" stroke="${HUES[k][2]}" stroke-width="2.5" stroke-linejoin="round" ${x}/>`;
const C=(x,y,r,k,ry=r,a='')=>`<ellipse cx="${x}" cy="${y}" rx="${r}" ry="${ry}" fill="url(#${k})" stroke="${HUES[k][2]}" stroke-width="2.5" ${a}/>`;
const G1=(x,y,a,b,t=-30)=>`<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" fill="#fff" opacity=".7" transform="rotate(${t} ${x} ${y})"/>`;
const L=(d,c,w=4)=>`<path d="${d}" stroke="${c}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const ring=(n,d,rx,ry,k,o=0)=>Array.from({length:n},(_,i)=>C(50,55-d,rx,k,ry,`transform="rotate(${i*360/n+o} 50 55)"`)).join('');
const ART={
rose:F('M50 100Q18 98 12 74q24-4 38 26zM50 100q32-2 38-26q-24-4-38 26z','grn')+C(50,48,38,'red')+L('M18 54q4 26 32 28q28-2 32-28M26 40q2 30 26 30q22-2 22-26q-2-22-24-22q-18 2-16 20q4 16 18 14q12-2 10-14q-4-8-12-4','#8a0b24',4.5)+G1(32,26,9,4),
bluebird:F('M6 78l22-20q2-34 34-38q24 0 26 22l10 6-11 6q-3 40-41 40q-14 0-22-10z','blu')+F('M40 88q-6-12 6-20q20 4 38-12q-2 36-44 32z','org')+F('M26 66q8-22 36-14q-6 26-36 14z','blu')+'<circle cx="70" cy="38" r="6" fill="#fff"/><circle cx="71.500" cy="38" r="3.600" fill="#152238"/>'+F('M86 42l13 6-13 6z','yel'),
sunflower:ring(10,30,8,17,'yel')+ring(10,24,7,14,'org',18)+C(50,55,18,'brn')+'<g fill="#ffcf70" opacity=".8"><circle cx="44" cy="49" r="2"/><circle cx="53" cy="47" r="2"/><circle cx="58" cy="55" r="2"/><circle cx="48" cy="57" r="2"/><circle cx="54" cy="64" r="2"/><circle cx="43" cy="63" r="2"/></g>',
tulip:L('M50 60V104','#2f8f3c',6)+F('M50 102Q22 100 16 66q28 6 34 36z','grn')+F('M50 102q28-2 34-36q-28 6-34 36z','grn')+F('M22 16l16 12 12-20 12 20 16-12q8 50-28 50T22 16z','pnk')+F('M50 8l13 22q3 24-13 36q-16-12-13-36z','pnk')+G1(45,34,3,10,10)};

/* ---------- Sound: soft taps and chimes, only after a touch ---------- */
let ac;const chime=(on,...fs)=>{if(!on)return;try{ac=ac||new(window.AudioContext||window.webkitAudioContext)();ac.resume();fs.forEach((f,i)=>[1,2.76].forEach((m,j)=>{const o=ac.createOscillator(),g=ac.createGain(),t=ac.currentTime+i*.085,e=j?.12:.42;o.type='sine';o.frequency.value=f*m;g.gain.setValueAtTime(j?.035:.13,t);g.gain.exponentialRampToValueAtTime(.001,t+e);o.connect(g).connect(ac.destination);o.start(t);o.stop(t+e)}))}catch(e){}};
const PETAL=['#ff86a8','#ffd45e','#fff','#9df0e2','#ff9270'];
function burst(x,y,n,far){if(calm)return;for(let i=0;i<n;i++){const e=document.createElement('div');e.className='spark';e.style.cssText=`left:${x-6}px;top:${y-6}px;background:${PETAL[i%5]}`;document.body.append(e);const a=Math.random()*6.28,d=far*(.4+Math.random()*.6);
 e.animate([{transform:'scale(.4)',opacity:1},{transform:`translate(${Math.cos(a)*d}px,${Math.sin(a)*d+far*.35}px) rotate(${Math.random()*500}deg) scale(1.2)`,opacity:0}],{duration:500+far*3,easing:'cubic-bezier(.1,.7,.4,1)'}).onfinish=()=>e.remove()}}
/* ---------- Dialogs ---------- */
function sheet(html,acts){$('sheet').innerHTML=html+acts.map(([l],i)=>`<button class="big${i?' plain':''}" data-a="${i}">${l}</button>`).join('');$('veil').hidden=false;
 $('sheet').querySelectorAll('[data-a]').forEach(b=>b.onclick=()=>{$('veil').hidden=true;acts[b.dataset.a][1]()});$('sheet').querySelector('.big').focus({preventScroll:true})}
const toggle=(id,t,d,on)=>`<button class="opt" role="switch" aria-checked="${on}" id="${id}"><span><b>${t}</b>${d}</span><em>${on?'On':'Off'}</em></button>`;
