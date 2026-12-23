'use strict'
// Calendar, rituals and celestial events. All names, dates, windows,
// numbered steps and section orders must come from the current speech.
module.exports=function ritual(X){
 const {o,ctx,layer,createCanvas,A,pi,tau,sin,cos,mix,clamp,group,fade,box,disc,rect,line,type,ring,grad,mask,ease,out,shadow,clear}=X
 const {ink,white,paper,navy,mint,gold,deep}=X.col
 const {stage,words,divider,planet,prop,crest,metal,charm,trail,spark,glow,orbit,frame}=X.sky
 const k="gold"
 function heading(z,t){
  const x=205,y=237+4*sin(t*.86),u=out(t,.01,.49)
  if(z.recipe==='reference-order'){
   // Section orientation, with the speaker's order and no invented chart houses.
   const a=out(t,z.at[0]-.1,.29),b=out(t,z.at[1]-.1,.3)
   words(z.title,540,89,49,k,'b',749,4);divider(540,152,685,t)
   for(const [i,x] of [294,784].entries()){
    const q=i?b:a
    fade(.24+.76*q,()=>{
     words(i?'再看':'先看',x,233,51,white,'b',339,7)
     words(z.labels[i],x,355,95,(i?b:1-b)>.28?k:white,'song',422,4,'center',2)
    })
   }
   if(b>0)fade(b,()=>spark(539,348,20,t))
  }else if(z.recipe==='sign-title'){
   crest(z.sign,x,y,339,t)
   words(z.deck,695,132,48,k,'b',628,3)
   divider(689,213,604,t);words(z.title,692,316,Math.min(110,601/z.title.length),white,'song',617,3,'center',2.3)
  }else if(z.recipe==='event-title'){
   const sphere=z.planet
   let action=z.event,progress=ease(t,z.at[0]||0,.96)
   const dx=action==='retrograde'?-70*progress:action==='direct'?67*progress:0
   if(action==='ingress'){
    // The destination stays fixed while the planet arrives at its border.
    crest(z.event_sign,228,235,316,t)
    const p=progress
    fade(.7+.3*p,()=>planet(sphere,70+218*p,329-93*sin(pi*p),160,t))
   }else if(action==='aspect'||action==='eclipse'){
    planet(z.planet,155,190,235,t)
    planet(z.other_planet,283,304-37*progress,180,t,z.phase)
   }else{
    orbit(x+8,y,160,154,0,.6,1.7,t*.05,.87)
    planet(sphere,x+10+dx*.23,y,329,t,z.phase)
    if(action==='direct'||action==='retrograde'){
     const d=action==='direct'?1:-1
     const a=x-134*d,b=x+134*d,v=y+166,dx=mix(a,b,progress)
     line(a,v,b,v,'#ffefc166',2)
     if(progress>0){
      line(a,v,dx,v,gold,4)
      line(dx,v,dx-18*d,v-12,gold,4);line(dx,v,dx-18*d,v+12,gold,4)
      glow(dx,v,27,27,'#ffdb89',.57)
     }
    }
   }
   const limited=z.title.length>=8
   words(z.deck,706,128,52,k,'b',603,6)
   divider(696,201,593,t)
   if(limited&&z.break_at){
    words(z.title.slice(0,z.break_at),694,277,81,white,'song',589,3,'center',2)
    words(z.title.slice(z.break_at),694,395,88,k,'song',589,4,'center',2)
   }else words(z.title,697,309+20*(1-u),Math.min(104,608/z.title.length),white,'song',600,1,'center',2)
  }else throw Error('Unknown heading '+z.recipe)
 }
 function windowScene(z,t){
  const [a,b]=z.at,q=ease(t,b-.04,.55),p=out(t,a,.43)
  const span=ease(t,0,Math.max(.7,a-.2))
  orbit(540,620,169,169,9,.35,1.9,-pi/2,1)
  orbit(540,620,169,169,9,.88,2.7,-pi/2,span)
  spark(540+169*sin(tau*span+.157),620-169*cos(tau*span+.157),13,t)
  planet('月亮',540,619,352,t,z.phase)
  words(z.duration_label,540,844,95,k,'song',756,6,'center',2)
  const start=247,end=834
  if(p>0)fade(p,()=>line(start,958,end,958,'#eee7fb66',3))
  line(start,958,mix(start,end,q),958,gold,4)
  const y=958
  for(let i=0;i<2;i++){
   const x=[start,end][i]
   fade(i?q:p,()=>{
    spark(x,y,22,t)
    words(z.dates[i][0],x,1029,52,white,'b',373,2)
    words(z.dates[i][1],x,1100,59,'gold','b',354,3)
   })
  }
  if(q>0&&q<1)spark(mix(start,end,q),y,14,t)
 }
 function steps(z,t){
  const n=z.steps.length,dy=Math.min(163,575/n)
  const paperY=465
  // A light page, separate from the celestial background and subtitle track.
  frame(108,paperY,850,640,45)
  mask(108,paperY,850,640,c=>{
   const img=A.vellum
   c.drawImage(img,img.width*.139,img.height*.18,img.width*.722,img.height*.6,108,paperY,850,640)
  },45)
  for(let j=0;j<n;j++){
   const y=783+(j-(n-1)/2)*dy,show=out(t,z.at[j]-.05,.26)
   if(j>0)line(230,y-dy*.5,873,y-dy*.5,'#ad895b60',2)
   ring(221,y,36,ink,2)
   type(String(j+1),221,y,39,ink,'b',65)
   group(8*(1-show),0,0,1,()=>{
    type(z.steps[j],304,y,Math.min(66,551/z.steps[j].length),ink,'b',560,0,'left')
   },show)
  }
  let target=0
  for(let i=1;i<n;i++)target+=ease(t,z.at[i]-.23,.39)
  const y=777+(target-(n-1)/2)*dy
  charm(0,922,y-64,188,-8)
 }
 function eventMotion(z,t){
  const a=z.at[0],p=ease(t,a,.98),x=540,y=764
  const retro=z.event==='retrograde',way=retro?-1:1
  if(z.event==='ingress'){
   crest(z.event_sign,721,y-28,414,t)
   orbit(570,y,391,187,-12,.43)
   const u=224+296*p
   planet(z.planet,u,y+64-54*sin(pi*p),322,t)
  }else if(z.event==='aspect'||z.event==='eclipse'){
   const r=z.event==='eclipse'?mix(318,65,p):245
   planet(z.planet,x-r,y-27,355,t)
   planet(z.other_planet,x+r,y+27,303,t,z.phase)
  }else{
   const start=-way*192,end=way*192
   orbit(x,y+55,418,175,-12,.61)
   planet(z.planet,x+mix(start,end,p),y-53*sin(pi*p),447,t)
   if(t>a&&p<1)trail(x+start,y+184,x+end,y+184,p,28)
  }
  words(z.labels[0],540,1102,58,k,'b',864,3)
 }
 function wheel(z,t){
  const names=z.signs,at=z.at
  const k=Math.max(0,at.filter(s=>t>=s).length-1)
  const pos=names[k],a=out(t,at[k],.34)
  if(names.length===1){
   crest(pos,540,752,548,t);words(pos,540,1109,72,'gold','song',767,6)
  }else{
   const cx=540,cy=784,r=304
   orbit(cx,cy,r,r,0,.73,2.3)
   for(let j=0;j<names.length;j++){
    const angle=j*tau/names.length-pi/2
    const x=cx+r*cos(angle),y=cy+r*sin(angle)
    fade(j===k?1:.74,()=>crest(names[j],x,y,j===k?148:119,t))
   }
   glow(540,781,259,255,'#271647',.8)
   words(pos,540,767+7*(1-a),78,'gold','song',393,4)
   divider(540,837,319,t)
  }
 }
 function clearSpace(z,t){
  // The book stays. Gather loose sheets, then take them away.
  const a=z.at[0],tidy=ease(t,a-.06,.42),remove=ease(t,a+.22,.62)
  const surface=grad(0,556,0,1000,[[0,'#342359d5'],[.4,'#593b78ed'],[1,'#201543f1']])
  group(0,0,0,1,()=>{
   shadow(32,1,26,'#2613498f')
   rect(75,547,930,452,46,metal(70,547,996,999));clear()
   rect(78,550,924,445,43,surface)
   rect(99,568,883,404,36,'#291941c4')
   glow(515,693,425,275,'#c88cdf',.33)
   for(const s of [-1,1])for(const v of [-1,1])spark(540+s*408,768+v*168,10,t)
  })
  mask(34,419,1012,603,()=>{
   charm(2,326,758,397,-9)
   charm(0,855,757,250,14)
   const origins=[[477,767,-21],[803,770,18],[605,688,-12],[672,819,7]]
   origins.forEach(([x,y,r],i)=>{
    const dx=mix(x,664+i*3,tidy)+611*remove
    const dy=mix(y,746+i*4,tidy)-68*sin(pi*remove)-85*remove
    group(dx,dy,r*(1-tidy)+3*remove,1,c=>{
     shadow(14,5,9,'#1608307e')
     rect(-109,-137,218,277,8,grad(-75,-143,0,141,[[0,'#ffffff'],[1,'#f0e5ff']]));clear()
     rect(-76,-97,104,16,4,'#773f8b')
     for(let n=0;n<6;n++)rect(-75,-51+n*20,n===5?79:151,6,3,'#a298c0')
     line(-75,83,76,83,'#bf994d',2)
     if(i===3){ring(54,96,19,'#89466e',3);X.star(54,96,12,'#89466e')}
    })
   })
  })
  if(remove>.7)fade((remove-.7)/.3,()=>spark(657,682,17,t))
  words(z.labels[remove>.53?1:0],540,1083,62,'gold','b',867,3)
 }
 const painters={'moon-window':windowScene,'wish-steps':steps,'event-motion':eventMotion,'sign-index':wheel,'clear-space':clearSpace}
 function paint(z,t){
  words(z.deck,540,159,50,k,'b',883,5)
  divider(540,230,635,t)
  words(z.title,540,338,Math.min(109,891/z.title.length),white,'song',932,2,'center',2.1)
  painters[z.recipe](z,t)
  return ''
 }
 return {heading,paint,painters}
}
