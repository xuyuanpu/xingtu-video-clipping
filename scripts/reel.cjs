'use strict'
// Independent 3:4 test of four social actions, with answers after the motion.
const path=require('node:path'),fs=require('node:fs'),{spawn,execFileSync}=require('node:child_process')
const {once}=require('node:events'),{createHash}=require('node:crypto')
const {build,createCanvas}=require('./ink.cjs')
const [act,output]=process.argv.slice(2)
if(!['plan','render'].includes(act)||!output)throw Error('node reel.cjs plan|render <work>')
const root=path.resolve(__dirname,'..'),example=path.join(root,'examples/social.json')
const examples=JSON.parse(fs.readFileSync(example,'utf8'))
const local=process.env.XT_FONT_DIR||path.join(require('node:os').homedir(),'Library/Fonts')
const fonts={}
for(const [face,weight] of Object.entries({Heavy:'900Black',Bold:'700Bold',Medium:'500Medium'})){
 const f=path.join(local,'Alibaba-PuHuiTi-'+face+'.ttf')
 fonts['XT '+face]=fs.existsSync(f)?f:path.join(root,'node_modules/@expo-google-fonts/noto-sans-sc',weight,'NotoSansSC_'+weight+'.ttf')
}
const assets={cast:path.join(root,'assets/portraits.png'),ocean:path.join(root,'assets/ocean.png')}
const opts={fonts,assets,series:'星象秘境'}
const sha=p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex')
const paths=[...Object.values(fonts),...Object.values(assets),example,__filename,require.resolve('./ink.cjs'),require.resolve('./props.cjs'),require.resolve('./celestial.cjs'),require.resolve('./ritual.cjs'),
 require.resolve('./social.cjs'),require.resolve('./scenes.cjs'),require.resolve(process.env.CANVAS_LIB||'@napi-rs/canvas')]
const version=execFileSync('ffmpeg',['-version'],{encoding:'utf8'}).split('\n')[0]
const key=createHash('sha256').update(JSON.stringify([version,process.version,...paths.map(sha)])).digest('hex')
const dest=path.resolve(output,key.slice(0,16)),film=path.join(dest,'social.mp4'),rec=path.join(dest,'record.json')
const prev=fs.existsSync(rec)?JSON.parse(fs.readFileSync(rec,'utf8')):{}
const target=fs.existsSync(film)?sha(film):null,hit=target&&prev.key===key&&prev.sha256===target
const status=target?(hit?'cache_hit':'conflict'):'pending'
console.log(JSON.stringify({key,film,status,target}))
if(act==='plan'||hit)process.exit(0)
if(target)throw Error('既有样片与记录不符，保留原件，改用新的工作目录')
const master=createCanvas(1080,1920),out=createCanvas(1080,1440),X=build(master,opts)
const props=require('./props.cjs')(X),scenes=require('./scenes.cjs')(X,props)
const {navy,ink,paper,red,brick,gold,white,jade}=X.col
const {layer,box,mask,fade,type,group,star,disc,line,brush,grain,ease}=X
const scenesLen=[179,134,144,140],frames=scenesLen.reduce((a,b)=>a+b,0)
const answers=['朋友牵线，认识新人','减少应酬，留住知己','朋友出手，补齐材料','各交一份，一起完成']
const finish=[4.39,2.85,3.11,3.03]
function ringNumber(x,y){X.ring(x,y,48,paper,2);X.sky.spark(x,y-47,13)}
function filmFrame(i,n){
 const z=examples[i],t=n/30
 X.setSilent(true)
 scenes.paint({...z,end:scenesLen[i]/30,start:0},t)
 X.setSilent(false)
 layer(out,c=>{
  X.sky.stage(t)
  type('星象秘境',75,91,43,paper,'b',362,7,'left')
  type('人物关系',1005,91,43,paper,'b',367,5,'right')
  for(let j=0;j<4;j++)line(76+j*235,207,298+j*235,207,j===i?gold:'#9379bc',7)
  c.drawImage(master,0,441,1080,728,0,285,1080,728)
  line(0,285,1080,285,gold,6);line(0,1011,1080,1011,gold,6)
  ringNumber(540,100);type('0'+(i+1),540,99,48,white,'black',94)
  const k=ease(t,finish[i],.22)
  fade(1-k,()=>{
   type('看出发生了什么吗？',540,1193,74,paper,'song',911,4)
   for(let j=0;j<3;j++)disc(501+j*39,1316-4*Math.sin(t*6+j),7,gold)
  })
  fade(k,()=>{
   type(answers[i],540,1202+24*(1-k),92,white,'song',944,2,'center',2)
   X.sky.divider(540,1319,635,t)
  })

 })
}
async function run(){
 await X.init()
 fs.mkdirSync(dest,{recursive:true})
 const encoder=spawn('ffmpeg',['-v','error','-n','-xerror','-f','rawvideo','-pix_fmt','rgba','-s','1080x1440','-r','30','-i','pipe:0','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','6','-preset','veryfast','-crf','16','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',film],{stdio:['pipe','ignore','inherit'],timeout:240000})
 const end=once(encoder,'close')
 try{
  for(let i=0;i<4;i++)for(let n=0;n<scenesLen[i];n++){
   filmFrame(i,n)
   if(!encoder.stdin.write(out.data()))await once(encoder.stdin,'drain')
  }
  encoder.stdin.end();const [status]=await end
  if(status!==0||X.statistics.issues.size)throw Error('转码或文字宽度检查失败 '+[...X.statistics.issues])
  const data=JSON.parse(execFileSync('ffprobe',['-v','error','-show_entries','stream=nb_frames,width,height,avg_frame_rate,duration','-of','json',film],{timeout:30000,encoding:'utf8'})).streams[0]
  if(+data.nb_frames!==frames||data.width!==1080||data.height!==1440||data.avg_frame_rate!=='30/1')throw Error('输出参数异常')
  execFileSync('ffmpeg',['-v','error','-xerror','-i',film,'-f','null','-'],{timeout:75000})
  const record={key,sha256:sha(film),frames,verify:data,full_decode:true,sections:scenesLen,review:'未完成人工盲测'}
  fs.writeFileSync(rec,JSON.stringify(record,null,2))
  console.log(film,frames,record.sha256)
 }catch(e){encoder.kill();throw e}
}
run().catch(e=>{console.error(e);process.exitCode=1})
