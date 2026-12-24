/* Plays Fruit Basket levels automatically to check that every one can be finished in a sensible number of moves.
   Usage: node tools/fruit_basket_sim.js [first level] [last level] [games per level] [verbose]
   "Careful" always plays the hinted move. "Easygoing" plays any possible move about four times in ten. */
const E=require('../content/games/fruit-basket/engine.js'),[A=1,Z=240,G=6,V]=process.argv.slice(2).map(Number);
let bad=0;const R=E.seeded(5),all={Careful:[],Easygoing:[]},beats=[],slow=[];let mixes=0,gifts=0,plays=0;
for(let l=A;l<=Z;l++){const row=[];
 for(const who of['Careful','Easygoing']){let sum=0;
  for(let q=0;q<G;q++){const g=E.level(l-1);if(!E.sane(g)||!E.moves(g).length||E.won(g)){console.log('FAIL level',l,'does not start well');bad++}
   let m=0;while(!E.won(g)&&m<200){const ms=E.moves(g),t=performance.now();let mv=E.best(g);if(who==='Easygoing'&&R()<.4)mv=ms[R()*ms.length|0];const b=E.play(g,...mv,R);slow.push(performance.now()-t);m++;plays++;
     beats.push(b.length);const mx=b.find(x=>x.mix);if(b.some(x=>x.gift))gifts++;if(mx){mixes++;if(!mx.mix.length){console.log('FAIL shuffle',l);bad++}}
     if(!E.sane(g)||!E.won(g)&&!E.moves(g).length){console.log('FAIL level',l,'unsettled board');bad++;break}}
   if(!E.won(g)){console.log('FAIL level',l,'not finished');bad++}sum+=m;all[who].push([m,l])}
  row.push((sum/G).toFixed(1))}
 if(V){const g=E.level(l-1);console.log(l,row.join(' '),g.k.length+' kinds',g.b.filter(c=>c>=0).length+' cells',g.goal.map(q=>q.t+(q.k??'')+':'+q.need).join(' '))}}
for(const w in all){const a=all[w].map(x=>x[0]).sort((a,b)=>a-b),p=q=>a[Math.floor((a.length-1)*q)];console.log(w,'moves: least',a[0],'| 5%',p(.05),'| middle',p(.5),'| 95%',p(.95),'| 99%',p(.99),'| most',p(1),'| over 45:',a.filter(x=>x>45).length,'of',a.length);
 for(let s=A;s<=Z;s+=40){const b=all[w].filter(x=>x[1]>=s&&x[1]<s+40).map(x=>x[0]);console.log('  levels',s+'-'+Math.min(Z,s+39),'average',(b.reduce((x,y)=>x+y,0)/b.length).toFixed(1),'most',Math.max(...b))}}
beats.sort((a,b)=>a-b);slow.sort((a,b)=>a-b);console.log('beats per move: middle',beats[beats.length>>1],'95%',beats[beats.length*.95|0],'most',beats[beats.length-1],'| by itself shuffles:',mixes,'helping fruits:',gifts,'in',plays,'moves | slowest think',slow[slow.length-1].toFixed(1),'ms');
console.log(bad?'FAILED '+bad:'PASS all levels '+A+' to '+Z);process.exit(bad?1:0);
