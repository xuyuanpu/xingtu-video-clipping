'use strict'
module.exports=function cases(X,P){
 const {A,o,ctx,group,layer,createCanvas,fade,shadow,clear,box,path,fill,stroke,poly,line,disc,ring,rect,mask,grad,star,type,brush,portrait,panel,cut,ticks,starfield,pi,tau,cos,sin,abs,min,max,round,clamp,smooth,mix,ease,out,rnd}=X
 const {navy,ink,deep,jade,mint,red,brick,gold,sand,paper,white,grey}=X.col
 const {face,emphasis,check,talk,coin,wallet,envelope,sheet,folder,timepiece,receipt,book}=P
 const {stage,words,divider,spark,trail,planet,orbit,charm,glow,frame,metal,glass,prop}=X.sky
 const ritual=require('./ritual.cjs')(X)
 function tempo(z,t){
  const p=ease(t,z.at[0],.88),q=out(t,z.at[0]+.85,.38)
  group(537,769,0,1,()=>{
   frame(-340,-262,680,561,26)
   rect(-340,-262,680,561,25,grad(-90,-226,125,285,[[0,'#f7ebfc'],[.47,'#fff4de'],[1,'#f9decd']]))
   cut(-340,-262,680,100,navy)
   for(let i=0;i<6;i++){disc(-255+i*102,-218,14,ink);rect(-265+i*102,-295,21,79,11,gold)}
   for(let i=0;i<3;i++){
    let y=-104+i*139
    line(-288,y+78,288,y+78,'#cad0b9',3)
    group(mix(-44+i*54,0,p)+15*sin(t*7+i*3)*(1-p),mix(47+i*16,y+20,p),mix([12,-17,4][i],0,p),1,()=>{
     shadow(10,0,6);cut(-275,-51,548,98,['#e8d3b6','#d4c1eb','#eecddc'][i]);clear()
     rect(-244,-24,48,48,7,white);ring(-221,0,25,ink,3)
     box(-162,-16,[286,362,223][i],12,ink);box(-162,12,167,7,grey)
     if(i===0)check(-220,-2,1.08,q,red)
    })
   }
  })
  timepiece(832,523,.88,48+min(t,z.at[0])*210+45*p)
  const tool=ease(t,z.at[0]+.38,.79)
  fade(1-ease(t,z.at[0]+1.43,.36),()=>charm(0,892-458*tool,964-389*tool,306,-5))
  return z.labels[Number(p>.6)]
 }
 function route(z,t){
  const [a,b,c]=z.at,p=ease(t,a-.39,.61),q=ease(t,b-.45,.65),r=ease(t,c-.44,.66)
  if(p<1)group(243,765,-15,1-p,()=>envelope(0,0,1.15,0,clamp(t)))
  fade(.34+.66*p,()=>charm(3,228,745,313))
  group(540,759,0,q,()=>{
   glow(0,0,169,169,'#f7cffb',.47)
   disc(0,0,125,grad(-90,-85,87,70,[[0,'#c5cdfd'],[.38,'#8d77c3'],[1,'#443071']]))
   ring(0,0,126,paper,3)
   for(let j of [.34,.72])orbit(0,0,125*j,125,0,.89,2)
   for(let y of [-61,0,61])orbit(0,y,y?107:125,19,0,.65,2)
   orbit(0,0,157,58,-26,.89,3);spark(142,-71,17,t)
  })
  if(r>0)group(833,725,0,r,()=>{sheet(0,0,1.05,7);disc(49,86,47,red);star(49,86,32,paper)})
  if(p<1)group(269,791,-13,1-p,()=>envelope(0,0,1,0,clamp(t)))
  const x=mix(252,226,p)+316*q+295*r,y=768-238*p-28*sin(pi*q)+10*r
  fade(p,()=>charm(1,x,y,137,13*sin(4*t)))
  if(q>0&&q<1)trail(225,554,546,542,q,44)
  if(r>0&&r<1)trail(546,542,842,553,r,39)
  for(let i=0;i<3;i++)fade([p,q,r][i],()=>words(z.labels[i],[232,548,841][i],1016,54,paper,'b',273,1,'center',.8))
  return ''
 }
 function spend(z,t){
  const [a,b]=z.at,p=ease(t,a-.32,.69),q=ease(t,b-.32,.69)
  const pull=out(t,.48,1.2)
  for(let i=0;i<2;i++){
   const k=[p,q][i],x=[293,783][i]
   if(k>0)group(x,684+176*(1-k),i?7:-7,1,()=>receipt(0,0,1,0,i,z.labels[i]),k)
  }
  group(539,mix(795,975,pull),0,1,()=>wallet(0,0,[p,0,0,q],t,[[-251,-311],null,null,[232,-311]]))
  for(const [i,k] of [p,q].entries())if(k>0&&k<1)emphasis(289+493*i,633,i?68:-68,sin(k*pi),paper)
  return ''
 }
 function handover(z,t){
  const [a,b]=z.at,k=ease(t,a,b-a+.18),q=ease(t,b+.15,.46)
  printed(0)
  // The printed scene already contains the only folder. Mark the transfer
  // in the margin, leaving both hands and the object itself visible.
  if(t>a-.17)group(570,906,-3,.99,c=>{
   c.scale(1.79,.8)
   ring(0,0,111,gold,4,pi*.86,ease(t,a,.59)*.97)
  },1-ease(t,b+.18,.32))
  const marker=out(t,.09,.26)
  group(264+561*k,911-121*sin(pi*k),0,marker,()=>{
   if(q<1)fade(1-q,()=>emphasis(0,0,mix(47,-45,k),.93,white))
   if(q>0){disc(0,0,55,jade);ring(0,0,47,paper,3);check(0,0,1.07,q,paper)}
  })
  return z.labels[Number(k>.7)]
 }
 function proofread(z,t){
  const [a,b]=z.at,p=ease(t,a,.54),q=ease(t,b,.53)
  group(539,764,-3,1,c=>{
   shadow(20,8,18);cut(-365,-268,730,554,white);clear()
   box(-365,-267,730,81,jade)
   for(let i=0;i<3;i++){
    if(i!==2)line(-225+218*i,-226,-35+218*i,-226,mint,6)
    disc(-225+i*218,-226,30,i===2?red:paper)
    if(i===2){for(let j of [-1,1])box(208+j*9-3,-239,7,27,white)}
    else check(-225+i*218,-226,.6,1,jade)
   }
   for(let i=0;i<2;i++){
    let y=-70+160*i
    line(-304,y+71,305,y+71,'#bdcabd',4)
    box(-290,y-13,55,27,i?red:jade)
    const [caption,number]=z.comparison[i]
    type(caption,-113,y,55,ink,'b',190)
    const hidden=X.silent();X.setSilent(false)
    try{type(number,137,y,88,i?brick:ink,'black',223,4)}finally{X.setSilent(hidden)}
   }
   group(139,93,0,1,c=>{c.scale(1.83,.89);ring(0,0,75,red,6,-pi*.42,p);if(p>.7)ring(-5,4,78,red,2,1,.45)})
  })
  if(q>0)group(794,1036,-1,q,()=>{envelope(0,0,.94,0,0);timepiece(105,-53,.58,50+45*t)})
  return z.labels[q>.3?2:p>.1?1:0]
 }
 function save(z,t){
  const [a,b]=z.at,p=ease(t,a+.21,.82),q=ease(t,b,.87)
  envelope(257,645,1.08,-6);sheet(281,953,.9,-6,0)
  for(let i=0;i<2;i++)type(z.labels[i],98,653+309*i,42,paper,'b',89)
  folder(748,904,1.35,-3,()=>{
   for(let i=0;i<2;i++){
    const f=[p,q][i]
    if(f<=0)continue
    group(mix(-361,i?31:-48,f),mix(i?48:-207,-85,f)-167*sin(pi*f),mix(-4,i?7:-7,f),1,()=>{
     if(i)sheet(0,0,.84,0,1)
     else envelope(0,0,.82,0,.5)
    })
   }
  })
  if(q>.8)group(883,805,0,(q-.8)*5,()=>{disc(0,0,48,jade);check(0,0,1,1,white)})
  return ''
 }
 function printed(id){
  frame(64,467,952,634,93)
  mask(64,467,952,634,()=>panel(id,64,467,952,634),93)
  spark(151,463,17);spark(940,1094,15)
 }
 function meet(z,t){
  const [a,b]=z.at,p=out(t,a,.31),q=out(t,b,.31)
  printed(1)
  const k=out(t,.33,.39)*(1-ease(t,a-.28,.25))
  if(k>0)emphasis(527,914,4,k,paper)
  talk(284,903,-1,p,white,z.labels[0],t)
  talk(752,905,1,q,gold,z.labels[1],t+.25)
  return ''
 }
 function repair(z,t){
  const [a,b,c]=z.at,p=ease(t,a,.37),q=ease(t,b,.4),r=ease(t,c-.05,.61)
  printed(2)
  if(r<1){
   group(521,915,0,1-q,()=>{
    timepiece(-56,0,.83,42+252*p)
    if(p>0)receipt(97,18,.56*p,8,2,'')
   })
   if(q>0)group(545,707,0,q*(1-r),()=>{
    glow(0,0,80,174,'#fbafa6',.38);poly([[-8,-137],[-55,11],[3,-1],[-46,159],[58,-35],[6,-17],[35,-137]],gold)
   })
  }
  if(r>0)mask(64,467,952,634,c=>{
   c.beginPath();c.arc(538,777,605*r,0,tau);c.clip();panel(3,64,467,952,634)
  },93)
  return z.labels[Number(r>.34)]
 }
 const painters={...ritual.painters,...require('./social.cjs')(X,P),tempo,route,spend,handover,proofread,save,meet,repair}
 function paint(z,t){
  stage(t)
  if(ritual.painters[z.recipe])return ritual.paint(z,t)
  words(z.deck,540,156,49,'gold','b',897,4,'center',0)
  divider(540,227,661,t)
  words(z.title,540,337,min(106,840/z.title.length),white,'song',924,3,'center',2.1)
  words('情景演示',905,73,30,mint,'m',207,3,'center',0)
  if(['introduce','route'].includes(z.recipe)){
   glow(540,1055,812,142,'#291445',.91)
   glow(244,1032,351,87,'#2d1b4e',.65)
   glow(830,1032,347,87,'#2d1b4e',.65)
  }
  const key=painters[z.recipe](z,t)
  if(key){
   const available=ease(t,.195,.185)*(1-ease(t,z.end-z.start-.38,.18))
   fade(available,()=>{
    orbit(655,1311,266,29,-2,.25,1.8)
    words(key,669,1279,59,'gold','b',537,3)
   })
  }
  return key
 }
 return {paint,all:Object.keys(painters)}
}
