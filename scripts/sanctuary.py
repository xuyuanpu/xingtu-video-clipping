"""Local preflight, proof, independent layers and verification of one issue."""
from __future__ import annotations
from pathlib import Path
import json,sys,os,subprocess as sp,argparse,shutil,re,time
from master import ROOT,output,save,read,need,sha,key
from binding import source_bundle,design
from story import EXAMPLES,ILLUSTRATED,RELATIONS

def state(dirpath,k,names):
    old=dirpath/"record.json";hashes={n:sha(dirpath/n) for n in names if (dirpath/n).is_file()}
    if not old.is_file():return "conflict" if hashes else "pending"
    rec=read(old)
    return "cache_hit" if rec.get("key")==k and hashes==rec.get("outputs") and len(names)==len(hashes) else "conflict"

def stage_paths(work,stages):
    result={}
    for name,(k,names) in stages.items():
        folder=work/name/k[:16]
        result[name]=dict(key=k,folder=str(folder),status=state(folder,k,names),files=names)
    return result

def compile_plan(board,work):
    b=read(board);parent=board.parent
    paths,h,cues,duration,rate=source_bundle(b,parent)
    o=design(b,parent,cues,duration);o["master"]=str(paths["master"])
    o["examples"]=read(ROOT.parent/"examples/social.json")
    need(shutil.which("node"),"秘境渲染需要 Node.js")
    lib=output("node","-p","require.resolve(process.env.CANVAS_LIB||'@napi-rs/canvas',{paths:[process.argv[1]]})",ROOT)
    fonts={k:sha(p) for k,p in o["fonts"].items()}
    art={k:sha(p) for k,p in o["assets"].items()}
    ff=output("ffmpeg","-version").splitlines()[0]
    base=[ff,output("node","-v"),sha(lib.strip()),fonts,{k:v for k,v in art.items() if k!="introCard"}]
    def scripts(*names):
        return {n:sha(ROOT/n) for n in names}
    common=base+[scripts("ink.cjs","celestial.cjs","press.cjs","props.cjs")]
    shared={k:o[k] for k in ("series","credit","edition","name","portrait","kind","zodiac")}
    picture_key=key([h,common,shared,o.get("presenter"),o["scenes"],cues,o["headroom"],scripts("scenes.cjs","social.cjs","page.cjs","ritual.cjs")])
    covers_key=key([h,common,shared,o.get("event"),o["covers"],scripts("jackets.cjs")])
    inspect=[z for z in o["scenes"] if z["recipe"] in EXAMPLES|ILLUSTRATED]
    sound_conf=dict(master=o["master"],frames=o["frames"],chapters=o["chapters"],
                    events=[{k:z[k] for k in ("recipe","start","at","end")} for z in inspect],
                    sound=b.get("sound",{"mode":"score"}))
    audio_key=key([h,ff,{k:v for k,v in sound_conf.items() if k!="master"},scripts("score.py") if (ROOT/"score.py").exists() else "unavailable"])
    package_key=key([picture_key,audio_key,sha(paths["srt"]),"mux-copy-v2",ff])
    stages={"proof":(key(["sheet",picture_key]),["overview.jpg","frames.json","proof.json"]+(["silent.jpg"] if inspect else [])),
            "social":(key([common,scripts("scenes.cjs","social.cjs","ritual.cjs"),o["examples"]]),["social.jpg","social.json"]),
            "jackets":(covers_key,["cover-1.png","cover-2.png","cover-3.png","covers.jpg","jackets.json"]),
            "stream":(picture_key,["picture.mp4","stream.json"]),
            "score":(audio_key,["audio.m4a","score.json"]),
            "sample":(package_key,["film.mp4","film.srt"])}
    if not any(z["recipe"] in RELATIONS for z in inspect):
        stages.pop("social")
    plan=stage_paths(work,stages)
    rec={"version":2,"master":h,"edl":sha(paths["edl"]),"source":sha(paths["original"]),"srt":sha(paths["srt"]),
         "rate":rate,"board":sha(board),"stages":plan,"inspect":[z["id"] for z in inspect],"fonts":fonts,"art":art}
    return o,paths,rec,sound_conf

def render(name,o,paths,plan,audio,deadline):
    stage=plan["stages"][name];d=Path(stage["folder"])
    if stage["status"]=="cache_hit":return
    need(stage["status"]=="pending",f"{name} 目标哈希不符或上次中断。保留现场，另选 --work")
    if name in ("stream","sample"):
        need(plan["stages"]["proof"]["status"]=="cache_hit","先通过本版图样检查")
    d.mkdir(parents=True,exist_ok=True);cfg=d/"runtime.json"
    save(cfg,audio if name=="score" else o)
    if name=="sample":
        def product(group,f):
            s=plan["stages"][group]
            need(s["status"]=="cache_hit","缺上游结果 "+group)
            return str(Path(s["folder"])/f)
        cmd=["ffmpeg","-v","error","-xerror","-n","-nostdin","-i",product("stream","picture.mp4"),"-i",product("score","audio.m4a"),"-map","0:v","-map","1:a","-c","copy","-movflags","+faststart",str(d/"film.mp4")]
    elif name=="score":cmd=[sys.executable,"-B",str(ROOT/"score.py"),str(cfg),str(d)]
    else:cmd=["node",str(ROOT/"press.cjs"),name,str(cfg),str(d)]
    start=time.monotonic()
    sp.run(cmd,check=True,timeout=max(.1,deadline-start))
    if name=="sample":shutil.copyfile(paths["srt"],d/"film.srt")
    need(all((d/n).is_file() and (d/n).stat().st_size>0 for n in stage["files"]),"未生成完整产物")
    save(d/"record.json",dict(key=stage["key"],outputs={n:sha(d/n) for n in stage["files"]},elapsed=round(time.monotonic()-start,3)))
    stage["status"]=state(d,stage["key"],stage["files"])
    need(stage["status"]=="cache_hit","未能复核产物")
    print(name,"完成",d,flush=True)

def main():
    ap=argparse.ArgumentParser(description="星象秘境。plan 只读；proof 出图样；render 编码并封装；verify 技术验收。")
    ap.add_argument("action",choices=["plan","proof","covers","audio","picture","render","verify"])
    ap.add_argument("board",type=Path);ap.add_argument("--work",required=True,type=Path)
    ap.add_argument("--timeout",default=1800,type=int)
    args=ap.parse_args();work=args.work.resolve();deadline=time.monotonic()+args.timeout
    o,paths,plan,audio=compile_plan(args.board.resolve(),work)
    for k,z in plan["stages"].items():print(k,z["status"],z["key"][:16],flush=True)
    print("语速",plan["rate"]["speed"],"实测",plan["rate"]["actual"]["cpm"],"字/分","情景",len(plan["inspect"]),flush=True)
    if args.action=="plan":return
    todo={"proof":["proof","social","jackets"],"covers":["jackets"],"audio":["score"],"picture":["stream"],"render":["stream","score","sample"],"verify":[]}
    save(work/"plans"/(key(plan)[:16]+"-"+args.action+".json"),plan)
    for name in todo[args.action]:
        if name in plan["stages"]:render(name,o,paths,plan,audio,deadline)
    if args.action=="verify":
        from audit import verify
        verify(o,paths,plan,work,deadline)
if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,TypeError,IndexError,OSError,sp.SubprocessError) as e:sys.exit(f"未通过 · {str(e)[:480]}")
