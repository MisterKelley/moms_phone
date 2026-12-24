/* What each level is made of. Rows are how many cards sit in each row, so boards come in gentle shapes and cards stay big. */
const SETS={
mixed:[],
garden:['Garden pictures.','sunflower tulip rose daisy butterfly ladybug clover mushroom wateringcan pumpkin carrot bee birdhouse basket acorn'],
kitchen:['Kitchen pictures.','teapot teacup cupcake pie jam bread strawberry lemon apple cherries grapes watermelon orange pumpkin carrot'],
bible:['Bible pictures.','bible cross dove lamb ark harp candle wheat crown oillamp fish star lantern rainbow grapes'],
birds:['Birds and their homes.','bluebird dove cardinal owl duck hen swan nest birdhouse feather'],
home:['Things around the house.','house teapot spool gift umbrella key cat mitten candle basket jam lantern bell qstar bround'],
autumn:['Autumn pictures.','pumpkin acorn pinecone oak maple apple pie wheat mushroom basket owl mitten lantern harp cardinal'],
/* alike: these resemble each other, but every one has its own outline or pattern */
leaves:['Leaves. Look closely.','oak maple holly fern willow ginkgo ivy sprig',1],
buttons:['Buttons. Look closely.','bround bheart bsquare bflower bstar bdiamond boval bthree',1],
quilts:['Quilt squares. Look closely.','qnine qstar qpin qheart qlog qdiamond qplate qgeese qbow qrail',1]};
for(const k in SETS)SETS[k]={say:SETS[k][0]||'',pics:(SETS[k][1]||'').split(' ').filter(Boolean),alike:!!SETS[k][2]};
SETS.mixed.pics=Object.keys(PICS).filter(k=>!/^(q|b)(nine|star|pin|heart|log|diamond|plate|geese|bow|rail|round|square|flower|oval|three)$|^(fern|willow|ginkgo|ivy|sprig)$/.test(k));   /* the look-alikes stay in their own levels */
const ROWS={6:[[2,2,2]],8:[[2,2,2,2],[3,2,3]],9:[[3,3,3]],10:[[3,4,3]],12:[[3,3,3,3]],14:[[3,4,4,3],[4,3,3,4]],15:[[3,3,3,3,3]],16:[[4,4,4,4],[3,3,4,3,3]],18:[[3,4,4,4,3],[4,3,4,3,4]],20:[[4,4,4,4,4]],21:[[4,3,4,3,4,3]],22:[[4,4,3,3,4,4],[3,4,4,4,4,3]],24:[[4,4,4,4,4,4]],28:[[4,5,5,5,5,4]],30:[[5,5,5,5,5,5]]};
const EASY=['mixed','garden','mixed','kitchen','birds','mixed','bible','home'],LATER=['garden','quilts','bible','mixed','buttons','kitchen','autumn','leaves','birds','home','mixed'];
/* Level n (from 0): how many pictures, how many of each, which set, which card back, and whether it opens with a look */
function level(n){
 let sets=[[3,3],[7,4],[12,5],[20,6],[30,7],[42,8],[56,9],[74,10],[92,11]].find(q=>n<q[0])?.[1]||12,k=2;
 if(n>=12&&n%5===4)sets-=2;                                        /* an easy one now and then */
 if(n>=110&&n%6===1)sets=15;else if(n>=100&&n%6===5)sets=14;       /* and, much later, a few large ones */
 if(n>=14&&n%7===0){k=3;sets=n<28?3:n<56?4:n<77?5:n<98?6:n%2?7:8}  /* three of a kind */
 const set=n<3?'mixed':n<32?EASY[n%EASY.length]:LATER[n%LATER.length],shapes=ROWS[sets*k];
 return{k,sets,set,rows:shapes[n%shapes.length],back:Math.floor(n/2)%8,look:n<12||n<70&&n%4===0||n===14}}
