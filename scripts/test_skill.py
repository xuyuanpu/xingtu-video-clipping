"""Small offline regression set. No rendering, downloads or production writes."""
import copy, json, re, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from master import ROOT,save,sha,key,graph
from pace import recommend,spoken,measure,config,peak
from story import read,compile_story,srt,check_cues
from binding import replay,presenter_card,CHEN_CARD_SHA256
from sanctuary import state

def edl(*parts):
    rows=[];a=0
    for d,w in parts:
        rows.append(dict(source_start=a+5,source_end=a+d+5,output_start=a,output_end=a+d,quote=w if isinstance(w,str) else '字'*w))
        a+=d
    return dict(ranges=rows,expected_output_duration=a,playback_speed=1.18)

def sample():
    return read(ROOT.parent/"examples/board.json"),read(ROOT.parent/"examples/cues.json")

class Pacing(unittest.TestCase):
    def test_count_excludes_cut_and_punctuation(self):
        x=edl((20,"中文，"*50),(40,"  走！"*200))
        x["source_duration"]=210
        z=recommend(x)
        self.assertEqual((z["characters"],z["retained_seconds"],z["source_cpm"]),(300,60,300))
        self.assertEqual(1.15,z["speed"])
    def test_variable_speakers(self):
        rows=[(230,1.2),(290,1.19),(300,1.15),(310,1.113),(325,1.062),(350,1),(390,1)]
        for n,k in rows:
            with self.subTest(n=n):self.assertEqual(recommend(edl((60,n)))["speed"],k)
    def test_explicit(self):
        self.assertEqual(1.09,recommend(edl((60,289)),{"fixed":1.09})["speed"])
        self.assertEqual(1.1,recommend(edl((60,300)),{"target":330})["speed"])
        self.assertEqual(1,recommend(edl((60,430)),{"fixed":1})["speed"])
    def test_word_timed_burst(self):
        # The single long range has an ordinary average, but dialogue is dense at its start.
        words=[{"start":5+i*.15,"end":5+i*.15+.12,"text":"字"} for i in range(300)]
        plain=recommend(edl((60,300)))
        dense=recommend(edl((60,300)),words=words)
        self.assertEqual(plain["speed"],1.15)
        self.assertLess(dense["speed"],1.03)
        self.assertEqual(dense["word_timed_ranges"],1)
        self.assertIn("local_density",dense["reasons"])
    def test_bad_word_coverage_falls_back(self):
        z=recommend(edl((60,300)),words=[dict(start=5,end=5.4,text="字")])
        self.assertEqual(z["estimated_ranges"],1)
    def test_windows_and_pauses(self):
        z=recommend(edl((15,24),(12,89),(33,171)))
        self.assertIn('local_density',z['reasons'])
        self.assertTrue(z["review"])
        self.assertEqual(peak([.1,.3,.5,10.1,10.2],10.3,10)['cpm'],24)
        self.assertIsNone(peak([.2],3,10))
    def test_short_or_extreme(self):
        self.assertEqual(1,recommend(edl((7,17)))["speed"])
        self.assertTrue(recommend(edl((90,99)))["review"])
    def test_pronunciation(self):
        self.assertEqual(spoken("APP·2027，15%！",{"APP":1,"2027":"二零二七","15%":"百分之十五"}),10)
        self.assertEqual(spoken("一二𠀀",{}),3)
        self.assertEqual(recommend(edl((35,'二十时打开APP')))["check_readings"],["APP"])
        a=edl((60,"10%"));a["ranges"][0]["reading"]="百分之十"
        self.assertEqual(recommend(a)["characters"],4)
    def test_no_invalid(self):
        for q in [{"fixed":5},{"min_speed":1.03},{"window":0},{"target":float('nan')},{"readings":{"APP":0}},{"speed":1.15}]:
            with self.assertRaises(ValueError):config(q)
        for e in [edl(),edl((0,60)),edl((12,"  。"))]:
            with self.assertRaises(ValueError):recommend(e)
        x=edl((8,15),(17,24));x["ranges"][-1]["output_start"]+=.1
        with self.assertRaises(ValueError):recommend(x)
    def test_post(self):
        c=[dict(s=0,e=30,t='{日}'*151),dict(s=31,e=59,t='月'*194)]
        z=measure(c,60,chapters=[dict(cue=1,name="上"),dict(cue=2,name="下")])
        self.assertEqual(z["cpm"],345)
        self.assertEqual(z["chapters"][0]["end"],31)
        self.assertTrue(z["in_band"])
        with self.assertRaises(ValueError):measure(c,60,chapters=[dict(cue=2,name="错")])
    def test_audio_and_video_share_rate(self):
        v=dict(r_frame_rate='30/1',avg_frame_rate='30/1',width=1080,height=1920,duration=100)
        a=dict(sample_rate='48000',duration=100)
        s=graph(edl((60,300)),v,a,1.15,1565)
        self.assertIn('*1.15*TB',s);self.assertIn('atempo=1.15,',s)
        self.assertIn('end_sample=2504000',s)
        self.assertNotIn('atempo=',graph(edl((60,300)),v,a,1,1800))
        with self.assertRaises(ValueError):graph(edl((60,300)),dict(v,avg_frame_rate="24/1"),a,1,1800)

