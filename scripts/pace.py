"""Chinese speech pacing from the *retained*, unscaled timeline. Stdlib only."""
from __future__ import annotations
import argparse, bisect, json, math, re, sys
from pathlib import Path
from story import need, read, text, check_cues

DEFAULTS={"target":345,"tolerance":10,"min_speed":1.0,"max_speed":1.2,
          "window":10,"local_limit":405,"min_seconds":12,"readings":{}}
CHARS=re.compile(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002ffffa-zA-Z0-9]")
TOKENS=re.compile(r"[0-9]+(?:[.:/-][0-9]+)*%?|[a-zA-Z]+")
def config(custom=None):
    cfg={**DEFAULTS,**(custom or {})}
    need(not (set(cfg)-set(DEFAULTS)-{"fixed"}),"不认识的语速参数")
    for k,v in cfg.items():
        if k=="readings":
            need(isinstance(v,dict) and all(isinstance(a,str) and a and ((isinstance(b,str) and CHARS.search(b))
                  or (type(b) is int and 0<b<=256)) for a,b in v.items()),"每项读法用读音文字或正整数字数")
        else:
            need(type(v) in (int,float) and math.isfinite(v) and v>0,f"无效语速参数 {k}")
    need(.5<=cfg["min_speed"]<=1<=cfg["max_speed"]<=2 and .5<=cfg.get("fixed",1)<=2,"倍率超出范围")
    need(cfg["tolerance"]<cfg["target"]<=cfg["local_limit"] and cfg["window"]>=3,"字速、容差或局部阈值不合理")
    return cfg

def spoken(line,readings):
    # Longest exact phrase first, no cascading replacements. Digits/letters
    # count individually unless a reviewed pronunciation is supplied.
    if readings:
        pattern="|".join(re.escape(k) for k in sorted(readings,key=len,reverse=True))
        line=re.sub(pattern,lambda m:str(readings[m[0]]) if type(readings[m[0]]) is str else '字'*readings[m[0]],line)
    return len(CHARS.findall(line))

def retained(edl):
    end=0
    for i,z in enumerate(edl["ranges"],1):
        a,b=z["source_start"],z["source_end"]
        need(0<=a<b and abs(end-z["output_start"])<.002 and abs(end+b-a-z["output_end"])<.002,
             f"EDL 保留段 {i} 的原速时间不连续")
        end=z["output_end"]
        need(isinstance(z["quote"],str),f"保留段 {i} 缺拼后文稿")
        yield (z["output_start"],end,z["quote"],z.get("reading"))
    need(end>0 and abs(end-edl.get("expected_output_duration",end))<.002,"原速总时长不匹配")

def distribution(rows,cfg):
    counts=[];points=[];flag=set()
    for a,b,line,reword in rows:
        spoken_line=reword if reword is not None else line
        need(isinstance(spoken_line,str) and (not line.strip() or spoken_line.strip()),"读音字段为空")
        n=spoken(spoken_line,cfg["readings"]); counts.append(n)
        for k in TOKENS.findall(spoken_line):
            if k not in cfg["readings"] and len(k)>1: flag.add(k)
        points.extend(a+(j+.5)*(b-a)/n for j in range(n))
    need(points,"未找到有效口播字，不能推断速度")
    return counts,points,sorted(flag)

def locate_points(edl,counts,uniform,words):
    # The approved quotes determine the count. The shape of local speech
    # follows the raw word timing, regardless of homophones in the ASR.
    placed=[];offset=0;timed=0
    if not words:return uniform,0
    timing=[]
    for w in words:
        a,b=w['start'],w['end'];k=len(CHARS.findall(w.get("text",w.get("word",""))))
        need(0<=a<=b and math.isfinite(b),"原始词级时间无效")
        timing.extend(a+(i+.5)*(b-a)/k for i in range(k))
    timing.sort()
    for z,n in zip(edl["ranges"],counts):
        a,b=z["source_start"],z["source_end"]
        pts=timing[bisect.bisect_left(timing,a):bisect.bisect_left(timing,b)]
        if n and .75*n<=len(pts)<=1.25*n:
            timed+=1
            for i in range(n):
                x=max(0,min(len(pts)-1,(i+.5)*len(pts)/n-.5))
                j=int(x);t=pts[j]+(x-j)*(pts[min(j+1,len(pts)-1)]-pts[j])
                placed.append(z['output_start']+t-a)
        else:
            placed.extend(uniform[offset:offset+n])
        offset+=n
    need(len(placed)==len(uniform),"发音字数与时间点不符")
    return sorted(placed),timed

def peak(points,duration,window):
    if duration<window:return None
    # For a sliding half-open window the count can only increase when
    # its start advances to the next point. Include the exact tail as well.
    best=(-1,None)
    for a in [0,*points,duration-window]:
        if a>duration-window:continue
        n=bisect.bisect_left(points,a+window-1e-8)-bisect.bisect_left(points,a)
        if n>best[0]:best=n,a
    return {"start":round(best[1],3),"seconds":window,"cpm":round(best[0]*60/window,2)}

