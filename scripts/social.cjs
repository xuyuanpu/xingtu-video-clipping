'use strict'
// A relationship is a change in what people do together. No abstract graph.
module.exports=function social(X,P){
 const {group,fade,ease,mix,min,max,out,sin,pi,star,portrait,cut,disc,path,stroke,box,shadow,clear,type,brush,mask,rect,poly,line}=X
 const {ink,brick,paper,white,red,jade,sand,mint,gold,navy}=X.col
 const {face,talk,emphasis,sheet,folder,envelope,check}=P
 function intro(z,t){
  const [a,b,c]=z.at,[me,old,fresh]=z.labels
  const show=out(t,a,.23),send=ease(t,a+(b-a)*.54,(b-a)*.425),fan=ease(t,b,.61),join=ease(t,c,.61)
  // Left and right speakers keep their positions as the group grows.
  const x=mix(300,224,fan),y=mix(795,864,fan),w=mix(313,253,fan)
  for(const [i,id] of [[-1,0],[1,2]]){
   const u=i===-1?x:1080-x
   face(id,u,y,w,w+14,4*i)
   X.sky.words(i===-1?me:old,u,1050,48,white,'b',238,1)
  }
  const before=1-ease(t,a,.34)
  talk(425,565,-1,out(t,.04,.2)*before,jade,'',t)
  talk(677,536,1,out(t,.28,.24)*before,red,'',t+.24)
  // The intermediary presents a printed calling card, which passes left.
  const cx=mix(644,332,send),cy=556-5*sin(pi*send)
  const spread=out(t,b,.51)
  // The right speaker owns the introduction. Show a portrait in HER
  // speech bubble first. Let the card actually leave that bubble.
  if(show>0&&spread<1){
   const say=show*(1-ease(send,.06,.61))
   if(say>0)fade(say,()=>{
    const c=X.ctx()
    shadow(13,2,7)
    rect(483,449,320,211,37,X.sky.metal(470,455,803,667));clear()
    poly([[662,649],[741,701],[718,637]],paper)
    // A gesture from the speaker to the recipient. One ink stroke, no web.
    c.beginPath();c.moveTo(586,691);c.quadraticCurveTo(538,727,467,685);stroke(gold,11)
    poly([[461,724],[437,663],[502,668]],gold)
   })
   group(cx,cy,send*-4,show,()=>{
    shadow(11);cut(-139,-86,278,174,white);clear()
    portrait(1,-55,0,63,sand)
    for(let i=0;i<3;i++)box(31,-33+i*31,87-i*11,i?7:12,i?jade:red)
    star(109,48,14,red)
   },1-spread)
   if(send>.8)emphasis(185,602,-86,show*(1-spread),red)
  }
  if(fan>0){
   const midx=mix(332,538,fan),midy=mix(556,752,fan)+104*join
   const f=mix(191,251,fan)-22*join
   fade(fan,()=>face(1,midx,midy,f,f+22,2))
   fade(fan,()=>X.sky.words(fresh,538,1050,48,gold,'black',250,1))
   const hello=out(t,b+.46,.32)*(1-ease(t,c-.28,.29))
   talk(763,540,1,hello,red,'',t)
   talk(325,550,-1,out(t,b+.73,.28)*(1-ease(t,c-.28,.29)),jade,'',t+.4)
  }
  // The second introduction adds two different people, keeping all three.
  if(join>0){
   for(const [i,id]of [[-1,3],[1,5]]){
    const p=out(t,c+(i+1)*.088,.44)
    group(540+i*134,563+155*(1-p),i*5,1,()=>face(id,0,0,217,197),p)
   }
   talk(198,570,-1,out(t,c+.41,.28),jade,'',t)
   talk(884,553,1,out(t,c+.52,.25),red,'',t+.4)
  }
  return ''
 }
 function narrow(z,t){
  const k=ease(t,z.at[0],.74)
  for(const [i,id]of [3,1,4,5].entries()){
   const s=i<2?-1:1
   fade(1-k,()=>face(id,540+(i-1.5)*222+s*175*k,610-134*k,192,186,(i-1.5)*7))
  }
  const keep=out(t,z.at[0]-.21,.39)
  if(keep>0)group(540,864-116*k,0,1,c=>{
   c.scale(1.97,1);X.ring(0,0,218,gold,5,-1.73,.97*keep)
  },1-out(t,z.at[0]+.59,.42))
  face(0,344,904-116*k,250+65*k,250+76*k,-5)
  face(2,736,904-116*k,250+65*k,250+76*k,5)
  talk(406,567,-1,k,jade,'',t);talk(670,530,1,out(t,z.at[0]+.46,.35),red,'',t)
  return z.labels[Number(k>.5)]
 }
 function assist(z,t){
  const a=z.at[0],p=ease(t,a,.96),end=out(t,a+.89,.37)
  face(0,254,695,288,292,-4);face(2,821,695,288,292,5)
  sheet(310,959,.84,-12)
  group(310,959,-12,.84,()=>{
   box(-10,49,91,82,white)
   const c=X.ctx()
   c.setLineDash([8,7]);X.rr(-15,48,84,72,6);stroke(brick,4)
  })
  if(p<1)group(347,1025,-12,1,()=>{disc(0,0,26,red);line(0,-14,0,1,paper,7);disc(0,12,4,paper)},1-p)
  if(p<.8)emphasis(851,851,35,.85*(1-p),red)
  const drop=ease(t,a+.75,.42)
  group(805-458*p,954-163*sin(pi*p)+70*drop,-8+17*p,.91-.63*drop,()=>{
   envelope(0,0,1,0,drop)
  })
  if(end>0){disc(374,1021,48*end,jade);check(374,1021,.94,end,white)}
  talk(571,645,1,end,jade,'',t)
  return z.labels[Number(end>.2)]
 }
 function join(z,t){
  const a=z.at[0],p=ease(t,a,.83),q=out(t,a+.77,.46)
  face(0,238,656,266,266,-5);face(2,840,656,266,266,5)
  const document=(s)=>group(540+s*mix(325,113,p),982-141*p-67*sin(pi*p),s*mix(12,0,p),.98,()=>{
   // Two plans have to meet at the roof ridge to make one complete house.
   shadow(8,2,6);cut(-115,-144,230,292,white);clear()
   group(0,0,0,1,c=>{
    c.scale(-s,1)
    box(-63,-9,178,105,s<0?mint:sand)
    poly([[-84,0],[115,-109],[115,-75],[-49,17]],s<0?jade:brick)
    box(72,28,44,68,ink)
    box(-23,19,61,52,white)
    box(-17,25,49,40,jade)
    line(7,24,7,66,white,4);line(-18,45,32,45,white,4)
    line(-74,96,113,96,ink,5)
   })
  })
  folder(540,969,1.2,0,()=>{},'',gold)
  document(-1);document(1)
  mask(292,936,508,221,()=>folder(540,969,1.32,0,null,'',gold))
  if(q>0)group(540,1000,0,q,()=>{disc(0,0,60,jade);check(0,0,1.15,q,white)})
  return z.labels[Number(q>.02)]
 }
 return {introduce:intro,narrow,assist,join}
}
