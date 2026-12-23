"""Shared preflight. Do not accept a 'passed' flag as evidence on its own."""
from __future__ import annotations
import shutil,os,re,math
from pathlib import Path
from master import read,need,sha,key,verify_inputs,probe,output,ROOT
from pace import recommend,measure
from story import check_cues,srt,compile_story,EXAMPLES

def replay(raw,items,duration):
    offset=0;result=[]
    for item in items:
        i,j=item["source_range"]
        need(type(i)==type(j)==int and offset<=i<=j<=len(raw) and item["raw"]==raw[i:j],"原文或校正区间不相符")
        need(item["status"] in ("confirmed","format") and item["evidence"].strip() and 0<=item["s"]<item["e"]<=duration+.05,"校正缺时间或证据，或仍待听校")
        need(item["raw"]!=item["corrected"],"空校正")
        result.extend([raw[offset:i],item["corrected"]]);offset=j
    return "".join(result)+raw[offset:]

def source_bundle(b,parent):
    paths={k:(parent/v).resolve() for k,v in b["paths"].items()}
    ed,src,es=verify_inputs(paths)
    need(ed["unit_id"]==b["unit"],"单元编号不符")
    clean=read(paths["clean"]); h=sha(paths["master"])
    need(clean["sha256"]==h and clean["edl_sha256"]==es,"干净版或 EDL 失配")
    cfg=read(paths["pace"]) if paths.get("pace") else {}
    rate=recommend(ed,cfg,read(paths["source_asr"])["words"])
    need(abs(clean["speed"]-rate["speed"])<.00001,"策略算出的速度已经改变。另建干净版并重做对齐")
    v,a=probe(paths["master"]);duration=int(v["nb_frames"])/30
    need(int(v["nb_frames"])==clean["frames"]==b["frames"] and (v["width"],v["height"])==(1080,1920)
         and v["avg_frame_rate"]=="30/1" and v.get("color_space")=="bt709" and abs(float(a["duration"])-duration)<.055
         and abs(float(a["start_time"]))<.005 and abs(clean["duration"]-duration)<.003
         and abs(rate["expected_seconds"]-duration)<.055,"母版时基、色彩、音画或倍率异常")
    for k,field in [("whisper","source_sha256"),("paraformer","clean_master_sha256")]:
        raw=read(paths[k]);stage=read(paths[k+"_stage"])
        need(raw[field]==h==stage["clean_master_sha256"] and stage["output_sha256"]==sha(paths[k]) and
             stage["asr_profile"]==raw["asr_profile"] and raw["unit_id"]==stage["unit_id"]==b["unit"],k+" 的缓存不匹配")
        if k=="whisper":need(raw["words"],"缺少词级时间")
    need(raw["result"] and all(q.get("timestamp") for q in raw["result"]),"缺少逐字时间")
    original="".join(re.findall(r"[一-鿿0-9a-zA-Z]","".join(q["text"] for q in raw["result"])))
    ledger=read(paths["ledger"]);cues=read(paths["cues"])
    need(ledger["source"]==h and ledger["original"]==original,"校正源与识别不符")
    need(replay(original,ledger["corrections"],duration)==ledger["corrected"]==check_cues(cues,duration),"校正台账和字幕不相符")
    need(srt(cues)==paths["srt"].read_text(encoding="utf-8-sig"),"外置字幕与画面字幕不一致")
    need(all(math.ceil(z["s"]*30)<math.ceil(z["e"]*30) for z in cues),"有字幕不能在成片中落到任意一帧")
    rate["actual"]=measure(cues,duration,cfg,b["chapters"])
    return paths,h,cues,duration,rate

CHEN_CARD_SHA256="e5d2dc944a834aef2b4dd9aeb048345eb8b00b435954fc478ee4031d634f3d20"
CHEN_LINES=("陈安逸","星图深处研究院","中美双硕","大学老师")
def presenter_card(b,cues,shots):
    """Keep the approved presenter plate independent of topic and title treatment."""
    speaker=re.sub(r"\s+","",b.get("credit",""))
    opening=re.sub(r"[^\u4e00-\u9fff]","","".join(q["t"] for q in cues if q["s"]<6))
    chen="陈安逸" in speaker
    if "presenter_card" in b:
        need(b["presenter_card"]=="chen-anyi" and chen,"首屏介绍与讲者不符，核对 credit 和 presenter_card")
    need(chen or not re.search(r"(?:我是|这里是)陈安逸",opening),"口播为陈安逸，缺少首屏完整介绍")
    if not chen:return None
    plate=ROOT.parent/"assets"/"chen-anyi-intro.png"
    need(plate.is_file() and sha(plate)==CHEN_CARD_SHA256,"陈安逸的四行介绍原图缺失或已变动，禁止退回到姓名牌")
    # The 8-frame wipe into a cutaway must start after the fade-out.
    stop=min([b["frames"]]+[z["first"]-8 for z in shots if z["mode"]!="实拍"])
    need(stop>=126,"请为陈安逸完整介绍保留开场 4.2 秒真人画面和转场余量")
    return dict(id="chen-anyi",lines=list(CHEN_LINES),box=[98,max(559,b["headroom"]+43),236,342],
                times=[24,33,117,126],sha256=CHEN_CARD_SHA256,file=str(plate))