class Stories(unittest.TestCase):
    def test_positive(self):
        b,c=sample();z=compile_story(b,c,13.5,True)
        self.assertEqual((z[0]["first"],z[-1]["last"]),(0,405))
        self.assertEqual(z[1]["at"],[.8,2.45,4.0])
    def reject(self,**fields):
        b,c=sample();b["scenes"][1].update(fields)
        with self.assertRaises(ValueError):compile_story(b,c,13.5,True)
    def test_no_graph(self):
        self.reject(recipe="Network")
        self.reject(recipe="host",mode="实拍",motif="moon")
        self.reject(before="星点",action="点亮",after="连线")
        self.reject(recipe="narrow",intent="expand",transfer="introduces",labels=["更多","加入"])
    def test_roles(self):
        self.reject(actors=["甲"," 甲 ","乙"])
        self.reject(transfer="keep")
        self.reject(intent="encounter")
        self.reject(mode="实拍")
        self.reject(silent="")
    def test_reverse(self):
        b,c=sample();c[5]["t"]="收窄社交圈";b["scenes"][1]["source"]="收窄社交圈"
        with self.assertRaisesRegex(ValueError,'方向相反'):compile_story(b,c,13.5,True)
    def test_anchors(self):
        self.reject(cues=[6,8]);self.reject(source="不存在")
        self.reject(beats=[5,6]);self.reject(beats=[6,8,7]);self.reject(beats=[6,7,9])
        self.reject(title='一定发财');self.reject(title="第七宫")
    def test_focus(self):
        b,c=sample();b["scenes"][0]["focus"][1]=["许愿","更有钱"]
        with self.assertRaises(ValueError):compile_story(b,c,13.5,True)
    def test_subtitle(self):
        b,c=sample()
        self.assertNotIn("{",srt(c));self.assertEqual(srt(c).count("-->"),9)
        for t in ["{错","}","{{两重}}","中\n文","处女座",""]:
            with self.assertRaises(ValueError):check_cues([dict(t=t,s=0,e=3)],3)
        c[1]['s']=.5
        with self.assertRaises(ValueError):check_cues(c,13.5)
    def test_ledger_replay(self):
        z=dict(source_range=[1,2],raw="星",corrected="新",status="confirmed",s=.1,e=.23,evidence="听过")
        self.assertEqual("看新月",replay("看星月",[z],2))
        for items in [[z,z],[dict(z,status="pending_human")],[dict(z,raw="月")],[dict(z,e=6)],[dict(z,evidence="")]]:
            with self.assertRaises(ValueError):replay("看星月",items,2)


