'use strict'
module.exports=function jackets(X,P){
 const {A,o,ctx,createCanvas,layer,group,shadow,clear,box,line,disc,ring,mask,grad,photo,starfield}=X
 const {stage,words,divider,metal,glow,spark,crest,planet,frame,charm}=X.sky
 const {navy,gold,white,paper}=X.col
 function live(cam,x,y,r){
  const [sx,sy,d]=o.portrait
  glow(x,y,r+105,r+105,'#f4cdff',.66)
  shadow(23,3,11,'#16093d9e');disc(x,y,r+10,metal(x-r,y-r,x+r,y+r));clear()
  disc(x,y,r+3,paper)
  mask(x-r,y-r,r*2,r*2,c=>{c.imageSmoothingQuality='high';c.drawImage(cam,sx,sy,d,d,x-r,y-r,r*2,r*2)},r)
  spark(x+.72*r,y-.72*r,28)
 }
 function paint(i,cam){
  const {title:[a,b],sub}=o.covers[i]
  return layer(createCanvas(1080,1440),c=>{
   c.imageSmoothingQuality='high'
   group(0,-131,0,1,()=>stage(.5))
   if(i===0){
    if(o.zodiac&&A.hero)photo(A.hero,0,0,1080,1112,.049,.4)
    else if(o.zodiac)crest(o.zodiac,487,551,940,0)
    else if(o.event)planet(o.event.planet,540,458,699,0,o.event.phase)
    else photo(A.hero,0,0,1080,1206,.15,.4)
    box(0,640,1080,800,grad(0,651,0,1410,[[0,'#1a0e3d00'],[.44,'#211148d8'],[1,'#241748cf']]))
    live(cam,875,762,139)
    words(o.edition,540,112,57,'gold','b',812,10)
    divider(540,174,641)
    words(a,539,958,172,'gold','song',886,12,'center',3)
    words(b,540,1148,117,white,'b',861,5,'center',1)
    divider(540,1252,708)
    words(sub,540,1322,57,paper,'b',882,5)
   }else if(i===1){
    live(cam,540,408,269)
    divider(540,751,678)
    words(a,540,879,157,'gold','song',893,7,'center',2.8)
    words(b,540,1080,152,white,'song',903,7,'center',2.8)
    words(sub,540,1280,65,'gold','b',865,4)
    spark(153,522,27);spark(875,282,16)
   }else{
    const subject=o.covers[i].panel
    if(subject==='cast'){
     P.face(0,238,431,271,278);P.face(2,842,435,267,272)
     P.face(1,538,242,248,270);P.talk(423,507,1,1,paper)
    }else if(Number.isInteger(subject)){
     frame(45,89,990,660,104);mask(45,89,990,660,()=>X.panel(subject,45,89,990,660),104)
    }else if(o.zodiac)crest(o.zodiac,510,425,644,0)
    else if(o.event)planet(o.event.planet,540,434,605,0,o.event.phase)
    else charm(2,540,439,600)
    live(cam,842,729,153)
    words(sub,85,834,48,'gold','b',573,2,'left',.4)
    words(a,541,1027,128,white,'song',913,5,'center',2)
    words(b,541,1210,142,'gold','song',928,5,'center',2.8)
    divider(540,1347,722)
   }
   starfield(13,17,1030,100,13,0)
  })
 }
 return {paint}
}
