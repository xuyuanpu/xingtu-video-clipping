"""Bootstrap the skill in place, or run a local-only readiness check."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".venv"
PY = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
ENV_VARS = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
deadline = time.monotonic() + 3600


def run(*args, capture=False):
    p = subprocess.run([str(a) for a in args], cwd=ROOT, env=ENV_VARS,
                       check=True, text=True, encoding="utf-8", errors="replace",
                       stdout=subprocess.PIPE if capture else None,
                       timeout=max(1, deadline-time.monotonic()))
    return p.stdout


def system():
    missing = [x for x in ("ffmpeg","ffprobe","node","npm") if not shutil.which(x)]
    if missing:
        raise SystemExit("请先安装并加入 PATH，缺少 " + ", ".join(missing) + "。见 README.md")
    version = run("node","-v",capture=True).strip()
    if int(version[1:].split(".")[0]) < 20:
        raise SystemExit("请先安装 Node.js 20 或更新版本")
    encoders = run("ffmpeg","-hide_banner","-encoders",capture=True)
    for item in ["libx264", "qtrle", "aac"]:
        if item not in encoders:
            raise SystemExit("FFmpeg 缺编码器 " + item)
    print("Node",version,run("ffprobe","-version",capture=True).splitlines()[0],flush=True)


def install(core):
    uv = shutil.which("uv")
    if not PY.is_file():
        if ENV.exists():
            raise SystemExit(".venv 已存在但缺少解释器。请保留旧目录，在新副本安装。")
        if uv:
            run(uv, "venv", "--python", "3.11", ENV)
        elif sys.version_info[:2] in ((3,11), (3,12)):
            run(sys.executable, "-m", "venv", ENV)
        else:
            raise SystemExit("请用 Python 3.11 或 3.12 运行，或先安装 uv")
    run(PY, "-c", "import sys; assert sys.version_info[:2] in [(3,11),(3,12)], 'Python 3.11 / 3.12 required'")
    req = "requirements.txt" if core else "requirements-asr.txt"
    if uv:
        run(uv,"pip","install","--python",PY,"-r",req)
    else:
        run(PY,"-m","ensurepip","--upgrade")
        run(PY,"-m","pip","install","-r",req)
    run(shutil.which("npm"),"ci","--ignore-scripts","--no-audit","--no-fund","--include=optional")
    if not core:
        run(PY,"-B","scripts/models_local.py","--download")


def check(core):
    if not PY.is_file():
        raise SystemExit("未找到技能专用环境，请执行 scripts/setup.py")
    run(PY,"-B","-c","import numpy, scipy.signal, PIL.ImageFont, zoneinfo; zoneinfo.ZoneInfo('Asia/Shanghai')")
    run(PY,"-B","scripts/story.py","examples/board.json","--kit")
    run(PY,"-B","scripts/test_skill.py")
    run("node","scripts/reel.cjs","plan",ROOT/"workspace"/"diagnostic")
    run(PY,"-B","scripts/check_assets.py")
    if not core:
        run(PY,"-B","scripts/models_local.py")
        run(PY,"-B","-c","from faster_whisper import WhisperModel; from funasr import AutoModel; import torch, torchaudio, soundfile")
    print("通过基础环境检查" if core else "通过剪辑环境与四组模型检查")
    print("制作时使用", PY)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="仅检查，不安装或下载")
    ap.add_argument("--core", action="store_true", help="仅安装或检查非语音识别部分")
    a=ap.parse_args()
    try:
        system()
        if not a.check:
            install(a.core)
        check(a.core)
    except (OSError,subprocess.SubprocessError) as exc:
        raise SystemExit(f"未完成，修复以上报错后可重复执行。{exc}")