class Programmes(unittest.TestCase):
    @staticmethod
    def fixture(label):
        rows=read(ROOT.parent/"examples/programmes.json")["cases"]
        q=next(v for v in rows if v["id"]==label)
        return q["board"],q["cues"]

    def rejection(self,label,scene,**replacement):
        b,c=self.fixture(label)
        b["scenes"][scene].update(replacement)
        with self.assertRaises(ValueError):compile_story(b,c,b["frames"]/30,True)

    def test_typed_boards(self):
        from topics import inspect
        for row in read(ROOT.parent/"examples/programmes.json")["cases"]:
            with self.subTest(clip=row["id"]):
                b,c=row["board"],row["cues"]
                shots=compile_story(b,c,b["frames"]/30,True)
                self.assertEqual(shots[-1]["last"],b["frames"])
                self.assertEqual(inspect(c)["suggested_kind"],b["kind"])

    def test_12_distinct_subjects(self):
        from topics import inspect,SIGNS
        for sign in SIGNS:
            b,c=self.fixture("single")
            c[0]["t"]=sign+"的三月运势"
            b["zodiac"]=sign
            b["scenes"][0].update(title=sign,source=c[0]["t"])
            compile_story(b,c,8,True)
            c.append(dict(s=8,e=9,t="摩羯座新月的许愿时段"))
            scan=inspect(c)
            self.assertEqual(scan["subject_candidate"],sign)
            self.assertEqual(scan["suggested_kind"],"monthly")
            self.assertEqual(scan["section_candidates"],[])
        self.rejection("single",0,title="白羊座")
        self.rejection("single",1,phase="full")

    def test_0_1_2_focus_lines(self):
        b,c=self.fixture("single")
        b["scenes"][0].update(beats=[],focus=[])
        compile_story(b,c,8,True)
        self.rejection("single",0,beats=[2])
        self.rejection("single",0,beats=[3,2])
        self.rejection("window",0,recipe="front",focus=[],beats=[])

    def test_first_event_and_motion(self):
        from topics import inspect
        def scan(t):return inspect([dict(s=0,e=4,t=t)])
        self.assertEqual(scan("土星在白羊座恢复顺行之前逆行期间")["suggested_kind"],"direct")
        self.assertEqual(scan("水星从射手座进入摩羯座")["event_sign_candidate"],"摩羯座")
        self.assertIsNone(scan("水星恢复顺行接下来看金牛座")["event_sign_candidate"])
        self.rejection("ingress",0,event_sign="白羊座")
        self.rejection("two-signs",0,title="土星在白羊座逆行")
        self.rejection("retrograde",0,event="direct")
        self.rejection("retrograde",0,planet="水星")
        self.rejection("retrograde",0,deck="11月10日")
        self.rejection("aspect",0,other_planet="木星")
        self.rejection("eclipse",0,title="月食")
        self.rejection("eclipse",0,other_planet="火星")

    def test_event_scope_does_not_rename_sections(self):
        from topics import inspect
        b,c=self.fixture("two-signs")
        info=inspect(c)
        self.assertEqual(info["event_sign_candidate"],"白羊座")
        self.assertEqual([q["sign"] for q in info["section_candidates"]],b["signs"])
        self.rejection("two-signs",1,sign="白羊座")
        self.rejection("two-signs",1,deck="双子座")
        self.rejection("two-signs",0,event_sign="金牛座",evidence=[1,6])
        b["all_signs"]=True
        with self.assertRaises(ValueError):compile_story(b,c,12,True)

    def test_nonstandard_order_and_all_signs(self):
        from topics import SIGNS,check_topic
        custom=SIGNS[4:]+SIGNS[:4]
        cues=[dict(s=i,e=i+.8,t="接下来是"+s) for i,s in enumerate(custom)]
        b=dict(kind="monthly",signs=custom,all_signs=True,sections=[dict(sign=s,cue=i+1) for i,s in enumerate(custom)])
        self.assertEqual("monthly",check_topic(b,cues))
        with self.assertRaises(ValueError):check_topic(dict(b,sections=[]),cues)
        with self.assertRaises(ValueError):check_topic(dict(b,signs=SIGNS),cues)
        with self.assertRaises(ValueError):check_topic(dict(b,signs=custom[:-1]+[custom[0]]),cues)
        b["sections"][1]["cue"]=1
        with self.assertRaises(ValueError):check_topic(b,cues)

    def test_window_phase_and_order(self):
        self.rejection("window",1,phase="full")
        self.rejection("window",1,duration_label="24小时")
        self.rejection("window",1,beats=[2,3])
        self.rejection("window",1,dates=[["12月11日","08:52"],["12月9日","08:52"]])
        self.rejection("window",1,dates=[["12月9日","20:52"],["12月11日","20:52"]])
        self.rejection("window",1,dates=[["12月9日","08:52"],["12月11日","08:62"]])
        self.rejection("window",1,dates=[["2月9日","08:52"],["2月11日","08:52"]])

    def test_midnight_and_year_rollover(self):
        b,c=self.fixture("window")
        c[2]["t"]="12月31日下午3点05分";c[3]["t"]="到1月2日15:05"
        b["scenes"][1]["dates"]=[["12月31日","15:05"],["1月2日","15:05"]]
        compile_story(b,c,16,True)
        c[3]["t"]="到1月1日15:05"
        b["scenes"][1]["dates"][1][0]="1月1日"
        with self.assertRaisesRegex(ValueError,"时长不一致"):compile_story(b,c,16,True)
        b["scenes"][1]["dates"]=[["2月29日","09:15"],["3月2日","09:15"]]
        c[2]["t"]="2月29日上午9点15分";c[3]["t"]="到3月2日上午9点15分"
        with self.assertRaises(ValueError):compile_story(b,c,16,True)
        b["year"]=2028
        compile_story(b,c,16,True)

    def test_steps_reference_and_concrete_action(self):
        self.rejection("window",2,step_quotes=["随身携带","写下3到5个愿望"])
        self.rejection("window",2,steps=["写下来"])
        self.rejection("window",2,steps=["100%成功","带走"])
        self.rejection("window",3,labels=["太阳星座","上升星座"])
        self.rejection("window",3,labels=["上升星座","月亮星座"])
        self.rejection("full",1,recipe="wish-steps",steps=["写愿望"])
        b,c=self.fixture("full")
        c[1]["t"]="手机里有很多照片";c[2]["t"]="清理一下相册"
        b["scenes"][1]["source"]=c[1]["t"]
        with self.assertRaisesRegex(ValueError,"纸质资料"):compile_story(b,c,6,True)

    def test_role_labels_and_chapter_limits(self):
        b,c=self.fixture("full")
        b["event"]["phase"]="new"
        with self.assertRaises(ValueError):compile_story(b,c,6,True)
        c=[dict(s=0,e=1,t="测试")]
        with self.assertRaises(ValueError):measure(c,1,chapters=[dict(name="引",cue=1),dict(name="空",cue=2)])