def recommend(edl,custom=None,words=None):
    cfg=config(custom)
    rows=list(retained(edl));dur=rows[-1][1]
    counts,points,unknown=distribution(rows,cfg)
    points,timed=locate_points(edl,counts,points,words)
    raw=len(points)*60/dur
    ideal=cfg["target"]/raw
    notes=[]; reasons=[]
    fixed="fixed" in cfg
    # Avoid speeding through slow introductions followed by rapid speech.
    def estimate(k):
        w=cfg["window"]*k
        m=peak(points,dur,w)
        if not m:return None
        return {"start":round(m["start"]/k,2),"seconds":cfg["window"],"cpm":round(m["cpm"]*k,1)}
    if fixed:
        speed=cfg["fixed"];reasons.append("explicit_speed")
    elif dur<cfg["min_seconds"]:
        speed=1.;reasons.append("short_sample");notes.append("短样本沿用原速或按同说话人完整单元重新估算")
    else:
        speed=min(cfg["max_speed"],max(cfg["min_speed"],ideal))
        if speed!=ideal:reasons.append("safety_bound")
        if abs(raw-cfg["target"])<=cfg["tolerance"]:
            speed=1.;reasons.append("already_in_band")
        speed=round(speed,3)
        while speed>cfg["min_speed"] and (estimate(speed) or {}).get("cpm",0)>cfg["local_limit"]:
            if "local_density" not in reasons:reasons.append("local_density")
            speed=max(cfg["min_speed"],round(speed-.005,3))
    local=estimate(speed);expected=raw*speed
    if not fixed and abs(expected-cfg["target"])>cfg["tolerance"]:notes.append("预计字速超出目标带，查气口、内容密度和安全范围")
    if local and local["cpm"]>cfg["local_limit"]:notes.append("有密集段，须试听局部")
    if unknown:notes.append("核实缩写和数字的念法，必要时传入 readings 或逐段 reading")
    return dict(version="pace/2",method="fixed" if fixed else "target_cpm",policy=cfg,
                word_timed_ranges=timed,estimated_ranges=len(rows)-timed,retained_seconds=round(dur,6),characters=len(points),source_cpm=round(raw,2),
                ideal_speed=round(ideal,6),speed=speed,expected_seconds=round(dur/speed,4),
                expected_cpm=round(expected,2),peak_estimate=local,range_counts=counts,
                check_readings=unknown,reasons=reasons or ["target"],review=notes)

def measure(cues,duration,custom=None,chapters=None):
    cfg=config(custom)
    check_cues(cues,duration)
    counts,points,unknown=distribution([(z["s"],z["e"],text(z),z.get("reading")) for z in cues],cfg)
    cpm=len(points)*60/duration
    local=peak(points,duration,cfg["window"]);by_chapter=[]
    ch=chapters or [{"cue":1,"name":"全片"}]
    pos=[z["cue"]-1 for z in ch]+[len(cues)]
    need(pos[0]==0 and pos==sorted(set(pos)),"章节必须从首波开始且按顺序递进")
    for z,i,j in zip(ch,pos,pos[1:]):
        a=cues[i]["s"] if i else 0;b=cues[j]["s"] if j<len(cues) else duration
        by_chapter.append(dict(name=z["name"],start=a,end=b,characters=sum(counts[i:j]),cpm=round(sum(counts[i:j])*60/(b-a),2)))
    return dict(characters=len(points),duration=duration,cpm=round(cpm,2),peak=local,chapters=by_chapter,
                check_readings=unknown,in_band=abs(cpm-cfg["target"])<=cfg["tolerance"],
                dense=bool(local and local["cpm"]>cfg["local_limit"]),window_basis="均分每波字幕内的发音字数")

def main():
    ap=argparse.ArgumentParser(description="原速 EDL 算倍率，或结合最终字幕和真实时长复核。只读。")
    ap.add_argument("input",type=Path)
    ap.add_argument("--policy",type=Path)
    ap.add_argument("--target",type=float)
    ap.add_argument("--words",type=Path,help="与 EDL 绑定的原片词级 JSON，用于局部密度")
    ap.add_argument("--duration",type=float,help="后验模式，input 为 cues.json")
    ap.add_argument("--chapters",type=Path,help="后验模式，带 chapters 的镜头表或章节数组")
    a=ap.parse_args()
    cfg=read(a.policy) if a.policy else {}
    if a.target is not None:
        need("fixed" not in cfg,"目标字速与手动倍速冲突")
        cfg["target"]=a.target
    data=read(a.input);words=None
    if a.words:
        need(a.duration is None,"原片词级时间不能用于剪后复测")
        raw=read(a.words)
        need(data.get("source_sha256") and raw["source_sha256"]==data["source_sha256"],"原始词轴不匹配")
        words=raw["words"]
    chapters=None
    if a.chapters:
        need(a.duration is not None,"--chapters 用于已有母版时长的复测")
        c=read(a.chapters);chapters=c["chapters"] if isinstance(c,dict) else c
        need(isinstance(chapters,list) and chapters,"空章节表")
    report=recommend(data,cfg,words) if a.duration is None else measure(data,a.duration,cfg,chapters)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:sys.exit(f"未通过 · {e}")
