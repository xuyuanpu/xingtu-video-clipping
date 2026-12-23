'use strict'
// The sky is scenery. Planet position, the sign being discussed and actors
// in a life example are independent inputs.
const SIGNS='白羊 金牛 双子 巨蟹 狮子 室女 天秤 天蝎 射手 摩羯 水瓶 双鱼'.split(' ').map(x=>x+'座')
const PLANETS=['水星','金星','火星','木星','土星','天王星','海王星','月亮','太阳']
function celestial(X){
 const {A,o,ctx,pi,tau,cos,sin,min,max,clamp,group,fade,layer,createCanvas,shadow,clear,box,poly,line,disc,ring,rect,mask,grad,star,type,photo,starfield,rnd}=X
 const {navy,ink,deep,gold,paper,white,mint}=X.col
 const memo=new Map()
 function cache(k,w,h,fn){
  if(!memo.has(k))memo.set(k,layer(createCanvas(w,h),fn))
  return memo.get(k)
 }
 function glow(x,y,rx,ry,col,alpha=.5){
  group(x,y,0,1,c=>{
   c.scale(rx,ry);const g=c.createRadialGradient(0,0,0,0,0,1)
   g.addColorStop(0,col);g.addColorStop(.46,col+'62');g.addColorStop(1,col+'00')
   box(-1,-1,2,2,g)
  },alpha)
 }
 const metal=(x,y,u,v)=>grad(x,y,u,v,[[0,'#ac7d5e'],[.17,'#ffe2a6'],[.31,'#fffbe2'],[.46,'#d0a673'],[.63,'#ffe8bb'],[.88,'#ffffe9'],[1,'#c48d5f']])
 const glass=(x,y,u,v)=>grad(x,y,u,v,[[0,'#a491baa1'],[.46,'#513985da'],[1,'#281947f5']])
 const shine=(x,y,z)=>grad(x,y-z*.54,x,y+z*.58,[[0,'#fffcf0'],[.3,'#fff1cf'],[.72,'#ffe2a3'],[1,'#eab878']])
 function words(s,x,y,sz,color=white,face='song',len=923,sp=2,align='center',edge=1.6){
  group(0,0,0,1,()=>{
   shadow(11,0,4,'#1a0c4282')
   type(s,x,y,sz,color==='gold'?shine(x,y,sz):color,face,len,sp,align,edge)
  })
 }
 function spark(x,y,r,t=0,color='#ffeac0'){
  const a=r*(.95+.14*sin(t*2.1))
  glow(x,y,r*2,r*2,color,.39);star(x,y,a,color,0)
  star(x,y,a*.55,white,0)
 }
 function orbit(x,y,rx,ry,deg=0,alpha=.66,width=1.8,ta=0,p=1,col=gold){
  group(x,y,deg,1,c=>{
   c.beginPath();c.ellipse(0,0,rx,ry,0,ta,ta+tau*clamp(p))
   c.strokeStyle=col;c.lineWidth=width;c.stroke()
  },alpha)
 }
 function divider(x,y,w,t=0){
  group(x,y,0,1,c=>{
   for(const k of [-1,1])line(k*29,0,k*w/2,0,grad(k*28,0,k*w/2,0,[[0,'#ffebc0'],[.71,'#edcc92a6'],[1,'#ffedbf00']]),2)
   ring(0,0,11,gold,1.6);spark(0,0,19,t)
   for(const k of [-1,1])star(w*.305*k,0,6.5,gold)
  })
 }
 function stage(t=0,top=false){
  const h=top?516:1920
  const bg=cache(top?'vault':'sea',1080,h,c=>{
   if(top)c.drawImage(A.ocean,0,0,A.ocean.width,A.ocean.width*h/1080,0,0,1080,h)
   else photo(A.ocean,0,0,1080,h)
   box(0,0,1080,h,grad(0,0,0,h,!top?
    [[0,'#130d3c67'],[.36,'#47236836'],[.58,'#55276616'],[.72,'#2d194e6b'],[.88,'#170f40a8'],[1,'#180e4695']]:
    [[0,'#2a134f4a'],[.64,'#34196467'],[1,'#22143a99']]))
   glow(880,136,458,344,'#a24cc7',.25)
   if(!top){glow(173,860,460,590,'#9164e3',.33);glow(754,992,568,462,'#ffbccc',.18)}
  })
  ctx().drawImage(bg,0,0)
  starfield(52,23,978,top?463:1364,top?19:39,t,.76)
  if(top)return
  for(let i=0;i<9;i++){
   let p=(t*.086+i*.103)%1
   let x=525+147*sin(i*751)*p,y=1113+p*p*386
   glow(x,y,22+p*54,2+p*3,'#ffe5a7',.4*(1-p))
  }
  for(let i=0;i<11;i++){
   const x=(55+i*149+9*sin(t*.52+i*11))%1060,y=1610-((t*13+i*147)%1180)
   const alpha=.44*(.62+.38*sin(t+i*25))
   fade(alpha,()=>disc(x,y,i%3===0?3:2,white))
  }
 }
 function tile(asset,cols,rows,id,x,y,size,angle=0){
  const img=A[asset];if(!img)throw Error('Missing atlas '+asset)
  if(!(id>=0&&id<rows*cols))throw Error('Unknown cell '+asset+' #'+id)
  const w=img.width/cols,h=img.height/rows
  group(x,y,angle,1,c=>{c.imageSmoothingQuality='high'
   c.drawImage(img,id%cols*w+2,Math.floor(id/cols)*h+2,w-4,h-4,-size/2,-size/2,size,size)
  })
 }
 function crest(sign,x,y,d,t=0){
  const id=SIGNS.indexOf(sign);if(id<0)throw Error('Missing sign '+sign)
  const art=cache('zodiac'+id,510,510,c=>{
   tile('zodiac',4,3,id,255,255,464)
   c.globalCompositeOperation='destination-in'
   const g=c.createRadialGradient(255,250,155,255,255,241)
   g.addColorStop(0,'#ffffffff');g.addColorStop(.52,'#ffffffed');g.addColorStop(1,'#ffffff00')
   box(0,0,510,510,g)
  })
  glow(x,y,d*.75,d*.64,'#9462df',.47)
  orbit(x,y,d*.486,d*.486,12,.56,1.6,-1.49+t*.05,.72)
  ctx().drawImage(art,x-d*.5,y-d*.5,d,d)
  spark(x+d*.355,y-d*.339,17,t)
 }
 function prop(id,x,y,d,angle=0){
  glow(x,y,d*.71,d*.65,'#bc8af2',.32);tile('props',3,2,id,x,y,d,angle)
 }
 function charm(id,x,y,d,angle=0){tile('charms',2,2,id,x,y,d,angle)}
 function planet(name,x,y,d,t=0,phase='full'){
  const id=PLANETS.indexOf(name)
  if(id===-1)throw Error('Missing planet '+name)
  glow(x,y,d*.7,d*.7,id===8?'#ffb365':'#c3adff',.51)
  if(phase==='new'&&name==='月亮'){
   glow(x,y,d*.57,d*.57,'#ffe9cc',.38)
   disc(x,y,d*.403,metal(x-d*.4,y-d*.4,x+d*.35,y+d*.34))
   disc(x-d*.003,y-d*.003,d*.393,'#23173f')
   fade(.19,()=>tile('planets',3,3,7,x,y,d*.92))
   spark(x+d*.284,y+d*.283,d*.079,t)
  }else tile('planets',3,3,id,x,y,d)
 }
 function trail(x,y,u,v,k,h=65){
  if(k<=0)return
  const px=f=>x+(u-x)*f,py=f=>y+(v-y)*f-h*sin(pi*f)
  for(let i=0;i<29;i++){
   const p=k-i*.009
   if(p<=0)continue
   fade((1-i/29)*.87,()=>disc(px(p),py(p),3*(1-i/33),gold))
  }
  spark(px(k),py(k),14,k)
 }
 function frame(x,y,w,h,r=38){
  group(0,0,0,1,c=>{
   shadow(30,2,15,'#170c3d83');rect(x-8,y-8,w+16,h+16,r+7,metal(x,y,x+w,y+h));clear()
   rect(x-4,y-4,w+8,h+8,r+3,deep)
  })
 }
 return {glow,metal,glass,shine,words,spark,orbit,divider,stage,tile,crest,prop,charm,planet,trail,frame,signs:SIGNS,planets:PLANETS}
}
module.exports={celestial,SIGNS,PLANETS}
