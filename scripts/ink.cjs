'use strict'
// Drawing primitives shared by contact sheets, motion and 3:4 jackets.
const lib=require(process.env.CANVAS_LIB||'@napi-rs/canvas')
const {createCanvas,GlobalFonts,loadImage,ImageData}=lib
const W=1080,H=1920,pi=Math.PI,tau=2*pi,{cos,sin,abs,min,max,round,sqrt}=Math
const col={navy:'#2b2054',ink:'#32224e',deep:'#171137',jade:'#665397',mint:'#dacbff',red:'#9b5797',brick:'#8e406f',gold:'#ffe0a2',sand:'#f3d299',paper:'#fff2d9',white:'#fffdf9',grey:'#82789b'}
const clamp=x=>min(1,max(0,x))
const smooth=x=>clamp(x)**2*(3-2*clamp(x))
const mix=(a,b,k)=>a+(b-a)*k
const ease=(t,a,d)=>smooth((t-a)/d)
const out=(t,a,d)=>1-(1-clamp((t-a)/d))**3
const rnd=seed=>()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
const pick=(a,k)=>a[(k%a.length+a.length)%a.length]
function build(canvas,o){
 const {navy,ink,deep,jade,mint,red,brick,gold,sand,paper,white,grey}=col
 let c=canvas.getContext('2d'),silent=false
 const A={},statistics={texts:0,minimum:999,captionWidth:0,captionMin:999,body:0,issues:new Set()}
 // PuHuiTi Heavy already has heavy outlines. Its local file is registered
 // as regular. Use the native outlines for the opening, without synthetic bold.
 const ft={focus:'400 %px "XT Heavy"',black:'900 %px "XT Heavy"',b:'700 %px "XT Bold"',m:'500 %px "XT Medium"',song:'900 %px "XT Song","Songti SC","XT Bold"',num:'italic %px "Didot","Georgia"',hand:'%px "XT Ink","Kaiti SC","Songti SC"'}
 function layer(target,fn){const old=c;c=target.getContext('2d');c.save();try{fn(c)}finally{c.restore();c=old}return target}
 function group(x,y,deg,scale,fn,alpha=1){
  if(!(alpha>.001&&scale>.001))return
  c.save()
  try{c.globalAlpha*=clamp(alpha);c.translate(x,y);if(deg)c.rotate(deg*pi/180);c.scale(scale,scale);fn(c)}finally{c.restore()}
 }
 const fade=(p,fn)=>group(0,0,0,1,fn,p)
 function shadow(r=16,x=4,y=11,color='#0b1a2360'){c.shadowColor=color;c.shadowBlur=r;c.shadowOffsetX=x;c.shadowOffsetY=y}
 function clear(){c.shadowColor='transparent';c.shadowBlur=0;c.shadowOffsetX=0;c.shadowOffsetY=0}
 const box=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(x,y,w,h)}
 function path(pts,closed=false){c.beginPath();c.moveTo(...pts[0]);for(let i=1;i<pts.length;i++)c.lineTo(...pts[i]);if(closed)c.closePath()}
 const fill=color=>{c.fillStyle=color;c.fill()}
 function stroke(color,w){c.lineWidth=w;c.lineJoin='round';c.lineCap='round';c.strokeStyle=color;c.stroke()}
 const poly=(pts,color)=>{path(pts,true);fill(color)}
 const line=(x,y,u,v,color,w=2)=>{path([[x,y],[u,v]]);stroke(color,w)}
 const circle=(x,y,r)=>{c.beginPath();c.arc(x,y,max(.01,r),0,tau)}
 const disc=(x,y,r,color)=>{circle(x,y,r);fill(color)}
 const ring=(x,y,r,color,w=2,start=0,frac=1)=>{if(frac>0){c.beginPath();c.arc(x,y,max(.01,r),start,start+tau*frac);stroke(color,w)}}
 function rr(x,y,w,h,r){r=min(r,w/2,h/2);c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath()}
 const rect=(x,y,w,h,r,color)=>{rr(x,y,w,h,r);fill(color)}
 function mask(x,y,w,h,fn,r=0){c.save();try{if(r)rr(x,y,w,h,r);else{c.beginPath();c.rect(x,y,w,h)}c.clip();fn(c)}finally{c.restore()}}
 const grad=(x,y,u,v,stops)=>{const g=c.createLinearGradient(x,y,u,v);for(const [a,b]of stops)g.addColorStop(a,b);return g}
 function star(x,y,r,color=gold,rot=0){group(x,y,rot,r,()=>{c.beginPath();c.moveTo(0,-1);for(let i=0;i<4;i++){c.quadraticCurveTo(.08,-.08,1,0);c.rotate(pi/2)}c.closePath();fill(color)})}
 function font(sz,face='b',sp=0){c.font=ft[face].replace('%',sz.toFixed(2));c.letterSpacing=sp+'px'}
 const width=(v,sz,face,sp=0)=>{font(sz,face,sp);return c.measureText(v).width}
 function type(v,x,y,sz,color=ink,face='b',maxWidth=1000,sp=0,align='center',outline=0){
  if(silent||v==null||v==='')return
  if(typeof v!=='string'||v.includes('\n'))throw Error('use separate lines in a title')
  c.save()
  const before=sz
  const len=width(v,sz,face,sp)
  if(len>maxWidth)sz*=maxWidth/len
  if(sz<before*.79)statistics.issues.add('请缩短 '+v+'，实际字级 '+sz.toFixed(0))
  statistics.texts++;statistics.minimum=min(statistics.minimum,sz)
  font(sz,face,sp);c.textBaseline='middle';c.textAlign=align
  if(outline){c.lineJoin='round';c.lineWidth=outline;c.strokeStyle=color;c.strokeText(v,x,y)}
  c.fillStyle=color;c.fillText(v,x,y);c.restore()
 }
 function brush(x,y,w,p=1,color=gold,weight=7,ang=-1){
  if(p<=0)return
  group(x,y,ang,1,()=>{
   const d=w*clamp(p)
   c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(.44*d,-weight*1.5,d,0);stroke(color,max(1,weight*.42))
   if(p<1)star(d,0,14,color,314*p)
  })
 }
 function photo(img,x,y,w,h,cx=.5,cy=.5){
  const k=max(w/img.width,h/img.height),sw=w/k,sh=h/k
  c.drawImage(img,(img.width-sw)*cx,(img.height-sh)*cy,sw,sh,x,y,w,h)
 }
 // Portraits are fixed photographs inside optical masks, never warped.
 function portrait(id,x,y,r,border=paper,angle=0){
  group(x,y,angle,1,()=>{
   shadow(14,3,9);disc(0,0,r+9,border);clear()
   const w=A.cast.width/3,h=A.cast.height/2
   circle(0,0,r);c.clip();c.imageSmoothingQuality='high'
   c.drawImage(A.cast,w*(id%3)+3,h*Math.floor(id/3)+3,w-6,h-6,-r,-r,2*r,2*r)
  })
 }
 function panel(id,x,y,w,h){
  const sw=A.art.width/2,sh=A.art.height/2,scale=max(w/(sw-20),h/(sh-20))
  const rw=w/scale,rh=h/scale
  c.drawImage(A.art,(id%2)*sw+(sw-rw)/2,Math.floor(id/2)*sh+(sh-rh)/2,rw,rh,x,y,w,h)
 }
 function cut(x,y,w,h,color){
  rect(x,y,w,h,min(14,h*.08),color)
 }
 function ticks(x,y,r,color,count=48,phase=0){
  for(let i=0;i<count;i++){
   let a=tau*i/count+phase,b=r-(i%4?6:16)
   line(x+b*cos(a),y+b*sin(a),x+r*cos(a),y+r*sin(a),color,i%4?1.8:3)
  }
 }
 function starfield(x,y,w,h,n,t,opacity=1){
  let g=rnd(919)
  for(let i=0;i<n;i++){
   const u=x+g()*w,v=y+g()*h,r=(i%6===0?7:2)*(.41+g()),a=.55+.34*sin(g()*8+t*1.23)
   fade(a*opacity,()=>{i%6===0?star(u,v,r,paper):disc(u,v,r,sand)})
  }
 }
 async function init(){
  for(const [name,path] of Object.entries(o.fonts)){
   const id=GlobalFonts.registerFromPath(path,name)
   if(!id)throw Error('Font unavailable '+path)
  }
  for(const [k,path]of Object.entries(o.assets))A[k]=await loadImage(path)
  for(const [name,ratio] of Object.entries({cast:1.5,art:1.5,zodiac:4/3,charms:1,props:1.5,ocean:9/16})){
   if(A[name]&&abs(A[name].width/A[name].height-ratio)>.075)throw Error('Check grid aspect ratio '+name)
  }
  return A
 }
 const toolkit={A,o,init,canvas,W,H,createCanvas,ImageData,col,pi,tau,cos,sin,abs,min,max,round,sqrt,clamp,smooth,mix,ease,out,rnd,pick,
  ctx:()=>c,setSilent:v=>{silent=v},silent:()=>silent,statistics,layer,group,fade,shadow,clear,box,path,stroke,fill,poly,line,circle,disc,ring,rr,rect,mask,grad,star,font,width,type,brush,photo,portrait,panel,cut,ticks,starfield}
 toolkit.sky=require('./celestial.cjs').celestial(toolkit)
 return toolkit
}
module.exports={build,createCanvas,ImageData,W,H}
