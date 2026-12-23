"""Prepare an isolated Remotion project, without importing an old episode."""
from __future__ import annotations
import argparse
import shutil
from pathlib import Path
from master import ROOT, sha, key, probe, save, read, need
from fonts_local import defaults
from story import check_cues, srt

def prepare(args):
    work = args.work.resolve()
    template = ROOT.parent / "templates/astro-stage"
    config = read(args.show)
    cues = read(args.cues)
    v, a = probe(args.clean)
    need((v["width"], v["height"], v["avg_frame_rate"]) == (1080,1920,"30/1"), "请用 1080×1920 30fps 母版")
    config["frames"] = int(v["nb_frames"])
    seconds = config["frames"] / 30
    need(abs(seconds-float(a["duration"])) < .055, "音画时长不符")
    check_cues(cues, seconds)
    files = {"talk_cut.mp4":args.clean}
    fonts = defaults()
    for weight, face in [(500,"Medium"),(700,"Bold"),(900,"Heavy")]:
        files[f"fonts/{weight}.ttf"] = Path(fonts["XT "+face])
    last = 0
    need(config["title"] and 1 <= len(config["sections"]) <= 12, "核对标题及章节数")
    for n, z in enumerate(config["sections"]):
        need(last <= z["start"] < z["outro"] < z["end"] <= seconds+.001, "章节顺序或收尾错误")
        last = z["end"]
        need(all(isinstance(z[k],str) for k in ("label","title","summary","do","avoid","art")), "核对章节字段")
        need(1 <= len(z["label"]) <= 2, "进度标识限一至两个字")
        if z["art"]:
            img = args.show.parent / z["art"]
            need(img.suffix.lower() in (".png",".webp",".jpg",".jpeg"), "请用本期本地图片")
            z["art"] = f"scene-{n}{img.suffix.lower()}"
            files[z["art"]] = img
    need(config["presenter"] in ("","chen-anyi"), "介绍贴片与讲者不符")
    if config["presenter"]:
        first = config["sections"][0]
        need(first["outro"]-first["start"] >= 6.1, "为完整 TeacherCard 留 6.1 秒")
    source = {p.relative_to(template).as_posix():sha(p) for p in template.rglob("*")
              if p.is_file() and "node_modules" not in p.parts}
    digest = key([source,sha(__file__),config,cues,{k:sha(v) for k,v in files.items()}])
    print(digest, "conflict" if work.exists() else "pending", work, flush=True)
    if args.action == "plan":
        return
    need(not work.exists(), "请保留已编辑工程，另选 --work")
    shutil.copytree(template, work, ignore=shutil.ignore_patterns("node_modules"))
    for name, src in files.items():
        dest = work/"public"/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src,dest)
    save(work/"src/show.json",config)
    save(work/"src/cues.json",cues)
    (work/"out").mkdir()
    (work/"out/film.srt").write_text(srt(cues), encoding="utf-8")
    save(work/"inputs.json",dict(key=digest,master=sha(args.clean),cues=sha(args.cues)))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("plan","init"))
    for opt in ("show","clean","cues","work"):
        ap.add_argument("--"+opt,type=Path,required=True)
    prepare(ap.parse_args())
