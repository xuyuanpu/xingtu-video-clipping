"""Small deterministic chamber score. Synthesis and dialogue ducking stay local."""
from __future__ import annotations
import sys, math, re, json, subprocess as sp
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
from master import read,save,need

FS=48000
TAU=2*math.pi
# Voicings share a few notes at the seam, but the pulse and orchestration change.
CHORDS=[(38,53,57,60,64,69),(34,53,57,62,65,69),(41,52,57,60,65,67),
        (36,52,55,60,62,67),(43,53,58,62,65,69),(33,52,55,60,64,69)]
SCORES={
 "dawn":(79,[2,3,0,1,4,3,2,3],"felt"),
 "coins":(89,[1,2,4,3,0,3,2,2],"harp"),
 "work":(94,[0,5,1,3,0,2,4,3],"pluck"),
 "duet":(70,[1,2,5,0,4,3,2,2],"glass"),
 "home":(82,[2,3,0,1,4,3,2,2],"felt")}
def level(x):
    return 20*math.log10(1e-9+np.sqrt(np.mean(x*x,dtype='float64')))
def gain(db):return 10**(db/20)
def raw_audio(path):
    raw=sp.check_output(["ffmpeg","-v","error","-nostdin","-i",str(path),"-map","0:a:0","-ar",str(FS),"-ac","2","-f","f32le","-"],timeout=125)
    return np.frombuffer(raw,dtype="<f4").reshape((-1,2))

def voice(note,length,kind,phase=0):
    t=np.arange(round(FS*length),dtype="float32")/FS
    f=440*2**((note-69)/12)
    if kind=="felt":parts=[(1,1),(2.003,.37),(3.005,.17),(4.012,.04),(.998,.31)];attack=.008;decay=.84
    elif kind=="bass":parts=[(1,1),(2,.63),(3,.25),(4,.09)];attack=.017;decay=.54
    elif kind=="wood":parts=[(1,1),(2.01,.26),(3.95,.46),(5.98,.09)];attack=.005;decay=.28
    elif kind=="pluck":parts=[(1,1),(2,.47),(3.015,.24),(4.05,.16),(5.02,.13)];attack=.004;decay=.39
    elif kind=="harp":parts=[(1,1),(.999,.15),(2.001,.32),(3.006,.18),(4.019,.11),(5.015,.07)];attack=.005;decay=.94
    elif kind=="glass":parts=[(1,.9),(.998,.25),(2.021,.19),(3.98,.23),(5.38,.094)];attack=.01;decay=.68
    elif kind=="pad":parts=[(.997,.6),(1.003,.43),(2.008,.16),(3,.068)];attack=.46;decay=3.4
    else:raise ValueError(kind)
    y=np.zeros(len(t),np.float32)
    for mult,amp in parts:
        y+=amp*np.sin(TAU*f*mult*t+phase)*np.exp(-t*max(1,mult*.74)/decay)
    return y*np.minimum(1,t/attack)*np.clip((length-t)/min(.32 if kind=="pad" else .08,length*.25),0,1)

def place(bus,t,pcm,vol,pan=0):
    i=round(t*FS);m=min(len(bus)-i,len(pcm))
    if i<0 or m<1:return
    for j,s in enumerate([-1,1]):bus[i:i+m,j]+=pcm[:m]*vol*math.sqrt((1+s*pan)/2)

def paper(rng,d,center=1400):
    t=np.arange(int(FS*d),dtype='float32')/FS
    a=sosfilt(butter(2,[center*.43,center*1.34],"bandpass",fs=FS,output="sos"),rng.standard_normal(len(t)))
    return np.asarray(a*np.sin(t*math.pi/d)**2,dtype=np.float32)

