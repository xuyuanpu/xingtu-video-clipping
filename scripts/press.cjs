'use strict'
const {once}=require('node:events'),{spawn,execFileSync}=require('node:child_process'),fs=require('node:fs'),path=require('node:path')
const {build,createCanvas,W,H,ImageData}=require('./ink.cjs')
const [action,config,dest]=process.argv.slice(2)
const o=JSON.parse(fs.readFileSync(config,'utf8')),file=f=>path.join(dest,f)
const canvas=createCanvas(W,H),cam=createCanvas(W,H),cc=cam.getContext('2d')
const X=build(canvas,o),props=require('./props.cjs')(X),cases=require('./scenes.cjs')(X,props)
const page=require('./page.cjs')(X,props,cases),jackets=require('./jackets.cjs')(X,props)
const frameSize=W*H*4,view=new ImageData(W,H),buf=Buffer.from(view.data.buffer,view.data.byteOffset,view.data.length)
const decode=['-v','error','-nostdin','-xerror','-i',o.master,'-an','-sn','-map','0:v:0','-vf','scale=in_color_matrix=bt709:out_range=full,format=rgba']
function frame(n){
 const data=execFileSync('ffmpeg',[...decode.slice(0,4),'-ss',String(n/30),...decode.slice(4),'-frames:v','1','-f','rawvideo','pipe:1'],{maxBuffer:2*frameSize,timeout:30000})
 if(data.length!==frameSize)throw Error('bad frame '+n)
 data.copy(buf);cc.putImageData(view,0,0)
}
function sheet(cols,rows,w,h,margin=5){
 const out=createCanvas((w+margin)*cols+margin,(h+margin)*rows+margin),ctx=out.getContext('2d')
 ctx.fillStyle='#ebdec5';ctx.fillRect(0,0,out.width,out.height);ctx.imageSmoothingQuality='high'
 return {add:(img,i,...crop)=>ctx.drawImage(img,...crop,(i%cols)*(w+margin)+margin,Math.floor(i/cols)*(h+margin)+margin,w,h),save:f=>fs.writeFileSync(file(f),out.toBuffer('image/jpeg',92))}
}
function stats(mode){
 const data={mode,...X.statistics,issues:Array.from(X.statistics.issues)}
 fs.writeFileSync(file(mode+'.json'),JSON.stringify(data,null,2))
 if(data.issues.length)throw Error(JSON.stringify(data.issues.slice(0,12)))
 console.log(JSON.stringify({mode,frames:data.body,min:data.minimum,sub:data.captionMin,max:data.captionWidth}))
}
function proof(){
 const ids=[],sample=[]
 for(const z of o.scenes){
  let at=z.first+Math.floor(.57*(z.last-z.first))
  if(z.recipe==='front'){sample.push(0);if(z.at.length>1)sample.push(z.first+Math.round((z.at[1]+.44)*30));at=z.last-10}
  if(cases.all.includes(z.recipe))at=Math.min(z.last-12,z.first+Math.round(30*(z.at[z.at.length-1]+.79)))
  if(z.recipe==='closing')at=z.last-28
  sample.push(at)
 }
 if(o.presenter&&!sample.includes(48)){sample.push(48);sample.sort((a,b)=>a-b)}
 const tab=sheet(5,Math.ceil(sample.length/5),216,384)
 for(const [i,n]of sample.entries()){
  frame(n);page.paint(n,cam);tab.add(canvas,i)
  ids.push({index:i,frame:n,seconds:Number((n/30).toFixed(3))})
 }
 tab.save('overview.jpg');fs.writeFileSync(file('frames.json'),JSON.stringify(ids,null,2))
 const inspect=o.scenes.filter(z=>cases.all.includes(z.recipe))
 if(inspect.length){
  const blind=sheet(4,inspect.length,285,191)
  X.setSilent(true)
  for(const [i,z] of inspect.entries()){
   const last=z.end-z.start,a=z.at
   const ts=[.36,a[0]+.35,a[1]!==undefined?a[1]+.61:last*.75,last-.41]
   if(z.recipe==='introduce')ts[1]=a[0]+(a[1]-a[0])*.52
   for(const [j,t]of ts.entries()){
    cases.paint(z,Math.min(t,last-.3));blind.add(canvas,4*i+j,0,431,W,724)
   }
  }
  X.setSilent(false);blind.save('silent.jpg')
 }
 for(const cue of o.cues)page.caption(cue)
 stats('proof')
}
function jacketsOnly(){
 const tab=sheet(3,1,306,408,8)
 for(const [i,z] of o.covers.entries()){
  frame(z.frame);const a=jackets.paint(i,cam);tab.add(a,i)
  fs.writeFileSync(file('cover-'+(i+1)+'.png'),a.toBuffer('image/png'))
 }
 tab.save('covers.jpg');stats('jackets')
}
function social(){
 const tab=sheet(4,4,354,237)
 X.setSilent(true)
 for(const [i,z]of o.examples.entries()){
  for(const [j,t]of z.samples.entries()){
   cases.paint(z,t)
   tab.add(canvas,i*4+j,0,431,W,724)
  }
 }
 tab.save('social.jpg');stats('social')
}
async function stream(){
 let n=0,read=0
 const dec=spawn('ffmpeg',[...decode,'-f','rawvideo','pipe:1'],{stdio:['ignore','pipe','inherit']})
 const enc=spawn('ffmpeg',['-v','error','-n','-nostdin','-f','rawvideo','-pix_fmt','rgba','-s:v','1080x1920','-r','30','-i','pipe:0','-map','0:v:0','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','6','-preset','veryfast','-crf','16','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',file('picture.mp4')],{stdio:['pipe','ignore','inherit']})
 const both=Promise.all([once(dec,'close'),once(enc,'close')])
 try{
  for await(const chunk of dec.stdout){
   let i=0
   while(i<chunk.length){
    const m=Math.min(chunk.length-i,frameSize-read)
    chunk.copy(buf,read,i,i+m);i+=m;read+=m
    if(read===frameSize){
     cc.putImageData(view,0,0)
     page.paint(n,cam)
     if(!enc.stdin.write(canvas.data()))await once(enc.stdin,'drain')
     read=0;n++
    }
   }
  }
  enc.stdin.end()
  const [[d],[e]]=await both
  if(n!==o.frames||d!==0||e!==0||read!==0)throw Error(JSON.stringify({n,d,e,read}))
  stats('stream')
 }catch(e){dec.kill();enc.kill();throw e}
}
X.init().then(async()=>{
 if(action==='proof')proof()
 else if(action==='jackets')jacketsOnly()
 else if(action==='stream')await stream()
 else if(action==='social')social()
 else throw Error('Unknown rendering stage')
}).catch(e=>{console.error(e);process.exitCode=1})
