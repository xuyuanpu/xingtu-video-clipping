'use strict'
// Printed props. All coordinates are in the scene's local page, in pixels.
module.exports=function props(X){
 const {A,ctx,pi,tau,cos,sin,min,max,round,mix,clamp,group,fade,shadow,clear,box,path,poly,line,disc,ring,rect,mask,star,brush,fill,stroke,cut,type,portrait}=X
 const {ink,deep,navy,jade,mint,red,brick,gold,sand,paper,white,grey}=X.col
 const {metal,glass,shine,spark,prop,charm,glow}=X.sky
 function face(id,x,y,w,h,deg=0,edge=9){
  group(x,y,deg*.32,1,c=>{
   const sw=A.cast.width/3,sh=A.cast.height/2,k=max(w/(sw-10),h/(sh-10))
   const r=Math.min(w,h)/2
   glow(0,0,r+47,r+47,'#dfbfee',.37)
   shadow(19,2,9,'#26153e9d')
   disc(0,0,r+edge,metal(-r,-r,r,r));clear()
   disc(0,0,r+3,navy)
   X.circle(0,0,r);c.clip();c.imageSmoothingQuality='high'
   c.drawImage(A.cast,sw*(id%3)+(sw-w/k)*.5,sh*Math.floor(id/3)+(sh-h/k)*.43,w/k,h/k,-w/2,-h/2,w,h)
  })
 }
 function check(x,y,k=1,p=1,color=jade){
  group(x,y,-6,k,()=>{if(p>0)line(-27,-3,mix(-27,-5,clamp(p*3)),mix(-3,21,clamp(p*3)),color,13)
   if(p>.33)line(-5,21,mix(-5,37,clamp((p-.33)*1.5)),mix(21,-29,clamp((p-.33)*1.5)),color,13)})
 }
 function emphasis(x,y,angle,k=1,col=red){
  group(x,y,angle,k,()=>{for(let i=-1;i<=1;i++)group(0,0,i*28,1,()=>poly([[-4,-20],[-9,-58-i*5],[8,-56-i*4],[3,-20]],col))})
 }
 function talk(x,y,side,p,color=paper,words='',t=0,icon=null){
  if(p<=0)return
  const w=words?min(440,words.length*44+60):155,h=words?96:81
  group(x,y+12*(1-p),0,p,c=>{
   shadow(10,1,6);rect(-w*.5-3,-h*.5-3,w+6,h+6,h*.53,metal(-w/2,0,w/2,h));clear()
   rect(-w*.5,-h*.5,w,h,h*.49,color)
   poly([[side*w*.19,h*.4],[side*w*.31,h*.84],[side*w*.335,h*.32]],color)
   const b=[navy,ink,jade,deep,red,brick].includes(color)?white:ink
   if(icon){icon(b);return}
   if(words&&!X.silent())return type(words,0,-1,42,b,'b',w-34)
   for(let i=-1;i<=1;i++)disc(i*30,-4*sin(t*7+i*1.2),8,b)
  })
 }
 function coin(x,y,s=1,turn=0,kind=0){
  group(x,y,turn,s,()=>{
   disc(2,7,55,'#865336');disc(0,0,55,metal(-41,-48,30,54));ring(0,0,49,'#ba7d36',4)
   ring(0,0,48,paper,3,pi*1.07,.31)
   if(!kind){line(-18,-21,0,1,brick,6);line(18,-21,0,1,brick,6);line(0,1,0,25,brick,6)
    for(let y of [2,13])line(-18,y,18,y,brick,6)}
   else star(0,0,29,paper)
  })
 }
 function wallet(x,y,ids,t,dest){
  group(x,y,0,1,c=>{
   const q=ids.reduce((a,b)=>a+b,0)
   const h=196-q*23
   shadow(18,3,11);rect(-202,-66,404,224,45,metal(-170,-65,192,143));clear()
   rect(-196,-61,392,214,40,glass(-199,-68,160,157))
   rect(-179,-46,358,130,36,deep)
   for(let i=0;i<ids.length;i++){
    const p=ids[i],x0=-132+88*i
    if(p<1)coin(mix(x0,dest[i]?.[0]||0,p),mix(-34,dest[i]?.[1]||0,p)-138*sin(pi*p),.98-.26*p,-16+12*i+253*p)
   }
   rect(-211,1,422,185,38,metal(-187,0,204,181))
   rect(-206,6,412,175,34,X.grad(-128,0,150,179,[[0,'#b396d5'],[.45,'#6b438c'],[1,'#311c59']]))
   c.setLineDash([6,6]);X.rr(-192,17,384,150,26);stroke('#ffe6b891',2);c.setLineDash([])
   rect(98,57,134,73,21,metal(95,57,213,136));rect(103,62,124,63,16,navy)
   disc(136,94,15,metal(124,77,162,106));spark(-67,94,30,t)
  })
 }
 function envelope(x,y,k=1,ang=0,open=0){
  group(x,y,ang,k,()=>{
   shadow(13);rect(-120,-75,240,150,9,metal(-90,-71,102,41));clear()
   poly([[-118,-72],[0,-72-86*open],[118,-72],[0,33]],'#ac90cc')
   if(open>.01)rect(-99,-65-51*open,198,106,4,white)
   poly([[-120,-73],[0,17],[120,-73],[120,71],[-120,71]],'#f7e6ff')
   line(-117,70,-17,9,'#b9927e',5);line(117,70,17,9,'#b9927e',5)
   if(open<1)poly([[-119,-74],[0,15-89*open],[119,-74]],'#fff7ec')
   disc(0,11,23,red);star(0,11,14,paper)
  })
 }
 function sheet(x,y,k=1,deg=0,kind=0,label='',h=292){
  group(x,y,deg,k,()=>{
   shadow(14,5,11);cut(-114,-h/2,228,h,white);clear()
   poly([[114,-h/2],[114,-h/2+47],[67,-h/2]],sand)
   poly([[67,-h/2],[114,-h/2+47],[67,-h/2+47]],gold)
   box(-81,-h/2+41,88,13,kind?brick:jade)
   for(let i=0;i<4;i++)box(-81,-h/2+81+i*23,i===3?106:159,6,'#97aba0')
   if(label)type(label,-5,h/2-53,48,ink,'b',172)
   else {ring(45,h/2-58,30,red,4);check(45,h/2-58,.58,1,red)}
  })
 }
 function folder(x,y,k=1,deg=0,papers=null,label='',color=gold){
  group(x,y,deg,k,()=>{
   shadow(15,5,11);rect(-170,-100,340,219,16,color===gold?'#97754c':ink);clear()
   rect(-165,-132,152,63,15,color===gold?'#97754c':ink)
   if(papers)papers()
   poly([[-170,-57],[184,-57],[167,121],[-169,121]],color)
   line(-158,-49,172,-49,paper,4)
   disc(0,-20,13,paper);disc(0,58,13,paper);line(0,-21,0,55,'#c28435',4)
   if(label){cut(-143,-7,117,92,white);type(label,-84,36,40,brick,'b',107)}
   star(112,64,21,paper)
  })
 }
 function timepiece(x,y,k,turn){
  group(x,y,0,k,()=>{
   shadow();disc(0,0,110,navy);clear();disc(0,0,100,metal(-72,-87,69,61));disc(0,0,93,paper)
   X.ticks(0,0,93,jade,48)
   group(0,0,turn/12+22,1,()=>line(0,0,0,-49,ink,11))
   group(0,0,turn,1,()=>line(0,0,0,-78,red,8))
   disc(0,0,11,brick)
  })
 }
 function receipt(x,y,k,angle,kind,label){
  group(x,y,angle,k,c=>{
   const q=[[-127,-160],[127,-160]]
   for(let i=0;i<=20;i++)q.push([127-i*12.7,159-i%2*11])
   shadow();poly(q,white);clear()
   line(-100,-141,100,-141,jade,6)
   if(kind===0)group(0,-69,0,.91,()=>{
    // A moving delivery bicycle with a rear parcel.
    for(let j of [-54,54])ring(j,17,29,ink,6)
    path([[-54,17],[-22,-19],[4,17],[-54,17]]);stroke(jade,7)
    path([[4,17],[35,-20],[-22,-19],[-37,-42]]);stroke(jade,7)
    line(54,17,26,-43,ink,7);line(23,-43,46,-43,ink,7)
    box(-85,-51,55,42,red);box(-64,-51,11,31,gold);line(-106,-34,-92,-34,red,4)
   })
   if(kind===1)group(0,-72,0,1,()=>{
    for(let i of [0,180])group(0,0,i,1,()=>{ring(0,0,46,jade,8,-.15,.4);poly([[-43,53],[-12,36],[-40,21]],jade)})
    coin(0,0,.52)
   })
   if(kind===2){coin(0,-76,.82);box(-91,-13,172,7,grey)}
   c.setLineDash([8,6]);line(-100,-2,100,-2,grey,2);c.setLineDash([])
   type(label,0,40,46,brick,'black',226)
   for(let i=0;i<39;i++)if(i%4!==0)box(-94+i*4.8,90,2+sin(i*4.8),28,ink)
  })
 }
 return {face,emphasis,check,talk,coin,wallet,envelope,sheet,folder,timepiece,receipt}
}
