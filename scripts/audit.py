"""Decode, verify stream identity and compare dialogue at cuts. No human flags inferred."""
from __future__ import annotations
import math,hashlib,sys,subprocess as sp,time,re,json,struct
from pathlib import Path
import numpy as np
from scipy.signal import stft,correlate
from master import sha,save,key,probe,need,read
from story import srt
def mono(p):
    return np.frombuffer(sp.check_output(["ffmpeg","-v","error","-xerror","-nostdin","-i",str(p),"-map","0:a","-ar","16000","-ac","1","-f","f32le","-"],timeout=150),dtype="<f4")
def bands(x):
    f,t,z=stft(x,16000,nperseg=480,noverlap=320)
    a=[85,240,520,950,1600,2700,4500,7360]
    features=np.array([np.log10(1e-8+(abs(z[(f>=i)&(f<j)])**2).mean(0)) for i,j in zip(a,a[1:])])
    return t,features-features.mean(axis=1,keepdims=True)
def match_source(raw,voice,edl,rate):
    splice=np.concatenate([raw[round(z["source_start"]*16000):round(z["source_end"]*16000)] for z in edl["ranges"]])
    tx,x=bands(splice);ty,y=bands(voice)
    a=np.array([np.interp(ty*rate,tx,z) for z in x])
    align=[]
    for pos in range(0,len(ty)-45,300):
        i=pos+14;j=min(len(ty)-14,i+299)
        if j-i<55:break
        v=a[:,i:j].ravel()
        cc=[np.corrcoef(v,y[:,i+lag:j+lag].ravel())[0,1] for lag in range(-12,13)]
        need(np.isfinite(cc).all(),"人声对齐遇到静音或不可用的波形")
        align.append(dict(at=round(float(ty[i]),2),lag_ms=int(10*(np.argmax(cc)-12)),r=round(float(max(cc)),5)))
    need(align,"人声检查窗口不足")
    return dict(method="7-band energy, 3 s windows, 10 ms hop",max_lag_ms=max(abs(z["lag_ms"]) for z in align),min_corr=min(z["r"] for z in align),windows=align)
def match_mix(x,y,starts):
    points=[]
    for pos in sorted(set([0,*starts,max(0,len(x)/16000-3)])):
        i=round(max(0,pos-.08)*16000);j=min(i+48000,len(x),len(y))
        if j-i<4000:continue
        u=x[i:j].astype(float);v=y[i:j].astype(float)
        a=correlate(v,u,mode="full",method="fft")
        m=len(u)-1;span=1600
        k=int(np.argmax(a[m-span:m+span+1])-span)
        r=float(a[m+k]/(np.sqrt(np.sum(u*u)*np.sum(v*v))+1e-12))
        points.append(dict(at=round(i/16000,3),lag_ms=k/16,r=round(r,5)))
    need(points,"缺少混音同步窗口")
    return dict(max_lag_ms=max(abs(z["lag_ms"]) for z in points),min_corr=min(z["r"] for z in points),windows=points)
def streams(p):
    v=sp.check_output(["ffmpeg","-v","error","-xerror","-nostdin","-i",str(p),"-map","0","-c","copy","-f","streamhash","-hash","sha256","-"],text=True,timeout=100)
    return {s.split(",")[1]:s.split("=")[1] for s in v.splitlines()}
