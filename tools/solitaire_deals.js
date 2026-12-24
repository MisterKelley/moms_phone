// Finds deals that can be won and writes them, easiest first, to content/games/solitaire/deals.js
const fs=require('fs'),path=require('path'),dir=path.join(__dirname,'../content/games/solitaire'),E=require(path.join(dir,'engine.js'));
const good=[];let tried=0;
for(let seed=1;good.length<600;seed++){tried++;const g=E.deal(seed),m=E.solve(g,4000);if(!m)continue;
  const all=[...g.t.flat(),...g.s].sort((a,b)=>a-b);if(all.length!==52||all.some((c,i)=>c!==i))throw Error('bad deck '+seed);
  for(const x of m){ // replay with the plain rules
    if(x.to==='f'?!E.home(x.card,g.f):!E.fits(x.card,g.t[x.to]))throw Error('illegal move in '+seed);
    if(x.from!=='k'&&g.t[x.from].indexOf(x.card)<g.d[x.from])throw Error('moved a hidden card in '+seed);E.play(g,x)}
  if(!E.easy(g))throw Error('not finished '+seed);good.push([seed,E.nodes+m.length])}
good.sort((a,b)=>a[1]-b[1]);
fs.writeFileSync(path.join(dir,'deals.js'),'/* Deals known to be winnable, easiest first. Made by tools/solitaire_deals.js */\nconst DEALS=['+good.slice(0,400).map(x=>x[0])+'];\n');
console.log(`${good.length} of ${tried} deals solved; kept 400. Search steps from ${good[0][1]} to ${good[399][1]}`);