class MonthlyOverview(unittest.TestCase):
    def setUp(self):
        self.c=[dict(s=i*3.,e=i*3+2.9,t=t) for i,t in enumerate(
            ["白羊座上旬新月带来机会","到了中旬火星逆行","下旬水星和太阳先后进入社交领域"])]
        def host(n,deck,**kw):
            return dict(id="run"+str(n),cues=[n,n],recipe="host",mode="实拍",title="本月重点",
                        source=self.c[n-1]["t"],deck=deck,**kw)
        self.b=dict(schema="xingtu-story/2",kind="monthly",zodiac="白羊座",overview=[1,3],scenes=[
            host(1,"上旬 · 新月",motif="moon",phase="new"),
            host(2,"中旬 · 火星逆行",motif="planet",planet="火星",variant="retrograde",beats=[2]),
            host(3,"下旬 · 水星与太阳",motif="planet",planet="水星",other_planet="太阳",variant="sequence",beats=[3])])

    def compile(self):
        return compile_story(self.b,self.c,9.,True)

    def scenario(self):
        self.b["scenes"][1].update(mode="演示",recipe="tempo",before="任务挤在一起",
            action="把工作分开",after="留出了空档",silent="哪天有空？",labels=["安排","核对"])

    def test_auto_and_explicit(self):
        self.assertTrue(all(z["monthly_overview"] for z in self.compile()))
        del self.b["overview"]
        self.assertTrue(all(z["monthly_overview"] for z in self.compile()))

    def test_no_cutaway(self):
        self.scenario()
        with self.assertRaisesRegex(ValueError,"真人全屏"):self.compile()
        del self.b["overview"]
        with self.assertRaisesRegex(ValueError,"真人全屏"):self.compile()

    def test_partial_group(self):
        self.b["overview"]=[1,2]
        with self.assertRaisesRegex(ValueError,"只标其中"):self.compile()

    def test_body_examples_can_still_cut(self):
        del self.b["overview"]
        self.b["chapters"]=[dict(cue=1),dict(cue=2)]
        self.scenario()
        self.assertEqual(self.compile()[1]["mode"],"演示")

    def test_motions_follow_speech(self):
        for i,wrong in [(1,dict(variant="direct")),(2,dict(planet="太阳",other_planet="水星")),
                        (2,dict(other_planet="金星")),(2,dict(beats=[]))]:
            with self.subTest(wrong=wrong):
                original=self.b["scenes"][i]
                self.b["scenes"][i]=dict(original,**wrong)
                with self.assertRaises(ValueError):self.compile()
                self.b["scenes"][i]=original