def assemble(o,n):
    rng=np.random.default_rng(70041)
    bus=np.zeros((n,2),dtype=np.float32);report=[]
    for i,ch in enumerate(o["chapters"]):
        name=ch["score"]
        if name=="silence":continue
        bpm,prog,kind=SCORES[name];beat=60/bpm
        a=ch["start"];b=o["chapters"][i+1]["start"] if i+1<len(o["chapters"]) else n/FS
        span=b-a;part=np.zeros((round(FS*min(n/FS-a,span+.78)),2),dtype=np.float32)
        def note(t,key,length,tone,vol,pan=0):
            if t<span-.18:place(part,t,voice(key,length,tone,rng.random()*.07),vol,pan)
        for j in range(math.ceil(span/beat/4)):
            start=j*beat*4
            chord=CHORDS[prog[j%len(prog)]]
            if name=="home" and span-start<3.6:chord=CHORDS[2]
            bass=chord[0]
            note(start,bass,1.9,"bass",.39)
            if name in ("work","coins"):note(start+2.54*beat,bass+12,.68,"bass",.21)
            for k in (1,2,3):
                note(start+.019*k,chord[k],4.8*beat,"pad",.155 if name in ("dawn","duet","home") else .092,(k-2)*.5)
            for k in [1,3]:note(start+.029*(k-1),chord[k],2.3,"felt",.17,.35*(2-k))
            if j%2==0 and name in ("coins","dawn","home"):
                for h,note_index in enumerate([1,2,3,4]):
                    note(start+beat*(.03+.115*h),chord[note_index]+12,.96,"harp",.061,-.48+h*.26)
            # Four small variations keep the melodic contour from repeating every bar.
            phrase=([(.02,4),(1.45,3),(2.5,2),(3.43,4)],
                    [(.43,3),(1.5,2),(2.04,4)],[(.03,5),(.96,4),(2.38,3)],
                    [(.46,2),(1.94,4),(2.54,3),(3.47,2)])[j%4]
            if name=="work":phrase=[(.12,2),(.78,4),(1.58,3),(2.13,1),(3.25,2)]
            if name=="duet":phrase=[(.32,4),(1.7,3),(2.47,2)]
            if name=="home" and span-start<3.6:phrase=[(.06,2),(.57,3),(1.09,4)]
            for m,(u,k) in enumerate(phrase):
                pan=(-.33 if m%2 else .31)
                note(start+beat*u,chord[k],1.82,kind,(.18 if m else .24)*rng.uniform(.85,1.08),pan)
                if name=="duet":note(start+beat*(u+.44),chord[k-1],1.33,"felt",.127,-pan)
            if name=="work":
                for jx in range(8):
                    beatat=start+beat*(jx/2+(.038 if jx%2 else 0))
                    place(part,beatat,paper(rng,.073,3400),.046 if jx%2 else .028,-.28)
                for u in (1,3):place(part,start+u*beat,paper(rng,.128,850),.106,.27)
        # Sparse stereo early reflections. Each chapter receives its own tail.
        for time,amp in [(.082,.098),(.171,.079),(.288,.061),(.424,.049)]:
            d=round(time*FS)
            if d<len(part):part[d:]+=part[:-d,::-1]*amp
        t=np.arange(len(part),dtype='float32')/FS
        shape=np.clip(t/.14,0,1)*np.clip((len(part)/FS-t)/min(1.69,span*.42),0,1)
        part*=shape[:,None]*gain(-29-level(part))
        ix=round(a*FS);k=min(n-ix,len(part))
        bus[ix:ix+k]+=part[:k]
        report.append(dict(chapter=ch["name"],start=a,end=b,instrument=kind,bpm=bpm))
    # Soft cues occur only when a prop changes state. No recurring stinger on every cut.
    effects=[]
    for ev in o["events"]:
        z=ev["recipe"];marks=[ev["start"]+v for v in ev["at"]]
        def fx(t,kind):
            if kind=="paper":y=paper(rng,.27,1700)
            elif kind=="pencil":y=paper(rng,.132,3100)
            else:y=voice(81 if kind=="coin" else 74,.51,"glass" if kind=="coin" else "wood")
            place(bus,t,y,gain((-33 if kind=="coin" else -37)-level(y)),.16 if kind=="coin" else -.21)
            effects.append(dict(second=round(t,3),kind=kind))
        if z in ("intro","introduce","handover","save","assist","join","wish-steps","clear-space"):fx(marks[0],"paper")
        if z=="spend":
            for t in marks:fx(t+.17,"coin")
        if z in ("tempo","proofread"):fx(marks[0]+.36,"pencil")
        if z=="meet":fx(marks[1],"wood")
        if z=="moon-window":fx(marks[1],"coin")
    return bus,report,effects

