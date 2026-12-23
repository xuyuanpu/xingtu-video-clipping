"""Semantic and timing preflight for Xingtu. No media operations or external calls."""
from __future__ import annotations
import argparse, json, re, math, sys
from pathlib import Path
from topics import check_topic,check_special,LESSONS,ILLUSTRATED,RULES,PLANETS,EVENTS

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def need(value, message):
    if not value:
        raise ValueError(message)

def text(cue):
    return cue["t"].replace("{","").replace("}","")

def stamp(t):
    ms=round(t*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def srt(cues):
    return "".join(f"{n}\n{stamp(z['s'])} --> {stamp(z['e'])}\n{text(z)}\n\n" for n,z in enumerate(cues,1))

def check_cues(cues, end):
    need(cues and math.isfinite(end) and end>0, "缺少时间线")
    last=0
    for n,z in enumerate(cues,1):
        msg=f"字幕 {n}"
        need(last<=z["s"]<z["e"]<=end+.001,msg+" 时间越界或重叠")
        need(round(1000*z["s"])<round(1000*z["e"]),msg+" 不足一毫秒")
        need(re.fullmatch(r"(?:[^{}\r\n]|\{[^{}\r\n]+\})+",z["t"]) and text(z).strip(),msg+" 强调括号或内容无效")
        need("处女座" not in text(z),msg+" 使用室女座")
        last=z["e"]
    return "".join(text(z) for z in cues)

# The same nouns can imply opposite actions. States below are checked against
# distinct renderers, not used to select a shot from the script by keyword.
RELATIONS={
 "introduce":("expand",3,"introduces"),
 "narrow":("select",3,"keep"),
 "assist":("support",2,"deliver"),
 "join":("coordinate",2,"combine"),
 "meet":("encounter",2,"reply"),
 "repair":("reconcile",2,"embrace"),
 "handover":("delegate",2,"accept"),
}
KINDS=set(RELATIONS)|LESSONS|{"front","host","tempo","route","spend","proofread","save","closing","search"}
BEATS={**RULES,"front":0,"tempo":1,"introduce":3,"narrow":1,"assist":1,"join":1,"meet":2,
       "repair":3,"handover":2,"route":3,"spend":2,"proofread":2,"save":2,"closing":2,"search":1}
EXAMPLES={"introduce","narrow","assist","join","meet","repair","handover","proofread","save","spend","tempo","route"}
RISK=("一定发财","保证升职","必定复合","100%成功","稳赚不赔","必脱单","上升点","第十一宫")

def mark_overview(book,shots,cues):
    """Keep peer summaries in the opening chapter on the same full camera."""
    span=book.get("overview")
    if book.get("kind")!="monthly":
        need(span is None,"月运总览不能套用到其他题材")
        return
    # Older monthly boards did not label the overview. Match the opening
    # run of parallel periods, never a later wealth / work chapter.
    first=1 if shots[0]["recipe"]=="front" else 0
    chapters=book.get("chapters",[])
    boundary=chapters[1]["cue"] if len(chapters)>1 else len(cues)+1
    phase=re.compile(r"^(上旬|中旬|下旬|月初|月中|月底|月末)")
    opening=[]
    for z in shots[first:]:
        m=phase.match(z.get("deck","").strip())
        lo,hi=z["cues"]
        if hi>=boundary or not m or m[1] not in "".join(text(q) for q in cues[lo-1:hi]):break
        opening.append((z,m[1]))
    auto=[z for z,_ in opening] if len({part for _,part in opening})>=2 else []
    if span is not None:
        need(isinstance(span,list) and len(span)==2 and all(type(n)==int for n in span)
             and 1<=span[0]<=span[1]<=len(cues),"总览需给出对应字幕首末编号")
        group=[s for s in shots if span[0]<=s["cues"][0] and s["cues"][1]<=span[1]]
        need(group and [group[0]["cues"][0],group[-1]["cues"][1]]==span,"总览边界须落在镜头切点")
        need(all(z in group for z in auto),"同组月运总览不能只标其中一段")
    else:group=auto
    for z in group:
        need(z["mode"]=="实拍" and z["recipe"]=="host",f'镜头 {z["id"]} · 月运总览须保持真人全屏与统一的头部小动画，具体演示留在正文')
        z["monthly_overview"]=True

def check_host_planet(scene,line,beats,cues,check):
    name=scene.get("planet")
    check(name in PLANETS and name in scene["deck"] and name in line,"小动画天体需与口播和题签相符")
    check(len(beats)==1,"头部天体动作需要一个口播锚点")
    mode=scene.get("variant")
    if mode in ("retrograde","direct"):
        check(re.search(EVENTS[mode],scene["deck"]) and re.search(EVENTS[mode],text(cues[beats[0]-1])),
              "头部星体的方向或口播锚点不符")
    elif mode=="sequence":
        other=scene.get("other_planet")
        check(other in PLANETS and name!=other and other in scene["deck"] and
              name in text(cues[beats[0]-1]) and line.find(other)>line.find(name) and "先后" in line,
              "两颗天体须按口播先后出现，不可擅自加星或改成相位")

def compile_story(book,cues,end,renderable=False):
    check_cues(cues,end)
    need(book["schema"]=="xingtu-story/2","未识别的镜头表")
    check_topic(book,cues)
    scenes=book["scenes"]
    need(scenes and isinstance(scenes,list),"空镜头表")
    expected=1
    seen=set()
    output=[]
    for idx,scene in enumerate(scenes):
        sid=scene["id"]
        need(sid and sid not in seen,"镜头编号重复或为空")
        seen.add(sid)
        def check(cond,problem):
            need(cond,f"镜头 {sid} · {problem}")
        lo,hi=scene["cues"]
        check(type(lo)==type(hi)==int and lo==expected and lo<=hi<=len(cues),"字幕编号须连续、不重叠且从 1 开始")
        expected=hi+1
        line="".join(text(z) for z in cues[lo-1:hi])
        check(scene.get("source") and scene["source"] in line,"没有匹配到本段原话")
        recipe=scene["recipe"]
        if renderable:
            check(recipe in KINDS,"当前秘境渲染器不支持此镜头。单独设计或接入本地扩展后再预检")
        check(recipe not in ("network","Network","constellation-people","star-links"),"抽象连线不能独立表达人物关系")
        mode=scene["mode"]
        check(mode in ("实拍","演示","原物","天象"),"未声明画面性质")
        title=scene["title"]
        check(isinstance(title,str) and title.strip(),"缺少标题")
        copy=" ".join([title,scene.get("deck",""),*scene.get("labels",[]),*scene.get("steps",[])])
        check(not any(w in copy for w in RISK) and "处女座" not in copy and not re.search(r"第[一二三四五六七八九十\d]+宫",copy),"核对断言、敏感元素或术语")
        start=0 if lo==1 else cues[lo-1]["s"]
        stop=cues[hi]["s"] if hi<len(cues) else end
        if renderable and recipe!="source":
            check(isinstance(scene.get("deck"),str) and scene["deck"].strip(),"缺少本期题签")
        beats=scene.get("beats",[])
        check(len(beats)>=BEATS.get(recipe,0) and all(type(i)==int and lo<=i<=hi for i in beats)
              and beats==sorted(set(beats)),"动作锚点缺失、非递增或落到其它段")
        check_special(scene,book,cues,lo,hi)
        if recipe=="host" and scene.get("motif")=="planet":
            check_host_planet(scene,line,beats,cues,check)
        times=[round(cues[i-1]["s"]-start,4) for i in beats]
        check(len({round(t*30) for t in times})==len(times),"动作落在同一帧")
        if mode!="实拍" or recipe in EXAMPLES:
            check(mode!="实拍","没有说明演示边界")
            states=[scene.get(k,"").strip() for k in ("before","action","after","silent")]
            check(all(states) and len(set(states[:3]))==3,"缺少可观察的前态、动作、结果或无字验收题")
            check(not all(re.fullmatch(r"(星点|星球|圆点|线条|星光|光晕|图标|标签|连线|节点|点亮|连接|闪烁|浮现|放大|逐个|渐显|出现|[ ，、。])+",
                                       q) for q in states[:3]),"只有装饰动作")
            check(stop-start>=1.1 and (not times or stop-start-times[-1]>=.48),"没有时间看清结果，退回实拍或调整镜头")
        if recipe in EXAMPLES:
            check(mode=="演示","插画或虚构例子必须标明演示")
        if scene.get("intent") in {v[0] for v in RELATIONS.values()}:
            check(recipe in RELATIONS or (not renderable and recipe.startswith("custom-") and scene.get("actors") and scene.get("transfer")),"关系镜头缺少对应动作")
        if recipe in RELATIONS:
            intent,n,verb=RELATIONS[recipe]
            roles=scene.get("actors",[])
            check(intent==scene.get("intent") and scene.get("transfer")==verb,"角色动作与意图不匹配")
            check(all(isinstance(x,str) and x.strip() for x in roles) and len({x.strip() for x in roles})>=n,"需要区分具体角色")
            check(len(beats)>0,"缺少互动时间")
            if recipe=="introduce":
                check(times[1]-times[0]>=.65 and stop-start-times[1]>=.95,"给引荐和新人出现留出可读时间")
        if renderable:
            check(recipe in EXAMPLES|ILLUSTRATED or mode=="实拍","当前引擎只支持实拍及明确声明的演示")
            if recipe=="host":
                if scene.get("motif")=="moon":
                    phase_word={"new":"新月","full":"满月"}.get(scene.get("phase"))
                    check(phase_word and phase_word in scene["title"]+scene["deck"],"月相须按原话确认")
                options={"moon":[None],"planet":["retrograde","direct","sequence"],"folder":[None,"clock","check","pause"],"coins":[None,"wallet","receipt"],
                         "book":[None,"action"],"map":[None],"hero":[None]}
                check(scene.get("motif") in options and scene.get("variant") in options[scene["motif"]],"请指定与这期内容相符的图形，缺少原型先做定制")
            if recipe in {"narrow","assist","join"}:
                check(stop-start-times[0]>=1.47,"互动收束时间不足")
            if recipe=="introduce":
                check(times[2]-times[1]>=.95 and stop-start-times[2]>=1.18,"名片、新朋友和扩大后的结果需要各自的停留时间")
            if recipe=="handover":check(times[1]-times[0]>=.6,"交接太快")
            if recipe=="front" and times:
                check(len(times) in (2,3) and times[0]>=.85 and times[1]-times[0]>=.45 and
                      (len(times)==2 or times[2]-times[1]>=.63) and stop-start-times[-1]>=.72,"开场来不及读")
            if recipe in {"introduce","narrow","assist","join"}:
                negatives={"introduce":"(?:收窄|缩小|精简|减少|拒绝|停止|不再拓展|别再扩|不要扩大)",
                           "narrow":"(?:扩大|拓宽|扩展|拓展|结识更多|引荐新人)",
                           "assist":"(?:无人协助|没有人帮|靠自己完成)","join":"(?:取消合作|终止合作|各做各的)"}
                check(not re.search(negatives[recipe],scene["source"]),"原话可能与演示方向相反，请复核否定和转折，选具体的语义单元")
            if recipe=="search":
                check(scene["labels"][0] in line,"品牌名没有当期原话依据")
        if recipe=="proofread":
            rows=scene.get("comparison",[])
            check(len(rows)==2 and all(len(x)==2 and 1<=len(x[0])<=3 and re.fullmatch(r"[0-9]{1,3}",x[1]) for x in rows)
                  and rows[0][1]!=rows[1][1],"示范核对需要两项可区分的当期示例")
        if recipe=="front":
            focus=scene.get("focus",[])
            check(idx==0 and len(focus)<=2 and len(beats)==(1+len(focus) if focus else 0),"按实际重点数量设置引题和每句的锚点")
            check(book.get("kind","talk") in ("monthly","talk","other"),"许愿、清理与行星事件应使用本期题头")
            if book.get("zodiac"):
                check(book["zodiac"] in scene["title"] and book["zodiac"][:2] in line,"开篇主体与口播不符")
            for i,parts in zip(beats[1:],focus):
                check(len(parts)==2 and all(parts) and "".join(parts)==text(cues[i-1]),"重点必须与所列字幕逐字一致")
        if recipe in {"route","spend","proofread","save","tempo","search","closing","meet","repair","handover","introduce","join","assist","narrow"}:
            needed={"route":3,"spend":2,"proofread":3,"save":2,"tempo":2,"search":2,"closing":2,"meet":2,"repair":2,"handover":2,"introduce":3,"join":2,"assist":2,"narrow":2}[recipe]
            check(len(scene.get("labels",[]))==needed and all(z.strip() for z in scene["labels"]),"镜头道具或动作文字数量不符")
        output.append(dict(scene,start=start,end=stop,at=times,first=round(start*30),last=round(stop*30)))
    need(expected==len(cues)+1,"片尾未覆盖")
    mark_overview(book,output,cues)
    if renderable:
        need(scenes[0]["recipe"] in ("front","host","event-title","sign-title","reference-order","source"),"第一帧须为实拍")
        need(all(z["last"]-z["first"]>=21 for z in output),"镜头太短，合并后再试")
    return output

def main():
    ap=argparse.ArgumentParser(description="镜头表只读预检，不读音视频，不调用模型。")
    ap.add_argument("board",type=Path)
    ap.add_argument("--kit",action="store_true",help="额外核对秘境引擎支持范围")
    args=ap.parse_args()
    b=read(args.board)
    c=read(args.board.parent/b["paths"]["cues"])
    shots=compile_story(b,c,b["frames"]/30,args.kit)
    print(json.dumps(dict(shots=len(shots),cues=len(c),inspect=[z["id"] for z in shots if z["mode"]!="实拍"],structural_pass=True,visual_understanding="unreviewed"),ensure_ascii=False))
if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        sys.exit(f"未通过 · {e}")