class Presenter(unittest.TestCase):
    def setUp(self):
        self.board=dict(credit="陈安逸",frames=500,headroom=516)
        self.live=[dict(first=0,mode="实拍"),dict(first=85,mode="实拍"),dict(first=181,mode="演示")]

    def test_original_plate(self):
        for kind in ["monthly","new-moon","ingress","aspect"]:
            p=presenter_card(dict(self.board,kind=kind),[],self.live)
            self.assertEqual(p["lines"],["陈安逸","星图深处研究院","中美双硕","大学老师"])
            self.assertEqual(p["times"],[24,33,117,126])
            self.assertEqual(p["box"],[98,559,236,342])
            self.assertEqual(sha(p["file"]),CHEN_CARD_SHA256)
            self.assertEqual(p,presenter_card(dict(self.board,presenter_card="chen-anyi"),[],self.live))

    def test_missing_or_changed_plate(self):
        with patch("binding.sha",return_value="other"),self.assertRaisesRegex(ValueError,"原图"):
            presenter_card(self.board,[],self.live)
        with patch("binding.ROOT",ROOT/"missing"/"scripts"),self.assertRaisesRegex(ValueError,"原图"):
            presenter_card(self.board,[],self.live)
        for profile in ("",None,"name-only"):
            with self.assertRaises(ValueError):
                presenter_card(dict(self.board,presenter_card=profile),[],self.live)

    def test_no_wrong_person(self):
        other=dict(self.board,credit="李老师")
        self.assertIsNone(presenter_card(other,[],self.live))
        with self.assertRaises(ValueError):
            presenter_card(dict(other,presenter_card="chen-anyi"),[],self.live)
        with self.assertRaises(ValueError):
            presenter_card(dict(other,credit=""),[dict(s=.1,t="我是"),dict(s=.5,t="{陈安逸}")],self.live)

    def test_no_clipping(self):
        with self.assertRaises(ValueError):
            presenter_card(dict(self.board,frames=125),[],self.live)
        with self.assertRaises(ValueError):
            presenter_card(self.board,[],self.live[:1]+[dict(first=133,mode="演示")])
        self.assertEqual(presenter_card(dict(self.board,headroom=600),[],self.live)["box"][1],643)

class Storage(unittest.TestCase):
    def test_cache_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);keys=key("a")
            self.assertEqual(state(path,keys,["unit"]),"pending")
            (path/"unit").write_text("abc")
            self.assertEqual(state(path,keys,["unit"]),"conflict")
            save(path/"record.json",dict(key=keys,outputs={"unit":sha(path/"unit")}))
            self.assertEqual(state(path,keys,["unit"]),"cache_hit")
            self.assertEqual(state(path,key("b"),["unit"]),"conflict")
            (path/"unit").write_text("cba")
            self.assertEqual(state(path,keys,["unit"]),"conflict")
    def test_links(self):
        root=ROOT.parent
        for p in [*root.glob("*.md"), *(root/"references").glob("*.md"), *(root/"paradigms").glob("*.md")]:
            for x in re.findall(r'\]\(([^ )#]+)',p.read_text(encoding="utf-8")):
                if "://" not in x:self.assertTrue((p.parent/x).is_file(),(p.name,x))
    def test_original_asset_dimensions(self):
        for n in ("aries","portraits","stories"):
            with (ROOT.parent/"assets"/(n+".png")).open("rb") as f:data=f.read(24)
            w,h=(int.from_bytes(data[a:a+4],"big") for a in (16,20))
            self.assertEqual(w*2,h*(4 if n=='aries' else 3))

if __name__=="__main__":unittest.main(verbosity=2)
