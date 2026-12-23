'use strict'
module.exports=function page(X,P,cases){
 const {A,o,ctx,createCanvas,W,H,layer,group,fade,shadow,clear,box,path,fill,stroke,poly,line,circle,disc,ring,rect,rr,mask,grad,star,type,brush,portrait,photo,cut,ticks,starfield,pi,tau,cos,sin,abs,min,max,round,clamp,smooth,mix,ease,out,rnd,width,font,statistics}=X
 const {navy,ink,deep,jade,mint,red,brick,gold,sand,paper,white,grey}=X.col
 const {face,emphasis,check,talk,coin,wallet,envelope,sheet,folder,timepiece,receipt,book}=P
 const head=o.headroom,scene=key=>cases.all.includes(key),D=8
 const screens=new Map()
 function cache(name,w,h,fn){
  if(!screens.has(name))screens.set(name,layer(createCanvas(w,h),fn))
  return screens.get(name)
 }
 const {words,glow,spark,stage,divider,orbit,prop,charm,planet,crest,metal,shine}=X.sky
 const extra=require('./ritual.cjs')(X)
 function sign(z,t){
  if(o.zodiac&&o.assets.hero){
   const g=ctx();g.drawImage(cache('hero',W,516,()=>{
    photo(A.hero,0,0,W,516,.47,.32)
    box(446,0,634,516,grad(446,0,1080,0,[[0,'#23193900'],[1,'#24153a2c']]))
   }),0,0)
   spark(293,22,18,t)
   starfield(555,64,468,388,17,t,.82)
  }else if(o.zodiac){
   crest(o.zodiac,253,252,438,t)
  }else if(A.hero){
   photo(A.hero,0,0,W,516,.5,.5)
  }
 }
 function glint(x,y,w,k){
  if(k<=0)return
  group(x,y,-1,1,c=>{
   const r=w*k
   c.beginPath();c.moveTo(0,2);c.quadraticCurveTo(r*.64,-7,r,0)
   X.stroke(metal(0,0,w,0),3)
   if(k<1)spark(r,0,15,k)
  })
 }
 // Composite both sides of a title wipe on the same layer. Apply the
 // original feather once, without touching the live camera underneath.
 const plate=createCanvas(W,516)
 const feather=layer(createCanvas(W,516),()=>{
  box(0,0,W,516,grad(0,0,0,516,[
   [0,'#ffffff'],[.901,'#ffffff'],[.92,'#fffffff8'],
   [.946,'#ffffff85'],[.98,'#ffffff14'],[1,'#ffffff00']
  ]))
 })
 function header(z,t,wipe=null){
  layer(plate,g=>{
   g.clearRect(0,0,W,516)
   // In the monthly rundown the stage and divider hold still. Swap the
   // entire phrase at the cue instead of cutting through individual glyphs.
   if(z.monthly_overview&&wipe&&wipe.z.monthly_overview){
    titleArt(z,t,smooth(1-2*wipe.width/W))
   }else{
    titleArt(z,t)
    if(wipe&&wipe.width>0)mask(wipe.x,0,wipe.width,516,()=>titleArt(wipe.z,wipe.t))
   }
   g.globalCompositeOperation='destination-in'
   g.drawImage(feather,0,0)
  })
  ctx().drawImage(plate,0,0,W,head)
 }
 function smallPlanet(z,t){
  const at=z.at[0]
  orbit(0,0,164,163,40,.64,1.8,t*.074,.87)
  if(z.variant==='sequence'){
   const follow=ease(t,at+.35,.71)
   // Keep the two bodies separate. The narration says "one after another".
   planet(z.planet,-77*follow,-67*follow,251-74*follow,t)
   fade(follow,()=>planet(z.other_planet,76-24*follow,104-36*follow,204,t))
  }else{
   const d=z.variant==='retrograde'?-1:1,k=ease(t,at,.99)
   planet(z.planet,d*(k-.5)*44,-12-10*sin(pi*k),277,t)
   if(k>.004){
    // Short curved arrow follows the spoken change of direction.
    const point=p=>[d*(p-.5)*268,107+53*sin(pi*p)]
    path(Array.from({length:33},(_,i)=>point(i/32*k)))
    stroke('#ffe4a2',4.8)
    const [x,y]=point(k),angle=Math.atan2(53*pi*cos(pi*k),268*d)*180/pi
    group(x,y,angle,min(1,k*5),()=>{
     glow(0,0,27,27,'#ffd67e',.45)
     poly([[5,0],[-19,-11],[-15,0],[-19,11]],'#fff0bf')
    })
   }
  }
  spark(-130,-98,17,t)
 }
 function titleArt(z,t,visibility=1){
   stage(t,true)
   if(z.recipe==='front'){
    const [b,a,d]=z.at,k=b===undefined?0:ease(t,b-.05,.53),signTitle=z.title,month=z.deck
    fade(1-k,()=>sign(z,t))
    if(k<1){
     fade(1-k,()=>{
      const y=200-55*k
      words(signTitle,763,y,153,'gold','song',476,5,'center',2.8)
      divider(760,313,531,t)
      words(month,764,391-27*k,60,white,'b',498,2)
     })
    }
    if(k>0)fade(k,()=>{
     words(signTitle+'  ·  '+month,540,91,51,'gold','b',889,4)
     divider(540,156,718,t)
     const first=out(t,a-.115,.27),second=d===undefined?0:out(t,d-.125,.27)
     fade(1-first,()=>words(z.prompt||(o.kind==='monthly'?'本月重点':'本期重点'),540,311,113,paper,'song',724,11,'center',2))
     for(const [i,words0]of z.focus.entries()){
      const q=i?second:first,yy=z.focus.length===1?312:247+i*145,sz=106
      const face='focus'
      const wa=width(words0[0],sz,face),wb=width(words0[1],sz,face)
      if(wa+wb>898)statistics.issues.add('开场重点需换波')
      group(540-(wa+wb)/2,16*(1-q),0,1,()=>{
       words(words0[0],0,yy,sz,white,face,wa+1,0,'left',0)
       words(words0[1],wa,yy,sz,'gold',face,wb+1,0,'left',0)
       glint(wa-4,yy+66,wb+8,out(t,(i?d:a)+.055,.47))
      },q)
     }
    })
   }else if(z.recipe==='closing'){
    words(z.title+'  ·  '+z.deck,540,91,54,'gold','b',847,4)
    divider(540,153,769,t)
    for(let i=0;i<2;i++){
     const k=ease(t,z.at[i],.39)
     words(z.labels[i],540,250+i*132,96,i===1&&k>.1?'gold':white,'song',858,6,'center',2.2)
     if(k>0)fade(k,()=>{spark(230,248+132*i,16,t);spark(850,248+132*i,16,t)})
    }
   }else if(z.recipe==='search'){
    const k=ease(t,z.at[0]-.37,.41)
    group(0,5*sin(.87*t),0,1,()=>charm(3,238,251,369))
    words(z.deck,713,121,50,'gold','b',560,5)
    divider(709,184,560,t)
    words(z.labels[0],718,285,124,white,'song',562,8,'center',2.3)
    fade(k,()=>words(z.labels[1],712,413,51,'gold','b',594,3))
    if(z.at[1]!==undefined)glint(563,366,319,ease(t,z.at[1],.5))
   }else if(z.recipe==='host'){
    const id=z.motif,v=z.variant,k=out(t,-.16,.49)
    const x=219,y=247+6*sin(t*.8)
    group(x-39*(1-k),y,0,1,()=>{
     if(id==='moon'){
      orbit(0,0,164,163,40,.64,1.8,t*.074,.87)
      planet('月亮',0,0,328,t,z.phase==='full'?'full':'new')
      spark(-130,-98,17,t)
     }else if(id==='planet')smallPlanet(z,t)
     else if(id==='map')prop(5,0,0,327,-11+12*k)
     else if(id==='coins'){
      prop(v==='wallet'?4:v==='receipt'?3:1,0,0,363,-3+5*k)
     }else if(id==='folder'){
      if(v==='clock')prop(0,0,0,329)
      else if(v==='pause')charm(1,0,0,338,6*sin(t*2))
      else if(v==='check')charm(0,0,0,314,-6)
      else prop(2,0,0,352,-6+4*k)
     }else if(id==='book'){
      if(v==='action')prop(3,0,0,332,-5)
      else charm(2,0,0,353,-5)
     }else if(id==='hero'&&o.zodiac)crest(o.zodiac,0,0,360,t)
     else charm(0,0,0,310)
    },visibility)
    const n=z.title.length
    divider(693,217,607,t)
    fade(visibility,()=>{
     words(z.deck,699,148,50,'gold','b',573,4)
     words(z.title,695,324+11*(1-k),min(105,594/n),white,'song',612,1,'center',2.3)
    })
   }else extra.heading(z,t)
 }
 // Caption is the final layer. Lay out once with actual font advances.
 function caption(cue){
  if(!cue||X.silent())return
  const tokens=cue.t.split(/(\{[^}]+\})/).filter(Boolean).map(v=>[v.replace(/[{}]/g,''),v.startsWith('{')?gold:white])
  const face='b' // XT Bold. Keep the heavier display weight for opening lines.
  const measure=size=>tokens.reduce((sum,[v])=>sum+width(v,size,face),0)
  let size=88
  while(measure(size)>944&&size>84)size--
  let w=measure(size)
  if(w>944)statistics.issues.add('字幕过宽 '+cue.t)
  statistics.captionWidth=max(statistics.captionWidth,w)
  statistics.captionMin=min(statistics.captionMin,size)
  ctx().drawImage(cache('sub'+cue.t,1080,155,c=>{
   font(size,face);c.textBaseline='middle';c.textAlign='left';c.lineJoin='round'
   const x0=(1080-w)/2
   for(let i=0;i<2;i++){
    let x=x0
    if(i===0)shadow(8,0,5,'#150b2d9f');else clear()
    for(const [u,col]of tokens){
     if(i===0){c.strokeStyle='#271940';c.lineWidth=10;c.strokeText(u,x,72)}
     else {c.fillStyle=col;c.fillText(u,x,72)}
     x+=c.measureText(u).width
    }
   }
   clear()
  }),0,1419)
 }
 function camera(cam,p){
  const [sx,sy,d]=o.portrait,fx=sx+d/2,fy=sy+d/2
  const r=128,zoom=mix(1,2*r/d,p)
  const dx=mix(fx,218,p)-fx*zoom,dy=mix(fy,1277,p)-fy*zoom
  const crop=p+(1-p)*sin(pi*p)*.29
  const x=dx+sx*zoom*crop,y=dy+sy*zoom*crop
  const w=mix(W,d,crop)*zoom,h=mix(H,d,crop)*zoom
  const rad=min(w,h)*.5*(1-(1-p)**2)
  const c=ctx()
  if(p>.01){const rim=7*p;shadow(15*p,3,5);rect(x-rim,y-rim,w+2*rim,h+2*rim,rad+rim,metal(x,y,x+w,y+h));clear()}
  mask(x,y,w,h,()=>{c.imageSmoothingQuality='medium';c.drawImage(cam,dx,dy,W*zoom,H*zoom)},rad)
 }
 function byline(n){
  if(o.presenter){
   const {box:[x,y,w,h],times:[a,b,u,v]}=o.presenter
   const q=ease(n,a,b-a)*(1-ease(n,u,v-u))
   if(q>0){
    if(!A.introCard||A.introCard.width!==w||A.introCard.height!==h)throw Error('缺少完整的讲者介绍贴图')
    fade(q,()=>ctx().drawImage(A.introCard,x,y,w,h))
    ;(statistics.introFrames??=[]).push([n,+q.toFixed(5)])
   }
   return
  }
  if(!o.credit)return
  if(o.credit.replace(/\s/g,'').includes('陈安逸'))throw Error('陈安逸首屏不能只显示姓名')
  const t=n/30
  const q=ease(t,.12,.36)*(1-ease(t,3,.34))
  if(q>0)group(169,681+9*(1-q),0,1,()=>{
   shadow(14,0,6,'#27193782');rect(-113,-54,226,108,27,'#2a184bb9');clear()
   rr(-113,-54,226,108,27);stroke(metal(-115,-55,112,58),2.5)
   words(o.credit,0,-1,49,'gold','song',203,3,'center',1.2)
   spark(-79,52,9,t)
  },q)
 }
 function paint(n,cam){
  const k=o.scenes.findIndex(z=>n>=z.first&&n<z.last)
  if(k<0)throw Error('uncovered frame '+n)
  const s=o.scenes[k],prev=o.scenes[k-1],next=o.scenes[k+1],t=n/30,c=ctx()
  const current=scene(s.recipe)
  const other=prev&&n-s.first<D?prev:(next&&s.last-n<=D?next:null)
  const program=z=>cases.paint(z,max(0,t-z.start))
  const print=z=>header(z,max(0,t-z.start))
  if(other&&scene(other.recipe)!==current){
   const center=other===prev?s.first:s.last
   const p=ease(n+.5,center-D,D*2),a=scene(other===prev?s.recipe:other.recipe)?p:1-p
   program(current?s:other);camera(cam,a)
   if((current?other:s).recipe!=='source')fade(1-ease(a,.08,.5),()=>print(current?other:s))
  }else if(current){
   program(s)
   if(other&&scene(other.recipe)){
    const center=other===prev?s.first:s.last,amt=ease(n+.5,center-D,2*D)
    if(other===prev)mask(1080*amt,0,1080*(1-amt),H,()=>program(other))
    else mask(0,0,1080*amt,H,()=>program(other))
    line(1080*amt,0,1080*amt,H,gold,7)
   }
   camera(cam,1)
  }else{
   c.drawImage(cam,0,0)
   if(s.recipe!=='source'){
    let wipe=null
    if(other&&!scene(other.recipe)&&other.recipe!=='source'){
     const left=other===prev,center=left?s.first:s.last,x=W*ease(n+.5,center-6,12)
     wipe={x:left?x:0,width:left?W-x:x,z:other,t:max(0,t-other.start)}
    }
    header(s,max(0,t-s.start),wipe)
   }
   if(o.presenter||k===0)byline(n)
  }
  const cue=o.cues.find(z=>z.s<=t&&z.e>t)
  if(cue)caption(cue)
  statistics.body++
 }
 return {paint,header,caption}
}
