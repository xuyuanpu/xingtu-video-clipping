"""Read the current programme before assigning artwork. Text clues are review aids."""
from __future__ import annotations
import re,sys,argparse,json,datetime as dt
from pathlib import Path
SIGNS=[s+"座" for s in "白羊 金牛 双子 巨蟹 狮子 室女 天秤 天蝎 射手 摩羯 水瓶 双鱼".split()]
PLANETS="水星 金星 火星 木星 土星 天王星 海王星 月亮 太阳".split()
EVENTS={"ingress":r"进入|换座|移入|进驻","retrograde":r"逆行|逆转","direct":r"顺行|转顺",
        "aspect":r"合相|对冲|三分相|四分相|六合|相位|拱相|刑相","eclipse":r"日食|月食"}
TYPES={"talk","monthly","new-moon","full-moon","event","other"}|set(EVENTS)
LESSONS={"reference-order","event-title","sign-title","moon-window","wish-steps","event-motion","sign-index","clear-space","source"}
ILLUSTRATED={"moon-window","wish-steps","event-motion","sign-index","clear-space"}
RULES={"reference-order":2,"moon-window":2,"wish-steps":1,"event-motion":1,"sign-index":1,"clear-space":1}
def require(q,message):
    if not q:raise ValueError(message)
def plain(x):return re.sub(r"[{}\s，。？！、,.:：!？]","",x)
def section_candidates(cues):
    """Propose actual changes of addressee, not the constellation hosting a transit."""
    results=[]
    for n,z in enumerate(cues,1):
        v=plain(z["t"])
        for sign in SIGNS:
            if sign[:2] not in v:continue
            prefix,tail=v.split(sign[:2],1)
            tail=tail.removeprefix("座")
            address=re.search(r"上升(?:或者?是?)?太阳$|(?:然后|下面|最后|接下来|轮到|重头戏|继续|再来|先来|首先|先看|先说|再说|说完|再聊|再看|我们看|它对|接着|来看|来聊|从)[^星]{0,8}$",prefix)
            # A leading zodiac word in "射手座新月"/"白羊座的太阳" need not be a new chapter.
            standalone=not prefix and bool(re.match(r"(这[一次]|这轮|这回|的朋友|们|(?:水|金|火|木|土|天王|海王|冥王)星|你|要|啦|$)",tail))
            if address or standalone:
                results.append({"sign":sign,"cue":n,"s":z["s"],"t":v})
    return results

def inspect(cues):
    require(cues,"没有口播")
    lines=[plain(z['t']) for z in cues];all_text="".join(lines)
    # Search the introduction, not the first incidental transit in a monthly reading.
    intro="".join(v for z,v in zip(cues,lines) if z['s']-cues[0]['s']<88)
    lead=all_text[:92]
    if re.search(r"月(?:份)?的?运势|月运|本月.{0,9}运势",lead[:48]):kind="monthly"
    elif re.search(r"满月(?:清理|断舍离)|满月.{0,14}清理",intro):kind="full-moon"
    elif re.search(r"新月.{0,32}许愿|许愿.{0,36}新月|许愿方向",intro):kind="new-moon"
    elif re.search(r"月(?:份)?的?运势|月运|本月.{0,9}运势",lead):kind="monthly"
    else:
        # Keep the earliest stated transition. Later sentences often contrast it with the previous state.
        hits=[(m.start(),k) for k,pattern in EVENTS.items() for m in re.finditer(pattern,lead)]
        kind=min(hits)[1] if hits else "other"
    planets=sorted([p for p in PLANETS if p in lead],key=lead.index)
    def names(raw):
        return sorted([p for p in SIGNS if p[:2] in raw],key=lambda p:raw.index(p[:2]))
    scope=names(all_text)
    if kind in ("full-moon","new-moon"):
        daylabel='新月' if kind=='new-moon' else '满月'
        m=re.search(r"("+"|".join(SIGNS)+r")"+daylabel+"|(?:落在了?|发生在)("+"|".join(SIGNS)+")",intro)
        event_sign=next(filter(None,m.groups()),None) if m else None
    else:
        event_sign=None
        signs_re="("+"|".join(x[:2] for x in SIGNS)+")座?"
        if kind=="ingress":
            m=re.search("(?:"+EVENTS[kind]+r")(?:到|了|到了)?"+signs_re,lead)
            if m:event_sign=m[1]+"座"
        elif kind in ("retrograde","direct"):
            m=re.search(r"(?:在|落入|回到)"+signs_re+r"(?:里|内|中|开始|恢复|重新|正式|将|会|的|上|转为){0,4}(?:"+EVENTS[kind]+")",lead)
            if m:event_sign=m[1]+"座"
    markers={}
    for label,pattern in {"日期":r'\d+月\d+[日号]',"时刻":r'\d+点\d+分|\d+时\d+分',"窗口":r'\d+小时',
             "步骤":r'步骤|写在|随身|枕头|①|②|③',"参照":r'上升星座|太阳星座',"原书":r'这本书|翻到',
             "清理":r'清理|清出去|捐掉|放下',"生活例子":r'比如|举例|例如',"月内阶段":r'[上中下]旬',
             "话题":r'财富|事业|感情|工作|健康',"片尾":r'搜索|测评|小程序'}.items():
        markers[label]=[i for i,v in enumerate(lines,1) if re.search(pattern,v)]
    segments=section_candidates(cues)
    subject=(names(lead) or [None])[0] if kind=="monthly" and len(segments)<2 else None
    return dict(suggested_kind=kind,subject_candidate=subject,section_candidates=segments,
        planet_mentions=planets,event_sign_candidate=event_sign,
        mentioned_signs=scope,anchors=markers,review="只作定位。星体所在星座、讲解对象、参照顺序和时间须回到整句核对。")

