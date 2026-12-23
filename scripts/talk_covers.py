"""Generate three talk-cover layouts from selected frames of a 30 fps master."""
from __future__ import annotations
import argparse
import io
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from fonts_local import defaults
from master import ROOT, need, key, read, save, sha, probe, output
from sanctuary import state

CANVAS = (1080, 1440)
GOLD = (239, 190, 72)
PALE_GOLD = (255, 225, 154)
WHITE = (249, 245, 234)
RED = (239, 68, 57)
BLACK = (5, 4, 3)

FONT_PATH = defaults()["XT Heavy"]

def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, size)


def face_aware_crop(image: Image.Image, face: tuple[int, int, int, int] | None, ratio: float = 0.75) -> Image.Image:
    w, h = image.size
    crop_w = min(w, int(h * ratio))
    crop_h = int(crop_w / ratio)
    if crop_h > h:
        crop_h = h
        crop_w = int(crop_h * ratio)
    if face:
        x, y, fw, fh = face
        center_x = x + fw / 2
        top = y - fh * 2.1
    else:
        center_x = w * 0.5
        top = h * 0.09
    left = min(max(0, center_x - crop_w / 2), w - crop_w)
    top = min(max(0, top), h - crop_h)
    return image.crop((int(left), int(top), int(left + crop_w), int(top + crop_h)))


def rounded_photo(image: Image.Image, face, size: tuple[int, int], radius: int = 42) -> Image.Image:
    cropped = face_aware_crop(image, face)
    fitted = ImageOps.fit(cropped, size, method=Image.Resampling.LANCZOS, centering=(0.5, 0.38)).convert("RGBA")
    fitted = ImageEnhance.Contrast(fitted).enhance(1.04)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    fitted.putalpha(mask)
    return fitted


def background(path: Path) -> Image.Image:
    image = Image.open(path).convert("RGB")
    image = ImageOps.fit(image, CANVAS, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    return image.convert("RGBA")


def draw_brand(draw: ImageDraw.ImageDraw, brand: str) -> None:
    if not brand:
        return
    draw.text((74, 74), brand, font=font(38), fill=(236, 211, 153), stroke_width=2, stroke_fill=(30, 20, 10))
    draw.line((74, 130, 326, 130), fill=GOLD, width=3)


def draw_centered_line(draw: ImageDraw.ImageDraw, text: str, y: int, size: int, fill=GOLD, max_width: int = 940, stroke: int = 7) -> int:
    while size > 54:
        f = font(size)
        box = draw.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if box[2] - box[0] <= max_width:
            break
        size -= 4
    box = draw.textbbox((0, 0), text, font=f, stroke_width=stroke)
    need(box[2]-box[0]<=max_width, "封面标题过宽")
    x = (CANVAS[0] - (box[2] - box[0])) // 2
    draw.text((x + 6, y + 8), text, font=f, fill=(0, 0, 0, 180), stroke_width=stroke + 2, stroke_fill=(0, 0, 0, 210))
    draw.text((x, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(50, 26, 4))
    return y + (box[3] - box[1]) + 12


def draw_subtitle(draw: ImageDraw.ImageDraw, text: str, y: int, fill=WHITE, max_width=930) -> None:
    size = 56
    while size > 38:
        f = font(size)
        box = draw.textbbox((0, 0), text, font=f, stroke_width=4)
        if box[2] - box[0] <= max_width:
            break
        size -= 2
    box = draw.textbbox((0, 0), text, font=f, stroke_width=4)
    x = (CANVAS[0] - (box[2] - box[0])) // 2
    draw.rounded_rectangle((x - 24, y - 10, x + box[2] - box[0] + 24, y + box[3] - box[1] + 18), radius=18, fill=(0, 0, 0, 168), outline=(176, 120, 28, 190), width=2)
    draw.text((x, y), text, font=f, fill=fill, stroke_width=4, stroke_fill=BLACK)


def add_vignette(canvas: Image.Image, strength: int = 155) -> None:
    w, h = CANVAS
    yy, xx = np.ogrid[:h, :w]
    cx, cy = w / 2, h / 2
    d = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2)
    alpha = np.clip((d - 0.38) / 0.72, 0, 1) * strength
    overlay = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    overlay.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    canvas.alpha_composite(overlay)


def render_v1(bg: Image.Image, frame: Image.Image, face, spec: dict) -> Image.Image:
    canvas = bg.copy()
    canvas.alpha_composite(Image.new("RGBA", CANVAS, (0, 0, 0, 35)))
    photo = rounded_photo(frame, face, (850, 1000), 48)
    shadow = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((105, 198, 975, 1228), radius=58, fill=(0, 0, 0, 185))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    canvas.alpha_composite(shadow)
    canvas.alpha_composite(photo, (115, 210))
    add_vignette(canvas, 115)
    draw = ImageDraw.Draw(canvas)
    draw_brand(draw, spec.get("brand", ""))
    y = 150
    for line in spec["title"]:
        y = draw_centered_line(draw, line, y, 128, GOLD, max_width=940)
    draw_subtitle(draw, spec["subtitle"], 1288)
    return canvas.convert("RGB")


def render_v2(bg: Image.Image, frame: Image.Image, face, spec: dict) -> Image.Image:
    canvas = bg.copy()
    photo = rounded_photo(frame, face, (570, 820), 48)
    shadow = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((245, 270, 835, 1120), radius=56, fill=(0, 0, 0, 190))
    shadow = shadow.filter(ImageFilter.GaussianBlur(20))
    canvas.alpha_composite(shadow)
    canvas.alpha_composite(photo, (255, 285))
    add_vignette(canvas, 100)
    draw = ImageDraw.Draw(canvas)
    draw_brand(draw, spec.get("brand", ""))
    positions = [(62, 188), (780, 188), (60, 730), (800, 730)]
    for char, (x, y) in zip(spec["giant"], positions):
        f = font(196)
        draw.text((x + 7, y + 9), char, font=f, fill=(0, 0, 0), stroke_width=12, stroke_fill=(0, 0, 0))
        draw.text((x, y), char, font=f, fill=GOLD, stroke_width=7, stroke_fill=(67, 34, 5))
    title_y = 1120
    for line in spec["title"]:
        title_y = draw_centered_line(draw, line, title_y, 100, PALE_GOLD, max_width=930, stroke=6)
    draw_subtitle(draw, spec["subtitle"], 1320)
    return canvas.convert("RGB")


def render_v3(bg: Image.Image, frame: Image.Image, face, spec: dict) -> Image.Image:
    canvas = bg.copy()
    photo = rounded_photo(frame, face, (600, 980), 44)
    canvas.alpha_composite(photo, (420, 245))
    gradient = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gradient)
    for x in range(0, 720):
        alpha = int(230 * (1 - x / 720) ** 1.7)
        gd.line((x, 0, x, 1440), fill=(0, 0, 0, alpha))
    canvas.alpha_composite(gradient)
    add_vignette(canvas, 125)
    draw = ImageDraw.Draw(canvas)
    draw_brand(draw, spec.get("brand", ""))
    y = 290
    for idx, line in enumerate(spec["title"]):
        size = 106 if idx == 0 else 132
        color = WHITE if idx == 0 else GOLD
        f = font(size)
        while draw.textbbox((0, 0), line, font=f, stroke_width=7)[2] > 570 and size > 58:
            size -= 4
            f = font(size)
        draw.text((74 + 7, y + 9), line, font=f, fill=(0, 0, 0), stroke_width=10, stroke_fill=(0, 0, 0))
        draw.text((74, y), line, font=f, fill=color, stroke_width=7, stroke_fill=(50, 25, 3))
        y += draw.textbbox((0, 0), line, font=f, stroke_width=7)[3] + 34
    accent_y = 1085
    draw.rounded_rectangle((66, accent_y, 670, accent_y + 160), radius=24, fill=(13, 7, 4, 222), outline=RED, width=4)
    f = font(54)
    text = spec["subtitle"]
    while draw.textbbox((0, 0), text, font=f, stroke_width=4)[2] > 550 and f.size > 38:
        f = font(f.size - 2)
    draw.text((92, accent_y + 45), text, font=f, fill=PALE_GOLD, stroke_width=4, stroke_fill=BLACK)
    return canvas.convert("RGB")