def final_mix(voice,bg,n,db):
    # 20 ms detector, ~100 ms anticipation with slower smoothed return.
    mx=FS//50;z=np.pad(voice.mean(axis=1),(0,(-n)%mx)).reshape((-1,mx))
    dbs=10*np.log10(1e-10+np.mean(z*z,axis=1))
    act=gaussian_filter1d(np.clip((maximum_filter1d(dbs,11)+39)/17,0,1),5.1)
    env=np.interp(np.arange(n,dtype="float32")/mx,np.arange(len(act)),act)
    if np.max(abs(bg))>1e-7:
        bg*=gain(level(voice)-db-level(bg))
        bg*=np.asarray(10**((1-env)*.33),np.float32)[:,None]
        bg*=gain(min(0,level(voice)-db+1-level(bg)))
    return np.ascontiguousarray(voice+bg,np.float32)

def normalize(pcm,d):
    args=["ffmpeg","-n","-v","info","-nostdin","-ar","48000","-ac","2","-f","f32le","-i","-"]
    opt="loudnorm=I=-16:LRA=9:TP=-2.3:print_format=json"
    def call(af,fmt):
        f=sp.run(args+["-af",af]+fmt,input=memoryview(pcm).cast("B"),stdout=sp.DEVNULL,stderr=sp.PIPE,timeout=280)
        log=f.stderr.decode("utf-8","replace")
        need(f.returncode==0,log[-380:])
        return json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}',log)[-1])
    before=call(opt,["-f","null","-"])
    second=opt+":linear=true"+''.join(":measured_"+a+"="+before[b] for a,b in
         [("I","input_i"),("TP","input_tp"),("LRA","input_lra"),("thresh","input_thresh")])+":offset="+before["target_offset"]
    after=call(second+f",aresample=48000,apad,atrim=end_sample={len(pcm)},asetpts=N/SR/TB",
        ["-c:a","aac","-b:a","256k","-ar","48000","-movflags","+faststart",str(d/"audio.m4a")])
    return dict(first=before,second=after)

def run(o,d):
    n=o["frames"]*1600;audio=raw_audio(o["master"])
    need(abs(len(audio)-n)<2400,"音轨时长不匹配")
    mode=o["sound"]["mode"]
    need(mode in ("score","voice"),"未登记的音频模式")
    if mode=="voice":
        sp.run(["ffmpeg","-v","error","-n","-i",o["master"],"-map","0:a:0","-c:a","copy",str(d/"audio.m4a")],check=True,timeout=65)
        save(d/"score.json",dict(mode=mode))
        return
    v=np.pad(audio[:n],((0,max(0,n-len(audio))),(0,0)))
    bg,chapters,fx=assemble(o,n)
    db=o["sound"].get("below_voice_db",15.6)
    need(10<=db<=36 and level(v)>-50,"人声电平或音乐差值异常")
    mix=final_mix(v,bg,n,db)
    report=normalize(mix,d)
    save(d/"score.json",dict(mode=mode,chapters=chapters,effects=fx,voice_rms_db=round(level(v),2),bed_rms_db=round(level(bg),2),
        relative_db=round(level(v)-level(bg),2),normalization=report,source="local procedural synthesis"))
    print("music",len(chapters),"cues",len(fx),"bed delta",round(level(v)-level(bg),2),"LUFS",report["second"]["output_i"])
if __name__=="__main__":run(read(sys.argv[1]),Path(sys.argv[2]))
