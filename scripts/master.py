"""Plan or produce a paced, unbranded master. One source, SDR, native portrait CFR."""
from __future__ import annotations
from fractions import Fraction
from pathlib import Path
import argparse, hashlib, json, math, re, sys, subprocess as sp
from story import need, read
from pace import recommend

ROOT=Path(__file__).resolve().parent
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(2**22),b""):h.update(b)
    return h.hexdigest()
def key(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def save(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    s=json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
    if not p.exists() or p.read_text(encoding="utf-8")!=s:
        p.with_name(p.name+".part").write_text(s,encoding="utf-8")
        p.with_name(p.name+".part").replace(p)
def output(*args):
    return sp.check_output([str(x) for x in args],timeout=80,text=True)
def probe(p):
    info=json.loads(output("ffprobe","-v","error","-show_streams","-of","json",p))["streams"]
    v=[z for z in info if z["codec_type"]=="video"];a=[z for z in info if z["codec_type"]=="audio"]
    need(len(v)==len(a)==1,"需指定唯一画面与人声轨道")
    return v[0],a[0]
def verify_inputs(paths):
    ed=read(paths["edl"]);fr=read(paths["freeze"]);sm=read(paths["source_record"]);words=read(paths["source_asr"])
    src=sha(paths["original"]);es=sha(paths["edl"])
    need(fr["machine_gate_pass"] is True and fr["freeze_status"] in ("machine_frozen","human_frozen","frozen"),"EDL 尚未冻结")
    need(src==fr["source_sha256"]==words["source_sha256"]==sm["source_sha256"]==ed["source_sha256"],"原片与 EDL 或词级识别不匹配")
    need(es==fr["edl_sha256"] and sm["source_asr_output_sha256"]==sha(paths["source_asr"]),"冻结或转写记录已过期")
    need(words["words"] and ed["unit_id"]==fr["unit_id"],"缺词级时间或单元不一致")
    need(re.fullmatch(r"[\w.-]+",ed["unit_id"]) and ed["unit_id"] not in (".",".."),"错误单元名")
    return ed,src,es

def graph(ed,v,a,r,frames):
    fps=float(Fraction(v["r_frame_rate"]));hz=int(a["sample_rate"])
    need(abs(float(Fraction(v["avg_frame_rate"]))-fps)<.001 and 20<=fps<=120,"可变帧率单独建按时间戳裁切的图")
    need(v["width"]*16==v["height"]*9 and v.get("sample_aspect_ratio","1:1") in ("1:1","0:1","N/A")
         and v.get("color_transfer","bt709")=="bt709" and v.get("color_space","bt709")=="bt709"
         and not any(z.get("rotation",0) for z in v.get("side_data_list",[])),"需要单独取景、转色或转向")
    need(max(abs(float(q.get("start_time",0))) for q in (v,a))<.003,"需要先审查非零时间起点")
    ranges=ed["ranges"];pairs=[(z["source_start"],z["source_end"]) for z in ranges]
    prev=-1
    for x,y in pairs:
        need(prev<=x<y and y<=min(float(v["duration"]),float(a["duration"]))+.001 and y-x>=.08,
             "本处理器只接受连续顺序、帧对齐且合法的保留范围")
        need(max(abs(t*fps-round(t*fps)) for t in (x,y))<.02,"EDL 需要按源帧对齐")
        prev=y
    expr="+".join(f"between(n,{round(x*fps)},{round(y*fps)-1})" for x,y in pairs)
    g=f"[0:v]select='{expr}',settb=AVTB,setpts=N/({fps:.9f}*{r}*TB),fps=30:round=near,tpad=stop_mode=clone:stop=2,trim=end_frame={frames},scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[v];"
    n=len(pairs)
    if n>1:g+=f"[0:a]asplit={n}"+"".join(f"[t{i}]" for i in range(n))+";"
    for i,(x,y) in enumerate(pairs):
        inp=f"[t{i}]" if n>1 else "[0:a]"
        g+=inp+f"atrim=start_sample={round(x*hz)}:end_sample={round(y*hz)},asetpts=N/SR/TB,afade=t=in:d=0.009,afade=t=out:st={y-x-.012:.7f}:d=.012[z{i}];"
    g+="".join(f"[z{i}]" for i in range(n))
    if n>1:g+=f"concat=n={n}:v=0:a=1,"
    if r!=1:g+=f"atempo={r},"
    g+=f"highpass=f=65,lowpass=f=15500,loudnorm=I=-16:TP=-2:LRA=9,aresample=48000,asetpts=N/SR/TB,apad,atrim=end_sample={frames*1600},asetpts=N/SR/TB[a]"
    return g.replace(":d=.012",":d=0.012")

def run(args):
    b=read(args.board);paths={k:(args.board.parent/v).resolve() for k,v in b["paths"].items()}
    ed,src,es=verify_inputs(paths)
    cfg=read(paths["pace"]) if paths.get("pace") else {}
    plan=recommend(ed,cfg,read(paths["source_asr"])["words"])
    r=plan["speed"];frames=round(plan["expected_seconds"]*30)
    v,a=probe(paths["original"])
    g=graph(ed,v,a,r,frames)
    enc=["-c:v","libx264","-preset","veryfast","-crf","16","-threads:v","6","-pix_fmt","yuv420p",
         "-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709","-c:a","aac","-b:a","224k","-ar","48000","-ac","2","-movflags","+faststart"]
    ver=output("ffmpeg","-version").splitlines()[0]
    # The measured speed is the effective input. Rephrasing a policy while
    # retaining the same rate must not trigger a new encode.
    k=key(["single-source-sdr/2",src,es,g,enc,ver,args.decode])
    w=args.work.resolve();path=w/"build"/(ed["unit_id"]+"_clean.mp4")
    record=w/"verify"/"clean_render.json";old=read(record) if record.is_file() else {}
    target=sha(path) if path.is_file() else None
    hit=bool(target and old.get("key")==k and old.get("sha256")==target)
    report=dict(input=src,edl=es,key=k,target=target,frames=frames,status="cache_hit" if hit else ("conflict" if target else "pending"),
                graph=g,pace=plan,engine=ver,decoder=args.decode)
    print(json.dumps({e:report[e] for e in ("key","target","status","frames")}|{"speed":r,"cpm":plan["expected_cpm"]},ensure_ascii=False),flush=True)
    if args.action=="plan":return
    need(hit or not target,"已有不同版本，指定新的 --work，保留旧版")
    path.parent.mkdir(parents=True,exist_ok=True)
    save(w/"verify"/"clean_plan.json",report)
    if not hit:
        dec=["-hwaccel",args.decode] if args.decode!="cpu" else []
        cmd=["ffmpeg","-v","error","-xerror","-nostdin","-n",*dec,"-i",str(paths["original"]),"-filter_complex",g,"-map","[v]","-map","[a]",*enc,str(path)]
        sp.run(cmd,check=True,timeout=args.timeout)
        vv,aa=probe(path)
        need(int(vv["nb_frames"])==frames and abs(float(aa["duration"])-frames/30)<.035
             and abs(float(aa["start_time"]))<.005,"音画首帧或时长不符，保留现场排查")
        old=dict(key=k,sha256=sha(path),edl_sha256=es,source_sha256=src,frames=frames,duration=frames/30,speed=r)
        save(record,old)
    save(w/"clean_asr_manifest.json",{"units":[dict(unit_id=ed["unit_id"],clean_master=str(path),workspace=str(w))]})
    print(path,old["sha256"],flush=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description="按原速 EDL 和字速政策计划或渲染干净母版。使用新的派生目录。")
    ap.add_argument("action",choices=["plan","render"])
    ap.add_argument("board",type=Path);ap.add_argument("--work",type=Path,required=True)
    ap.add_argument("--decode",choices=["cpu","videotoolbox"],default="cpu")
    ap.add_argument("--timeout",type=int,default=900)
    try:run(ap.parse_args())
    except (ValueError,KeyError,TypeError,IndexError,OSError,sp.SubprocessError) as e:sys.exit(f"未通过 · {str(e)[:500]}")
