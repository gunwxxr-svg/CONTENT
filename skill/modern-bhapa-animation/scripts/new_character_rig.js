(function(root){
const O='stroke="#141010" stroke-linejoin="round" stroke-linecap="round"';
const P=(d,f='none',w=5)=>`<path d="${d}" fill="${f}" ${O} stroke-width="${w}"/>`;
const E=(x,y,a,b,f,w=5)=>`<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" fill="${f}" ${w?O+` stroke-width="${w}"`:''}/>`;
const R=(x,y,w,h,r,f,s=4)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${f}" ${s?O+` stroke-width="${s}"`:''}/>`;
const T=(x,y,s,f,t)=>`<text x="${x}" y="${y}" font-family="DejaVu Sans,sans-serif" font-weight="bold" font-size="${s}" text-anchor="middle" fill="${f}">${t}</text>`;
/* eyeL = open amount, brow = [inner drop, lift], mouth = default shape */
const EMOTIONS={neutral:{eye:.85,brow:[0,0],mouth:'closed'},happy:{eye:.8,brow:[-3,-6],mouth:'smile'},laugh:{eye:0,brow:[-6,-9],mouth:'laugh'},
angry:{eye:.65,brow:[15,4],mouth:'grit'},sad:{eye:.65,brow:[-14,0],mouth:'sad'},surprised:{eye:1.2,brow:[-4,-18],mouth:'O'},
scared:{eye:1.25,brow:[-14,-12],mouth:'grit',pupil:.6},smug:{eye:.55,brow:[7,-4],mouth:'smirk',skew:9},bored:{eye:.45,brow:[0,5],mouth:'flat'},
confused:{eye:.85,brow:[0,-4],mouth:'wavy',skew:13},disgust:{eye:.55,brow:[10,2],mouth:'teeth',skew:6},sleepy:{eye:.2,brow:[-3,7],mouth:'closed'},cry:{eye:0,brow:[-15,0],mouth:'laugh',tears:1}};
/* hand/foot targets: hands relative to shoulder centre, feet relative to ground */
const POSES={stand:{hl:[-74,70],hr:[74,70]},open:{hl:[-105,25],hr:[105,25]},shrug:{hl:[-95,-5],hr:[95,-5]},hips:{hl:[-46,58],hr:[46,58]},
point:{hl:[-74,70],hr:[120,-10]},wave:{hl:[-74,70],hr:[100,-65]},up:{hl:[-90,-85],hr:[90,-85]},mic:{hl:[-74,70],hr:[34,-6],prop:'mic'},
think:{hl:[-30,48],hr:[24,-14]},facepalm:{hl:[-74,70],hr:[12,-70]},hold:{hl:[-30,40],hr:[30,40]},cross:{hl:[34,34],hr:[-34,34]},
run:{hl:[-80,0],hr:[60,55],fl:[-60,-28],fr:[50,0]},sit:{hl:[-55,62],hr:[55,62],fl:[-78,-8],fr:[78,-8],drop:42}};
const MOUTH={closed:P('M-18 3Q0 9 18 1'),flat:P('M-17 5H17'),smirk:P('M-18 7Q4 10 20-5'),sad:P('M-18 11Q0-6 18 11'),wavy:P('M-19 6q10-9 19 0t19 0'),
smile:P('M-23-3Q0 3 24-7Q14 24-4 21Q-18 17-23-3Z','#fff',4),teeth:P('M-22-2Q0-8 22-2L17 11Q0 15-17 11Z','#fff',4),
grit:P('M-22 0Q0-8 22 0L18 16Q0 11-18 16Z','#fff',4)+P('M-19 8Q0 3 19 8','none',3),
O:E(0,9,10,13,'#7d181f'),U:E(0,7,8,8,'#7d181f'),A:P('M-23-3Q0-8 23-3Q15 31 0 30Q-16 29-23-3Z','#7d181f')+E(2,20,11,5,'#dd6b6b',0),
EE:P('M-23 0Q0-6 23 0Q10 17 0 17Q-12 17-23 0Z','#7d181f')+P('M-17 2Q0-2 17 2','#fff',3),FV:P('M-17 2H17L12 10Q0 13-12 10Z','#fff',4),
laugh:P('M-28-5Q0 3 28-5Q20 34 0 34Q-20 34-28-5Z','#7d181f')+P('M-22-1Q0 5 22-1','#fff',5)+E(0,25,13,6,'#dd6b6b',0)};
const TALK=['closed','EE','A','O','EE','U','A','FV'];
function limb(a,b,n,side,col,w,lower){
 let dx=b[0]-a[0],dy=b[1]-a[1],d=Math.hypot(dx,dy)||1,m=Math.min(d,2*n-.1),ux=dx/d,uy=dy/d,h=Math.sqrt(n*n-m*m/4)*side;
 const e=[a[0]+ux*m,a[1]+uy*m],k=[a[0]+ux*m/2-uy*h,a[1]+uy*m/2+ux*h],p=`M${a}Q${2*k[0]-(a[0]+e[0])/2},${2*k[1]-(a[1]+e[1])/2} ${e}`;
 const L=(c,s,q=p)=>`<path d="${q}" fill="none" stroke="${c}" stroke-width="${s}" stroke-linecap="round"/>`;
 let svg=L('#141010',w+10)+L(col,w);
 if(lower){const c=[(a[0]+k[0])/2,(a[1]+k[1])/2];svg=L('#141010',w+8)+L(lower,w-2)+L('#141010',w+10,`M${a}L${c}`)+L(col,w,`M${a}L${c}`)}
 return{end:e,svg}}
function headSVG(c,st){
 const em=EMOTIONS[st.emotion]||EMOTIONS.neutral,W=c.headW||88,H=c.headH||84,hr=c.hair||'#1c1614',hat=c.hat||'#f5f3ef',sk=c.skin,w=c.wear,turn=(st.turn||0)*14;
 let s='';
 if(w=='long')s+=P(`M${-W-8} 110Q${-W-22} ${-H-30} 0 ${-H-12}Q${W+22} ${-H-30} ${W+8} 110Z`,hr);
 if(w=='bun')s+=E(-W*.45,-H-14,30,27,hr)+E(0,-6,W+8,H+6,hr);
 s+=E(-W,6,18,23,sk)+E(W,6,18,23,sk)+P(`M${-W-9} 2q8-6 12 8`,'none',3)+P(`M${W+9} 2q-8-6-12 8`,'none',3);
 if(c.earring)s+=E(-W-5,26,6,9,'none',4)+E(W+5,26,6,9,'none',4);
 s+=P(`M${-W} -10C${-W} ${-H*1.3} ${W} ${-H*1.3} ${W} -10C${W} ${H*.75} ${W*.55} ${H*1.04} 0 ${H*1.04}C${-W*.55} ${H*1.04} ${-W} ${H*.75} ${-W} -10Z`,sk);
 if(c.paint)s+=P(`M${-W+12} -30C${-W+15} ${-H} ${W-15} ${-H} ${W-12} -30C${W} ${H*.6} ${W*.4} ${H*.95} 0 ${H*.95}C${-W*.4} ${H*.95} ${-W} ${H*.6} ${-W+12} -30Z`,'#fbfbfb',3);
 if(c.beard=='full')s+=P(`M${-W+1} -4C${-W+3} ${H*1.35} ${W-3} ${H*1.35} ${W-1} -4Q${W*.72} ${H*.4} 32 ${H*.36}Q0 ${H*.24} -32 ${H*.36}Q${-W*.72} ${H*.4} ${-W+1} -4Z`,hr);
 if(c.beard=='stubble')s+=`<path d="M${-W+4} 14C${-W+10} ${H*1.3} ${W-10} ${H*1.3} ${W-4} 14Q0 ${H*.3} ${-W+4} 14Z" fill="#3a2a22" opacity=".3"/>`;
 let f='';
 const open=Math.min(1.25,em.eye*(st.blink??1)),look=st.look||[0,0];
 for(const x of[-1,1]){const ex=x*W*.4,oy=23*open;
  if(c.paint)f+=E(ex,-8,35,32,'#141010',0);
  f+=oy>4?E(ex,-7,25,oy,'#fff')+E(ex+look[0]*9,-7+look[1]*Math.min(7,oy/3),10*(em.pupil||1),Math.min(11*(em.pupil||1),oy-2),'#141010',0)+P(`M${ex-25} ${-7-oy*.45}Q${ex} ${-7-oy*1.25} ${ex+25} ${-7-oy*.45}`,'none',6)
   :P(`M${ex-24} -8Q${ex} ${em.mouth=='laugh'?-24:4} ${ex+24} -8`,'none',6);
  const [dr,lf]=em.brow,sk2=x>0?-(em.skew||0):0,in_=ex-x*27,out=ex+x*27;
  f+=`<path d="M${out} ${-42+lf+sk2-dr*.3}Q${ex} ${-52+lf+sk2} ${in_} ${-41+lf+sk2+dr}" fill="none" stroke="${c.brow||hr}" stroke-width="12" stroke-linecap="round"/>`;
  if(em.tears)f+=P(`M${ex} 8q-9 22 0 30q9-8 0-30`,'#7cc8f5',3)}
 const g=c.glasses;
 if(g){for(const x of[-1,1]){const ex=x*W*.4;
   if(g=='shades')f+=P(`M${ex-33} -30H${ex+33}L${ex+27} 8Q${ex} 16 ${ex-27} 8Z`,'#23272d')+`<path d="M${ex-20} -22l-8 24M${ex-6} -22l-8 24" stroke="#8a939c" stroke-width="5"/>`;
   else if(g=='goggles')f+=E(ex,-8,35,31,'#cfe9f2" fill-opacity=".35',9);
   else f+=R(ex-32,-30,64,44,g=='round'?22:9,'none',6)}
  f+=P(`M${-W*.4+31} -20Q0 -28 ${W*.4-31} -20`)+P(`M${-W*.4-32} -22L${-W} -12M${W*.4+32} -22L${W} -12`)}
 f+=c.paint?P('M-7 12L0 28L7 12Z','#141010'):P(`M-6 6Q-17 ${H*.26} 8 ${H*.23}`,'none',4);
 if(c.beard=='full'||c.beard=='mustache'||c.beard=='goatee')f+=P(`M-36 ${H*.5}Q-16 ${H*.24} 0 ${H*.36}Q16 ${H*.24} 36 ${H*.5}Q12 ${H*.43} 0 ${H*.45}Q-12 ${H*.43} -36 ${H*.5}Z`,hr,3);
 if(c.beard=='handlebar')f+=P(`M0 ${H*.38}Q-40 ${H*.5} -70 ${H*.3}T-118 ${H*.2}M0 ${H*.38}Q40 ${H*.5} 70 ${H*.3}T118 ${H*.2}`,'none',8);
 if(c.beard=='goatee'||c.beard=='handlebar')f+=P(`M-20 ${H*.84}Q0 ${H*.76} 20 ${H*.84}L12 ${H*1.04}H-12Z`,hr,3);
 const m=st.mouth||em.mouth;
 f+=`<g transform="translate(0 ${H*.58})">${c.paint&&m=='closed'?P('M-30 4H30M-20-5V13M-7-5V13M7-5V13M20-5V13'):MOUTH[m]||MOUTH.closed}</g>`;
 s+=`<g transform="translate(${turn} 0)">${f}</g>`;
 const y=-H*.45,cap=(top,col)=>P(`M${-W-2} ${y}C${-W-4} ${-H-top} ${W+4} ${-H-top} ${W+2} ${y}Z`,col);
 if(w=='turban')s+=P(`M${-W-6} ${y+10}C${-W-24} ${-H*1.8} ${W+24} ${-H*1.8} ${W+6} ${y+10}Q0 ${y-42} ${-W-6} ${y+10}Z`,hat)+P(`M${-W+2} ${y-14}Q-20 ${y-44} ${W*.55} ${-H*1.3}M0 ${y-20}Q${-W*.5} ${-H} ${-W*.65} ${-H*1.22}`,'none',3)+(c.tail?P(`M${W*.5} ${-H*1.35}q55-38 62-4q-20-4-30 26Z`,hat):'');
 if(w=='quiff')s+=P(`M${-W+1} ${y}C${-W-6} ${-H*1.15} ${-W*.5} ${-H*1.5} ${W*.15} ${-H*1.42}C${W*.9} ${-H*1.5} ${W+10} ${-H*.95} ${W-1} ${y}Q${W*.6} ${-H*.88} 0 ${-H*.8}Q${-W*.7} ${-H*.85} ${-W+1} ${y}Z`,hr)+P(`M${-W*.3} ${-H*1.02}Q0 ${-H*1.4} ${W*.5} ${-H*1.28}`,'none',3);
 if(w=='crop')s+=P(`M${-W} ${y}C${-W} ${-H*1.35} ${W} ${-H*1.35} ${W} ${y}L${W*.8} ${-H*.82}H${-W*.8}Z`,hr);
 if(w=='spiky'){let d=`M${-W} ${y}L${-W-4} ${-H*.9}`;for(let i=-3;i<=3;i++)d+=`L${i*W/4-12} ${-H-34+Math.abs(i)*5}L${i*W/4+10} ${-H-6+Math.abs(i)*4}`;s+=P(d+`L${W+4} ${-H*.85}L${W} ${y}Q0 ${-H*1.02} ${-W} ${y}Z`,hr)}
 if(w=='curly'){const pts=[[-1,-.42],[-.9,-.75],[-.62,-1.02],[-.22,-1.16],[.22,-1.16],[.62,-1.02],[.9,-.75],[1,-.42],[-.45,-.86],[0,-.9],[.45,-.86]];
  for(const[a,b]of pts)s+=E(a*W,b*H,27,25,hr);for(const[a,b]of pts)s+=P(`M${a*W-10} ${b*H}q8-13 18-2`,'none',2)}
 if(w=='long'||w=='bun')s+=P(`M${-W} 0C${-W-4} ${-H*1.35} ${W+4} ${-H*1.35} ${W} 0Q${W*.55} ${-H*.62} 4 ${-H*.8}Q${-W*.55} ${-H*.5} ${-W} 0Z`,hr);
 if(c.jewel)s+=P(`M0 ${-H*.8}V${-H*.52}`,'none',3)+E(0,-H*.46,8,10,'#f2c230',3);
 if(w=='beanie')s+=cap(52,hat)+R(-W-5,y-20,2*W+10,28,12,hat);
 if(w=='cap')s+=cap(42,hat)+P(`M${-W*.75} ${y}Q0 ${y-14} ${W*.75} ${y}Q0 ${y+20} ${-W*.75} ${y}Z`,hat);
 if(w=='bandana'){s+=cap(34,'#17161a')+R(-W-3,y-16,2*W+6,20,8,'#17161a');for(let i=-2;i<=2;i++)s+=T(i*W*.33,-H*.82+Math.abs(i)*5,22,'#fff','≈')}
 if(w=='aviator')s+=P(`M${-W-6} 26C${-W-22} ${-H*1.55} ${W+22} ${-H*1.55} ${W+6} 26L${W-12} 20Q${W*.8} ${-H*.8} 0 ${-H*.78}Q${-W*.8} ${-H*.8} ${-W+12} 20Z`,'#7a4a2b');
 if(w=='split')s+=P(`M0 ${-H-30}C${-W-30} ${-H-30} ${-W-20} 20 ${-W-14} 60L-4 40Z`,'#1a1718')+P(`M0 ${-H-30}C${W+30} ${-H-30} ${W+20} 20 ${W+14} 60L4 40Z`,'#f4f1ea')+P(`M0 ${-H-28}L-70 ${-H-66}L-62 ${-H-6}ZM0 ${-H-28}L70 ${-H-66}L62 ${-H-6}Z`,'#1a1718')+E(0,-H-30,15,13,'#1a1718');
 return s}
/* state: {pose,emotion,mouth,blink,look,turn,tilt,breath,squash,hands:{hl,hr,fl,fr}} ; origin = feet */
function character(c,st={}){
 const base=POSES[st.pose]||POSES.stand,p={fl:[-32,0],fr:[32,0],...base,...(st.hands||{})},drop=base.drop||0,b=c.body||1,br=st.breath||0;
 const hip=-80+drop,sh=hip-76-br,top=c.top||c.shirt,sleeve=c.sleeve||(c.outfit=='tee'?'short':c.outfit=='tank'?'none':'long');
 let s=E(0,6,96,13,'#a9cbd6',0),legs=c.outfit=='dress',pant=legs?c.skin:c.pant;
 for(const[k,x,side]of[['fl',-24,1],['fr',24,-1]]){const q=limb([x*b,hip],p[k],40,side,pant,c.pantW||30),e=q.end;
  s+=q.svg;const dir=x<0?-1:1;
  s+=c.boots?R(e[0]+dir*7-25,e[1]-18,50,32,13,c.shoe)+P(`M${e[0]+dir*7-25} ${e[1]+6}h50`,'none',3):E(e[0]+dir*9,e[1]+2,29,15,c.shoe)+P(`M${e[0]+dir*9-26} ${e[1]+7}h52`,'none',3)}
 const w=48*b;
 s+=R(-13,sh-22,26,32,6,c.skin);
 const torso=legs?`M${-w+8} ${sh}Q0 ${sh-14} ${w-8} ${sh}L${w+10} ${hip+30}Q0 ${hip+44} ${-w-10} ${hip+30}Z`:`M${-w} ${sh+2}Q0 ${sh-18} ${w} ${sh+2}L${w+3} ${hip+8}Q0 ${hip+18} ${-w-3} ${hip+8}Z`;
 s+=P(torso,c.outfit=='tank'?c.skin:c.shirt);
 const o=c.outfit,a=c.accent||'#f4f4f4';
 if(o=='tank')s+=P(`M${-w*.62} ${sh-4}Q0 ${sh+44} ${w*.62} ${sh-4}L${w+2} ${hip+8}Q0 ${hip+18} ${-w-2} ${hip+8}Z`,c.shirt);
 if(o=='stripes')s+=P(`M${-w} ${sh+32}H${w}M${-w-1} ${sh+50}H${w+1}`,'none',0)+`<path d="M${-w+3} ${sh+32}H${w-3}M${-w+2} ${sh+50}H${w-2}" stroke="${a}" stroke-width="6"/>`+P(`M-24 ${sh-8}L0 ${sh+10}L24 ${sh-8}`,a,3);
 if(o=='plaid'){for(const x of[-.55,0,.55])s+=`<path d="M${x*w} ${sh}V${hip+8}" stroke="#2a1010" stroke-width="12" opacity=".75"/>`;for(const y of[24,52])s+=`<path d="M${-w+3} ${sh+y}H${w-3}" stroke="#2a1010" stroke-width="12" opacity=".75"/>`}
 if(c.spots)for(const[x,y]of[[-22,18],[16,30],[-8,52],[26,62],[-30,72],[6,84],[20,8]])s+=E(x,sh+y,7,5,'#3a2416',0);
 if(o=='jacket')s+=P(`M-22 ${sh-7}L-16 ${hip+12}H16L22 ${sh-7}Z`,c.inner||'#19171a')+P(`M-22 ${sh-7}L-40 ${sh+22}L-18 ${sh+30}M22 ${sh-7}L40 ${sh+22}L18 ${sh+30}`,a,6);
 if(o=='hoodie')s+=P(`M-38 ${sh-6}Q0 ${sh+30} 38 ${sh-6}`,c.shirt)+P(`M0 ${sh+16}V${hip+10}M-12 ${sh+14}v24M12 ${sh+14}v24`,'none',3);
 if(o=='kurta')s+=P(`M0 ${sh-6}V${sh+40}`,'none',3)+E(6,sh+12,3,3,'#888',2)+E(6,sh+28,3,3,'#888',2)+(c.vest?P(`M${-w} ${sh+2}L-22 ${sh-6}L-26 ${hip+12}H${-w-3}Z`,c.vest)+P(`M${w} ${sh+2}L22 ${sh-6}L26 ${hip+12}H${w+3}Z`,c.vest):'');
 if(o=='suit')s+=P(`M-22 ${sh-7}L0 ${sh+40}L22 ${sh-7}Z`,'#fff',3)+P(`M-6 ${sh}H6L9 ${sh+30}L0 ${sh+42}L-9 ${sh+30}Z`,'#141010');
 if(o=='salwar')s+=P(`M-24 ${sh-6}Q0 ${sh+20} 24 ${sh-6}M${-w} ${hip}Q0 ${hip+12} ${w} ${hip}`,'none',4).replace('#141010','#e8b320')+P(`M${-w} ${sh+4}L${w} ${hip-6}`,'none',8);
 if(c.print)s+=T(0,sh+40,c.print.length>3?17:26,a,c.print);
 if(c.chain)s+=`<path d="M-26 ${sh-8}Q0 ${sh+38} 26 ${sh-8}" fill="none" stroke="#d9dde2" stroke-width="7" stroke-dasharray="9 3"/>`+E(0,sh+22,8,8,'#d9dde2',3);
 if(!legs&&o!='kurta'&&o!='salwar')s+=R(-w-2,hip,2*w+4,12,4,c.belt||c.pant);
 let arms='';
 for(const[k,x,side]of[['hl',-38,1],['hr',38,-1]]){const q=limb([x*b,sh+14],[p[k][0],sh+p[k][1]],44,side,sleeve=='none'?c.skin:top,25,sleeve=='short'?c.skin:null),e=q.end;
  arms+=q.svg+E(e[0],e[1],15,15,c.skin)+P(`M${e[0]-6} ${e[1]+3}v9M${e[0]+3} ${e[1]+4}v9`,'none',3);
  if(k=='hr'&&(st.prop||base.prop)=='mic')arms+=R(e[0]-7,e[1]-30,14,42,6,'#33343a')+E(e[0],e[1]-36,13,14,'#8d939b')}
 const H=c.headH||84,head=`<g transform="translate(0 ${sh-6}) rotate(${st.tilt||0}) translate(0 ${-H*.95-br})">${headSVG(c,st)}</g>`;
 s+=(['facepalm','think','mic'].includes(st.pose)||p.hl[1]<-40||p.hr[1]<-40)?head+arms:arms+head;
 const q=st.squash||1;return `<g transform="scale(${(2-q)*(c.size||1)} ${q*(c.size||1)})">${s}</g>`}
const api={character,headSVG,EMOTIONS,POSES,MOUTH,TALK};
if(typeof module!='undefined')module.exports=api;else root.Rig=api;
})(this);
