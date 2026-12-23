"""Check the portable fallback separately from the user's local fonts."""
from pathlib import Path
import json
import os
import subprocess
from PIL import Image, ImageFont
from fonts_local import ROOT, defaults, subtitle
from video_pipeline_cache import sha256

for name, expected in json.loads((ROOT/"assets/checksums.json").read_text(encoding="utf-8")).items():
    file = ROOT/"assets"/name
    if sha256(file) != expected:
        raise SystemExit(f"素材校验失败 {name}")
    with Image.open(file) as image:
        image.verify()
font, index = subtitle()
ImageFont.truetype(str(font), 88, index=index)
fonts = defaults()
subprocess.run(["node", "-e", """
const {GlobalFonts,createCanvas}=require(process.env.CANVAS_LIB||'@napi-rs/canvas')
const ctx=createCanvas(480,144).getContext('2d')
for (const [name, file] of Object.entries(JSON.parse(process.argv[1]))) {
  if (!GlobalFonts.registerFromPath(file,name)) throw Error('字体加载失败 '+file)
  ctx.font='88px "'+name+'"'
  if (!(ctx.measureText('星图口播').width>250)) throw Error('字体测量失败 '+name)
}
""",json.dumps(fonts)], cwd=ROOT, check=True, timeout=30)
print("素材及中文字体检查通过",list(fonts))