def design(b,parent,cues,duration):
    shots=compile_story(b,cues,duration,True)
    sx,sy,d=b["portrait"]
    need(0<=sx<=1080-d and 0<=sy<=1920-d and d>=340 and 425<=b["headroom"]<=min(650,sy+.1*d),"头像裁切或题头留白不合适")
    need(1<=len(b["series"])<=8 and len(b.get("credit",""))<=5,"系列名或署名长度不合适")
    need(b.get("edition") and b.get("name"),"需要真实的刊期和主题")
    need(len(b["covers"])==3 and len({z["frame"] for z in b["covers"]})==3,"需要三个不同真人帧")
    for z in b["covers"]:
        l,r=z["evidence"]
        need(type(z["frame"]) is int and 0<=z["frame"]<b["frames"] and 1<=l<=r<=len(cues) and
             len(z["title"])==2 and all(z["title"]) and z["sub"],"封面取帧、标题或依据有误")
    need(b["covers"][2].get("panel","hero") in (0,1,2,3,"hero","cast"),"第三张封面情景图格无效")
    for z in b["covers"]:
        need(not any(token in "".join(z["title"])+z["sub"] for token in ("处女座","稳赚不赔","必定复合","保证升职","一定发财")),"核对封面承诺和用词")
    ch=[]
    need(b.get("chapters") and b["chapters"][0]["cue"]==1,"配乐章表须从首波开始")
    need(b.get("sound",{}).get("mode","score") in ("score","voice"),"未登记的音频模式")
    for z in b["chapters"]:
        need(type(z["cue"]) is int and 1<=z["cue"]<=len(cues) and (not ch or ch[-1]["cue"]<z["cue"]),"分章锚点无效")
        need(z["score"] in ("dawn","work","coins","duet","home","silence"),"未登记的音色")
        ch.append(dict(z,start=0 if z["cue"]==1 else cues[z["cue"]-1]["s"]))
    assets={k:str((ROOT.parent/"assets"/f).resolve(strict=True)) for k,f in {
        "props":"ornaments.png","charms":"charms.png","vellum":"vellum.png","ocean":"ocean.png","planets":"planets.png","zodiac":"zodiac.png"}.items()}
    if b.get("kind") in {"new-moon","full-moon","ingress","direct","retrograde","aspect","eclipse"}:
        need(b.get("event") and not b.get("zodiac"),"事件封面用 event，逐星座听众请放在 sections")
    # A dedicated landscape plate is optional. The default is the current zodiac or event atlas.
    files={"cast":b.get("cast","portraits.png"),"art":b.get("art","stories.png")}
    if b.get("hero"):
        need(Path(b["hero"]).name!="aries.png" or b.get("zodiac")=="白羊座","白羊座主图误入其他题材")
        files["hero"]=b["hero"]
    need(b.get("zodiac") or b.get("event") or "hero" in files,"需要与本期主题对应的主图")
    for label,f in b.get("art_overrides",{}).items():
        need(label in assets,"新的图层需要配套画笔")
        files[label]=f
    for label,f in files.items():
        need(Path(f).suffix.lower() in (".png",".jpg",".jpeg",".webp"),"秘境使用本地静态图")
        assets[label]=str((ROOT.parent/"assets"/f if Path(f).name==f else parent/f).resolve(strict=True))
    from fonts_local import defaults
    fonts=defaults()
    if "XT Song" not in fonts and shutil.which("fc-match"):
        song=output("fc-match","-f","%{file}","Songti SC").strip()
        if song:fonts["XT Song"]=song
    for name,f in b.get("fonts",{}).items():
        fonts[name]=str((parent/f).resolve())
    need(all(Path(f).is_file() for f in fonts.values()),"需要提供本机有权使用的字体路径，见 fonts")
    presenter=presenter_card(b,cues,shots)
    if presenter:assets["introCard"]=presenter["file"]
    return dict(presenter=presenter,kind=b.get("kind","talk"),zodiac=b.get("zodiac"),event=b.get("event"),scenes=shots,chapters=ch,cues=cues,assets=assets,fonts=fonts,**{k:b.get(k,"") for k in ("headroom","portrait","series","name","edition","credit","frames","covers")})