/* Choose the pictures. A small set is topped up with ordinary ones. */
const mixUp=a=>{for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
/* Family photos kept on the phone. With some there, every other level is made of them, topped up with our own pictures. */
const FAMILY=(Array.isArray(window.PHOTOS)?window.PHOTOS:[]).map(p=>p&&p.id).filter(k=>/^photo-[\w-]+$/.test(k));
function deal(n){const v=level(n),family=FAMILY.length&&n%2===0&&!SETS[v.set].alike;if(family)v.set='mixed';const own=mixUp(family?[...FAMILY]:[...SETS[v.set].pics]),p=[...own,...mixUp(SETS.mixed.pics.filter(x=>!own.includes(x)))].slice(0,v.sets);
 return{rows:[...v.rows],k:v.k,set:v.set,back:v.back,p:mixUp(p.flatMap(x=>Array(v.k).fill(x))),f:[],u:[],look:v.look}}
/* ---------- Verses ---------- */
/* King James Version, public domain, each in three parts: one part is uncovered at every win. Checked by tools/memory_test.py. */
const LINES=[
['Genesis 1:1','In the beginning','God created','the heaven and the earth.'],
['Psalm 23:1','The LORD','is my shepherd;','I shall not want.'],
['Genesis 9:13','I do set my bow in the cloud,','and it shall be for a token of a covenant','between me and the earth.'],
['Psalm 46:1','God is our refuge','and strength,','a very present help in trouble.'],
['1 John 4:19','We love him,','because he','first loved us.'],
['Psalm 100:1','Make a joyful noise','unto the LORD,','all ye lands.'],
['Luke 12:27','Consider the lilies how they grow:','they toil not,','they spin not;'],
['Proverbs 17:22','A merry heart','doeth good','like a medicine:'],
['Matthew 11:28','Come unto me,','all ye that labour and are heavy laden,','and I will give you rest.'],
['Psalm 34:8','O taste and see','that the LORD is good:','blessed is the man that trusteth in him.'],
['Isaiah 40:8','The grass withereth, the flower fadeth:','but the word of our God','shall stand for ever.'],
['Psalm 147:3','He healeth','the broken in heart,','and bindeth up their wounds.'],
['Philippians 4:4','Rejoice in the Lord alway:','and again I say,','Rejoice.'],
['Psalm 27:1','The LORD is my light','and my salvation;','whom shall I fear?'],
['Matthew 5:14','Ye are the light of the world.','A city that is set on an hill','cannot be hid.'],
['Psalm 91:4','He shall cover thee with his feathers,','and under his wings','shalt thou trust:'],
['John 15:5','I am the vine,','ye are','the branches:'],
['Proverbs 16:24','Pleasant words are as an honeycomb,','sweet to the soul,','and health to the bones.'],
['Psalm 19:1','The heavens declare','the glory of God;','and the firmament sheweth his handywork.'],
['Nahum 1:7','The LORD is good,','a strong hold','in the day of trouble;'],
['John 14:27','Peace I leave with you,','my peace','I give unto you:'],
['Psalm 126:5','They that sow in tears','shall reap','in joy.'],
['Lamentations 3:23','They are new','every morning:','great is thy faithfulness.'],
['Psalm 150:6','Let every thing','that hath breath','praise the LORD.'],
['1 Corinthians 13:8','Charity','never','faileth:'],
['Joshua 1:9','for the LORD thy God','is with thee','whithersoever thou goest.'],
['Psalm 121:2','My help cometh','from the LORD,','which made heaven and earth.'],
['Romans 8:28','And we know that','all things work together for good','to them that love God,'],
['Psalm 103:1','Bless the LORD, O my soul:','and all that is within me,','bless his holy name.'],
['Isaiah 26:3','Thou wilt keep him in perfect peace,','whose mind','is stayed on thee:'],
['Matthew 5:8','Blessed are','the pure in heart:','for they shall see God.'],
['Psalm 37:4','Delight thyself also in the LORD;','and he shall give thee','the desires of thine heart.'],
['1 Thessalonians 5:18','In every thing','give thanks:','for this is the will of God in Christ Jesus concerning you.'],
['Psalm 145:9','The LORD is good to all:','and his tender mercies','are over all his works.'],
['Numbers 6:24','The LORD','bless thee,','and keep thee:'],
['Isaiah 41:10','Fear thou not;','for I am','with thee:'],
['Psalm 16:11','in thy presence','is fulness of joy;','at thy right hand there are pleasures for evermore.'],
['Ecclesiastes 3:11','He hath made','every thing beautiful','in his time:'],
['Psalm 4:8','I will both lay me down in peace,','and sleep:','for thou, LORD, only makest me dwell in safety.'],
['Hebrews 13:8','Jesus Christ','the same yesterday,','and to day, and for ever.']];