def make_contact(covers: list[Path], out_path: Path) -> None:
    thumbs = [Image.open(p).convert("RGB").resize((270, 360), Image.Resampling.LANCZOS) for p in covers]
    sheet = Image.new("RGB", (810, 360), (0, 0, 0))
    for i, thumb in enumerate(thumbs):
        sheet.paste(thumb, (270 * i, 0))
    sheet.save(out_path, quality=94, subsampling=0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("plan","render"))
    ap.add_argument("--clean",required=True,type=Path)
    ap.add_argument("--spec",required=True,type=Path)
    ap.add_argument("--work",required=True,type=Path)
    args=ap.parse_args()
    rows=read(args.spec)
    v,_=probe(args.clean)
    need(v["avg_frame_rate"]=="30/1","请使用 30 帧母版")
    need(len(rows)==3 and len({z["frame"] for z in rows})==3,"请选三个不同的真人帧")
    need(len(rows[1]["giant"])==4,"第二版需要四字题签")
    backgrounds=[]
    for i,z in enumerate(rows):
        need(type(z["frame"]) is int and 0<=z["frame"]<int(v["nb_frames"]), "取帧越界")
        need(1<=len(z["title"])<=(2,1,3)[i] and all(z["title"]) and z["subtitle"], "核对标题或副标题")
        need("处女座" not in str(z) and len(z["subtitle"])<=14, "核对术语和副标题长度")
        backgrounds.append(args.spec.parent/z["background"] if z.get("background") else ROOT.parent/"assets/ocean.png")
    k=key([sha(__file__),sha(args.clean),sha(args.spec),sha(FONT_PATH),
           [sha(p) for p in backgrounds],output("ffmpeg","-version").splitlines()[0]])
    dest=args.work/k[:16]
    names=["cover-1.png","cover-2.png","cover-3.png","covers.jpg"]
    status=state(dest,k,names)
    print(k,status,dest)
    if args.action=="plan" or status=="cache_hit":
        return
    need(status=="pending","保留旧版，另选工作目录")
    dest.mkdir(parents=True,exist_ok=True)
    for i,(z,renderer) in enumerate(zip(rows,[render_v1,render_v2,render_v3])):
        raw=subprocess.check_output(["ffmpeg","-v","error","-ss",f'{z["frame"]/30:.9f}',
            "-i",str(args.clean),"-frames:v","1","-f","image2pipe","-c:v","png","-"],timeout=45)
        frame=Image.open(io.BytesIO(raw)).convert("RGB")
        cover=renderer(background(backgrounds[i]),frame,z.get("face"),z)
        need(cover.size==CANVAS,"封面尺寸不符")
        cover.save(dest/names[i])
    make_contact([dest/n for n in names[:3]],dest/names[3])
    hashes={n:sha(dest/n) for n in names}
    need(len(set(hashes.values()))==4,"封面重复")
    save(dest/"record.json",dict(key=k,outputs=hashes))

if __name__=="__main__":
    main()