def png(path):
    with open(path,"rb") as f:header=f.read(24)
    need(header[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",header[16:24])==(1080,1440),"封面格式或尺寸不符")
    sp.run(["ffmpeg","-v","error","-xerror","-nostdin","-i",str(path),"-f","null","-"],check=True,timeout=40)

def check_presenter(o,film,stats):
    """Compare the actual encoded image against the original RGBA art and clean footage."""
    from binding import CHEN_CARD_SHA256,CHEN_LINES
    p=o.get("presenter")
    if not p:
        need("陈安逸" not in re.sub(r"\s+","",o.get("credit","")) and not stats.get("introFrames"),"遗漏或错用了讲者介绍")
        return None
    need(p["id"]=="chen-anyi" and sha(p["file"])==p["sha256"]==CHEN_CARD_SHA256 and
         tuple(p["lines"])==CHEN_LINES and p["times"]==[24,33,117,126],"原版介绍内容或时间不符")
    x,y,w,h=p["box"]
    need([x,y,w,h]==[98,max(559,o["headroom"]+43),236,342],"首屏介绍位置或尺寸不符")
    count=min(127,o["frames"])
    def ease(t):
        z=np.clip(t/9,0,1)
        return z*z*(3-2*z)
    n=np.arange(count)
    alpha=ease(n-24)*ease(126-n)
    log=stats.get("introFrames",[])
    need([a for a,_ in log]==list(range(25,126)) and
         max(abs(q-alpha[a]) for a,q in log)<1e-5,"介绍贴图被截断或淡入淡出时序错误")
    def decode(path,filters,frames,pix):
        buf=sp.check_output(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(path),"-an","-sn",
            *filters,"-frames:v",str(frames),"-pix_fmt",pix,"-f","rawvideo","-"],timeout=55)
        return np.frombuffer(buf,dtype=np.uint8)
    def luma(path):
        a=decode(path,["-vf",f"crop={w}:{h}:{x}:{y}:exact=1,extractplanes=y"],count,"gray")
        return (a.reshape(count,h,w).astype(np.float32)-16)*(255/219)
    art=decode(p["file"],[],1,"rgba").reshape(h,w,4).astype(np.float32)
    target=art[:,:,:3] @ np.array([.2126,.7152,.0722],dtype=np.float32)
    base=luma(o["master"]);actual=luma(film)
    diff=(target-base)*(art[:,:,3]/255)
    weights=np.sum(diff**2,axis=(1,2))
    opacity=np.sum((actual-base)*diff,axis=(1,2))/np.maximum(1,weights)
    opacity_error=float(np.max(np.abs(opacity-alpha)))
    need(opacity_error<.075,f"实拍区的介绍贴图出现或退场异常，最大偏差 {opacity_error:.4f}")
    error=np.abs(actual[33:118]-(base[33:118]+diff[33:118]))
    checks={}
    for name,(a,b) in zip(CHEN_LINES,[(53,122),(148,191),(200,249),(251,301)]):
        ink=target[a:b,10:-10]>185
        need(ink.sum()>250,"介绍原图缺字 "+name)
        # Include both the bright strokes and the surrounding dark backing.
        area=error[:,a:b,10:-10]
        glyph=float(np.max(np.mean(area[:,ink],axis=1)))
        whole=float(np.max(np.mean(area,axis=(1,2))))
        need(glyph<16 and whole<10,f"首屏介绍「{name}」与原贴图不符，笔画误差 {glyph:.2f}，整行 {whole:.2f}")
        checks[name]=dict(max_ink_mae=round(glyph,3),max_line_mae=round(whole,3))
    return dict(sha256=p["sha256"],box=p["box"],frames_checked=count,visible_frames=len(log),
                full_frames=len(error),max_opacity_error=round(opacity_error,5),lines=checks)

def check_overview(o,film):
    """Compare the full presenter area against the master, including cut frames."""
    shots=[z for z in o["scenes"] if z.get("monthly_overview")]
    if not shots:return []
    start,stop=shots[0]["first"],shots[-1]["last"]
    need(all(z["recipe"]=="host" and z["mode"]=="实拍" for z in shots),"总览中出现了独立演示")
    def frames(p,first,count):
        raw=sp.check_output(["ffmpeg","-nostdin","-v","error","-xerror","-ss",f"{first/30:.9f}",
            "-i",str(p),"-an","-sn","-vf","scale=144:256:flags=area,format=yuv420p,extractplanes=y",
            "-frames:v",str(count),"-pix_fmt","gray","-f","rawvideo","-"],timeout=90)
        need(len(raw)==count*144*256,"未完整读出月运总览")
        return np.frombuffer(raw,dtype=np.uint8).reshape(count,256,144)
    # Omit only the feather, captions and the approved opening plate.
    top=math.ceil((o["headroom"]+18)/7.5)
    errors=[];headers=[]
    for a in range(start,stop,600):
        size=min(stop-a,600)
        delta=np.abs(frames(film,a,size).astype(np.int16)-frames(o["master"],a,size))
        if a<126 and o.get("presenter"):
            x,y,w,h=o["presenter"]["box"]
            delta[:126-a,int(y/7.5)-1:math.ceil((y+h)/7.5)+1,int(x/7.5)-1:math.ceil((x+w)/7.5)+1]=0
        errors.extend(delta[:,top:187].mean(axis=(1,2)))
        headers.extend(delta[:,2:top-8].mean(axis=(1,2)))
    result=[]
    for z in shots:
        i,j=z["first"]-start,z["last"]-start
        body=errors[i:j];sky=headers[i:j]
        need(len(body)==j-i and max(body)<4.5,
             f'总览 {z["id"]} 第 {z["first"]+int(np.argmax(body))} 帧真人构图变化，检查缩窗或演示覆盖')
        need(min(sky)>3,"总览题头缺失 "+z["id"])
        result.append(dict(id=z["id"],deck=z["deck"],title=z["title"],first=z["first"],last_inclusive=z["last"]-1,
                           checked_frames=len(body),max_luma_mae=round(float(max(body)),3)))
    return result

def verify(o,paths,plan,work,deadline):
    stages=plan["stages"]
    def item(k,f):
        need(stages[k]["status"]=="cache_hit","先完成或核实 "+k)
        return Path(stages[k]["folder"])/f
    film=item("sample","film.mp4");caption=item("sample","film.srt")
    stamp=key([sha(Path(__file__)),plan["board"],sha(film),sha(caption),stages["jackets"]["key"],plan["srt"],plan["rate"]])
    dest=work/"verify"/stamp[:16];dest.mkdir(parents=True,exist_ok=True)
    report=dest/"report.json"
    still=dest/"observations.jpg"
    if report.is_file() and still.is_file():
        old=read(report)
        if old.get("key")==stamp and old.get("machine_pass") and old.get("contact_sha256")==sha(still):
            print("验收 cache_hit",report);return
    v,a=probe(film);duration=o["frames"]/30
    need((v["width"],v["height"],v["codec_name"],v["pix_fmt"],v["avg_frame_rate"],v["color_space"])==
         (1080,1920,"h264","yuv420p","30/1","bt709") and int(v["nb_frames"])==o["frames"],"输出画面参数或帧数不符")
    need(a["codec_name"]=="aac" and a["sample_rate"]=="48000" and int(a["channels"])==2
         and abs(float(a["duration"])-duration)<.035 and abs(float(v["duration"])-duration)<.002
         and max(abs(float(z["start_time"])) for z in (a,v))<.005,"轨道时长、起点或编码不合格")
    need(sha(caption)==plan["srt"] and caption.read_text(encoding="utf-8-sig")==srt(o["cues"]),"SRT 与实时分波不符")
    stats=read(item("stream","stream.json"))
    need(stats["body"]==o["frames"] and not stats["issues"] and 84<=stats["captionMin"]<=88 and
         0<stats["captionWidth"]<=944,"实测字幕字号或宽度不合格")
    presenter=check_presenter(o,film,stats)
    overview=check_overview(o,film)
    files=[item("jackets",f"cover-{n}.png") for n in (1,2,3)]
    for f in files:png(f)
    need(len({sha(f) for f in files})==3,"三个封面不能完全相同")
    src=streams(film)
    need(src["v"]==streams(item("stream","picture.mp4"))["v"] and src["a"]==streams(item("score","audio.m4a"))["a"],"封装有意外转码")
    mode=read(item("score","score.json"))["mode"]
    if mode=="voice":need(src["a"]==streams(o["master"])["a"],"要求纯人声时应复制原轨")
    # Use the encoded file, not the PCM pre-mix. Full, strict audio and video decode.
    log=sp.run(["ffmpeg","-v","info","-xerror","-nostdin","-i",str(film),"-map","0:v","-map","0:a",
                "-vf","blackdetect=d=0.18:pic_th=0.985:pix_th=0.05","-af","loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json","-f","null","-"],
               check=True,capture_output=True,text=True,timeout=min(500,max(1,deadline-time.monotonic()))).stderr
    loud=json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}',log)[-1])
    need("black_start:" not in log,"检出持续黑画面")
    need(abs(float(loud["input_i"])+16)<=.5 and float(loud["input_tp"])<=-1.5,"AAC 实测响度或真峰值超出交付范围")
    raw=mono(paths["original"]);voice=mono(o["master"]);mix=mono(film)
    align=match_source(raw,voice,read(paths["edl"]),plan["rate"]["speed"])
    sync=match_mix(voice,mix,[z["start"] for z in o["scenes"]]+list(range(0,int(duration)-1,5)))
    save(dest/"sync.json",{"source_master":align,"master_mix":sync})
    need(align["max_lag_ms"]<=40 and align["min_corr"]>.76 and sync["max_lag_ms"]<=10 and sync["min_corr"]>.86,"音轨对齐或相关度异常，请核对 sync.json")
    samples=[0,1,2,o["frames"]-2,o["frames"]//2]
    if presenter:samples.extend([24,29,48,117,122,126])
    for row in overview:
        a,b=row["first"],row["last_inclusive"]
        samples.extend([a,a+(b-a)*2//3,b])
    for z in o["scenes"]:
        if z["recipe"]=="front":samples+= [z["first"]+round((t+.4)*30) for t in z["at"]]
        if z["mode"]=="演示":
            samples.extend([z["first"]+3,z["last"]-12])
            if z["recipe"]=="introduce":samples.extend([z["first"]+round(t*30) for t in [1.53,3.25]])
    samples=sorted(set(x for x in samples if x<o["frames"]))
    sel="+".join(f"eq(n,{n})" for n in samples)
    vf=f"select='{sel}',scale=180:320:flags=lanczos,tile=6x{math.ceil(len(samples)/6)}:margin=3:padding=3:color=0x152632"
    sp.run(["ffmpeg","-v","error","-y","-xerror","-nostdin","-i",str(film),"-vf",vf,"-frames:v","1","-q:v","2",str(still)],check=True,timeout=180)
    need(still.is_file() and still.stat().st_size>1200,"未能输出成片核对图")
    pace=plan["rate"]["actual"];review=list(plan["rate"]["review"])
    if (not pace["in_band"] and plan["rate"]["method"]!="fixed") or pace["dense"] or pace["check_readings"]:review.append("复听局部字速、缩写或数字读法")
    value=dict(key=stamp,machine_pass=True,content_pass=False,human_subtitle_pass=False,release_candidate_pass=False,published=False,
        frames=o["frames"],seconds=duration,full_decode=True,rate=plan["rate"],film_sha256=sha(film),srt_sha256=sha(caption),
        master_sha256=plan["master"],track_hash=src,cover_hashes=[sha(f) for f in files],cues=len(o["cues"]),chapters=len(o["chapters"]),
        last_cue=o["cues"][-1]["e"],measurements=stats,presenter=presenter,overview=overview,lufs=float(loud["input_i"]),dbtp=float(loud["input_tp"]),
        source_lag_ms=align["max_lag_ms"],mix_lag_ms=sync["max_lag_ms"],review=review,proof_frames=samples,
        contact_sha256=sha(still),visual_understanding="人工待核",scope="渲染结构、源到母版语音与混音时延、字幕和画面参数。人脸口型与叙事另审")
    save(report,value);print("验收",report)
    print(json.dumps({k:value[k] for k in ("machine_pass","lufs","dbtp","source_lag_ms","mix_lag_ms","review")},ensure_ascii=False))