def check_topic(b,cues):
    k=b.get("kind","talk")
    require(k in TYPES,"未登记的节目类型。新内容先按 other 分镜")
    spoken="".join(plain(z['t']) for z in cues)
    if b.get("zodiac") is not None:
        require(b["zodiac"] in SIGNS and b["zodiac"][:2] in spoken,"月运或主星座与原话不符")
    if k=="monthly":
        require(b.get("zodiac") in SIGNS or b.get("signs"),"月运要指明本期讲述对象")
    signs=b.get("signs",[])
    if signs:
        require(len(signs)==len(set(signs)) and all(s in SIGNS and s[:2] in spoken for s in signs),"星座顺序表包含重复、错名或无原话的星座")
        if b.get("all_signs"):require(set(signs)==set(SIGNS),"声明全十二星座却没有覆盖齐")
    elif b.get("all_signs"):raise ValueError("全十二星座节目缺少顺序表")
    sections=b.get("sections",[])
    if b.get("all_signs") or sections:
        require([q["sign"] for q in sections]==signs and len(sections)>0,"需逐章给出本期讲解顺序和原话锚点")
        previous=0
        for row in sections:
            i=row["cue"]
            require(type(i) is int and previous<i<=len(cues),"星座章节锚点重复、错序或越界")
            require(row["sign"][:2] in plain(cues[i-1]["t"]),"星座章节未对准本段口播")
            previous=i
    if b.get("event"):
        e=b["event"]
        require(e["planet"] in PLANETS,"没有对应的天体图。改用本期自定义素材")
        if k in ("new-moon","full-moon"):
            require(e["planet"]=="月亮" and e.get("phase")==("new" if k=="new-moon" else "full"),"节目与封面月相不符")
            require(("新月" if k=="new-moon" else "满月") in spoken,"本期口播没有对应月相")
        if k in EVENTS:require(re.search(EVENTS[k],spoken) and (e["planet"] in spoken or k=="eclipse"),"事件方向或主体与原话不符")
        if k=="eclipse":require({e["planet"],e.get("other_planet")}=={"太阳","月亮"},"日月食请核对日月示意")
        if e.get("event_sign"):require(e["event_sign"] in SIGNS and e["event_sign"][:2] in spoken,"未找到事件所在星座")
        if k in ("aspect","eclipse"):
            require(e.get("other_planet") in PLANETS and e["other_planet"]!=e["planet"],"双星体画面缺少对应天体")
            if k=="aspect":require(e["other_planet"] in spoken,"第二天体无原话依据")
    return k

def check_special(z,b,spoken,lo,hi):
    r=z["recipe"];kind=b.get("kind","talk")
    line=plain("".join(c['t'] for c in spoken[lo-1:hi]))
    ref=z.get("evidence",[lo,hi])
    require(len(ref)==2 and all(type(x) is int for x in ref) and 1<=ref[0]<=ref[1]<=len(spoken),"证据范围错误")
    evidence=plain("".join(c['t'] for c in spoken[ref[0]-1:ref[1]]))
    def gate(q,msg):require(q,"镜头 "+z["id"]+" · "+msg)
    if z.get("current_sign"):
        gate(z["current_sign"] in SIGNS and z["current_sign"][:2] in evidence,"本段讲述对象缺原话")
    if r not in LESSONS:return
    gate((r in ILLUSTRATED)==(z["mode"]!="实拍"),"演示与真人镜头类型错误")
    if r=="source":return
    if r in {"event-title","event-motion"}:
        ev=z["event"]
        gate(ev in set(EVENTS)|{"new-moon","full-moon"} and ev==kind,"事件类别不一致")
        gate(z["planet"] in PLANETS,"天体图未登记")
        visible=plain(z["title"]+z.get("deck","")+"".join(z.get("labels",[])))
        for date in re.findall(r'\d+月\d+[日号]',visible):
            gate(date.replace("号","日") in evidence.replace("号","日"),"题头日期没有本段依据")
        if ev in ("direct","ingress","retrograde","aspect"):
            gate(z["planet"] in visible,"标题漏掉本期天体")
            if z.get("event_sign"):gate(z["event_sign"][:2] in visible,"标题未显示当期事件星座")
        if ev in EVENTS:
            gate(re.search(EVENTS[ev],evidence) and (z["planet"] in evidence or ev=="eclipse"),"事件方向或天体没有原话依据")
            if ev=="eclipse":gate({z["planet"],z.get("other_planet")}=={"太阳","月亮"},"日月食需要日月")
            if ev in ("retrograde","direct","ingress"):
                gate(re.search(EVENTS[ev],z["title"]+"".join(z.get("labels",[]))),"题头需明确事件方向")
                if ev!="ingress":
                    opposite="direct" if ev=="retrograde" else "retrograde"
                    gate(not re.search(EVENTS[opposite],z["title"]),"标题含相反运动，分开界定转向前后")
        if ev in {"new-moon","full-moon"}:
            phase_word="新月" if ev=="new-moon" else "满月"
            gate(z["planet"]=="月亮" and z.get("phase")==("new" if ev=="new-moon" else "full") and
                 phase_word in evidence and phase_word in visible,"月相不一致")
        if z.get("event_sign"):
            gate(z["event_sign"] in SIGNS and z["event_sign"][:2] in evidence,"本段没有对应事件星座")
        if ev=="ingress":gate(z["event_sign"] in SIGNS and z["event_sign"][:2] in evidence,"换座需有目标星座")
        if ev=="aspect":gate(z.get("other_planet") and z["other_planet"] in evidence and
                            z["other_planet"] in visible,"相位缺少第二天体依据")
        if ev=="eclipse":
            gate(any(tag in visible and tag in evidence for tag in ("日食","月食")),"日食、月食与标题不符")
        if ev in {"aspect","eclipse"}:gate(z.get("other_planet") in PLANETS and z["other_planet"]!=z["planet"],"双星体不全")
        for k in ("planet","event_sign","other_planet"):
            if b.get("event",{}).get(k):gate(z.get(k)==b["event"][k],"讲解对象不能覆盖天体信息")
        if r=="event-motion":gate(len(z["labels"])==1,"需要一项准确的事件说明")
        if z.get("break_at"):gate(0<z["break_at"]<len(z["title"]),"标题换行位置无效")
    if r=="reference-order":
        gate(len(z["beats"])==len(z["labels"])==2 and len(set(z["labels"]))==2,"核对参照顺序")
        for ref,j,limit in zip(z["labels"],z["beats"],z["beats"][1:]+[hi+1]):
            block=plain("".join(c["t"] for c in spoken[j-1:limit-1]))
            gate(ref in ("上升星座","太阳星座","月亮星座") and ref in block,"参照对象或顺序与原话不符")
    if r=="sign-title":
        gate(z.get("sign") in SIGNS and z["sign"][:2] in line,"星座章名与本段不符")
        gate(z["sign"][:2] in z["title"]+z["deck"],"章名未显示本段讲解对象")
        if b.get("sections"):
            gate(any(r["sign"]==z["sign"] and lo<=r["cue"]<=hi for r in b["sections"]),"讲解对象与章节表不对应")
    if r=="sign-index":
        gate(z["signs"]==b.get("signs") and len(z["signs"])==len(z["beats"]),"逐个对象与实际顺序未对齐")
        for name,j in zip(z["signs"],z["beats"]):gate(name[:2] in plain(spoken[j-1]["t"]),"章节锚点必须是讲到该星座的位置")
    if r=="wish-steps":
        gate(kind=="new-moon" and 1<=len(z["steps"])<=4 and len(z["steps"])==len(z["beats"]),"按本期实际步骤分镜，过长时分屏")
        gate(all(q and len(q)<=12 for q in z["steps"]),"步骤请精简或分屏")
        anchors=z.get("step_quotes",[])
        gate(len(anchors)==len(z["steps"]),"逐项绑定步骤依据")
        for quote,j,limit in zip(anchors,z["beats"],z["beats"][1:]+[hi+1]):
            block=plain("".join(c["t"] for c in spoken[j-1:limit-1]))
            gate(quote and plain(quote) in block,"步骤依据错序或没有对准本步口播")
    if r=="clear-space":
        gate(kind=="full-moon" and len(z["labels"])==2 and re.search("清|放下|整理|舍弃|用不上",line),"清理必须有实际取舍动作")
        gate(re.search(r"资料|讲义|试卷|纸张|文件|书桌",line),"书桌清理只演示纸质资料，其他对象请另选具体动作")
    if r=="moon-window":
        gate(kind in {"new-moon","full-moon"} and z.get("phase")==("new" if kind=="new-moon" else "full"),"月相与节目不一致")
        phase_word="新月" if kind=="new-moon" else "满月"
        gate(phase_word in z["title"]+z["deck"] and phase_word in evidence,"时间窗应显示并对应本期月相")
        gate(len(z["dates"])==2 and len(z["beats"])==2,"时间窗需两个原话落点")
        parsed=[]
        for (day,clock),j,limit in zip(z["dates"],z["beats"],z["beats"][1:]+[hi+1]):
            m=re.fullmatch(r'(\d{1,2})月(\d{1,2})日',day)
            t=re.fullmatch(r'(\d{2}):(\d{2})',clock)
            gate(m and t,"日期格式为 M月D日，时刻为 HH:MM")
            month,d=map(int,m.groups());hh,mm=map(int,t.groups())
            gate(0<=hh<24 and 0<=mm<60,"时间越界")
            utterance="".join(c["t"] for c in spoken[j-1:limit-1])
            proof=plain(re.sub(r"(\d{1,2})[:：](\d{2})",r"\1点\2分",utterance)).replace("号","日").replace("的","")
            proof=re.sub(r"(\d+)[点时]整",r"\1点0分",proof)
            proof=proof.replace("中午12点","下午12点").replace("中午12时","下午12时")
            gate(re.search(rf'(?<!\d)0?{month}月0?{d}日',proof),"日期无原话")
            meridian=("下午|晚上|傍晚" if hh>=12 else "上午|早上|凌晨")
            gate(re.search(rf'(?<!\d)0?{month}月0?{d}日(?:(?:{meridian})?0?{hh}[点时]0?{mm}分|(?:{meridian})0?{hh%12 or 12}[点时]0?{mm}分)',proof),"日期与时分没有成对依据，检查午别")
            parsed.append((month,d,hh,mm))
        hours=re.fullmatch(r'(\d+)小时',z["duration_label"])
        gate(hours and z["duration_label"] in evidence,"时长未在原话明确，不要造时间窗")
        year=b.get("year")
        gate(type(year) is int and 1<=year<=9998,"需要本期年份来复核日期和时长")
        a,bx=parsed
        s=dt.datetime(year,*a);e=dt.datetime(year+int(bx[0]<a[0]),*bx)
        gate((e-s).total_seconds()==int(hours[1])*3600 and e>s,"起止时刻与时长不一致")
    return True

if __name__=="__main__":
    p=argparse.ArgumentParser(description="只读定位节目类型与关键原话。先核对，再选择镜头。")
    p.add_argument("cues",type=Path)
    try:print(json.dumps(inspect(json.loads(p.parse_args().cues.read_text(encoding='utf-8-sig'))),indent=1,ensure_ascii=False))
    except (KeyError,OSError,TypeError,ValueError) as e:sys.exit(str(e))
