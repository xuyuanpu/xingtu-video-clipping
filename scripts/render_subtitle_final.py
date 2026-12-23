#!/usr/bin/env python3
"""Render faithful short-wave subtitles using a compact VFR overlay asset."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from video_pipeline_cache import fingerprint, read_json, sha256, write_json_if_changed  # noqa: E402


from fonts_local import subtitle
from story import srt
FONT_PATH, FONT_INDEX = subtitle()
FONT_SIZE = 88
STROKE = 8
OVERLAY_W, OVERLAY_H = 1080, 280
OVERLAY_Y = 1220
COLORS = {
    "white": (255, 255, 255, 255),
    "yellow": (255, 216, 59, 255),
    "red": (255, 61, 61, 255),
}
RENDER_PROFILE = "subtitle-final-v3|vfr-static-overlay|font88|audio-copy"


def run(command: list[str], log_path: Path) -> str:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text((result.stdout or "") + (result.stderr or ""), encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}); see {log_path}")
    return result.stdout


def duration(path: Path) -> float:
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    ).stdout.strip())


def audio_hash(path: Path, log_path: Path) -> str:
    value = run([
        "ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-c", "copy",
        "-f", "hash", "-hash", "sha256", "-",
    ], log_path)
    return value.strip().split("=", 1)[-1]


def encoder_args(name: str) -> tuple[str, list[str]]:
    if name == "auto":
        encoders = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=True,
        ).stdout
        name = "h264_videotoolbox" if "h264_videotoolbox" in encoders else "libx264"
    if name == "h264_videotoolbox":
        return name, [
            "-c:v", "h264_videotoolbox", "-profile:v", "high", "-q:v", "70",
            "-realtime", "true", "-pix_fmt", "yuv420p",
        ]
    return "libx264", [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
    ]


def validate_cues(cues: list[dict], video_duration: float) -> None:
    cursor = 0.0
    for index, cue in enumerate(cues, start=1):
        start = float(cue["start"])
        end = float(cue["end"])
        text = str(cue.get("text", ""))
        if start < cursor - 0.001 or end <= start or end > video_duration + 0.08:
            raise RuntimeError(f"cue {index} has an invalid or overlapping interval")
        if not text:
            raise RuntimeError(f"cue {index} has no text")
        if cue.get("runs") and "".join(r["text"] for r in cue["runs"]) != text:
            raise RuntimeError(f"cue {index}: highlighted text differs from subtitle")
        cursor = end
    if not cues:
        raise ValueError("没有字幕")


def draw_cue(cue: dict, output: Path, font: ImageFont.FreeTypeFont) -> None:
    image = Image.new("RGBA", (OVERLAY_W, OVERLAY_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    text = str(cue["text"])
    total_width = float(draw.textlength(text, font=font))
    if total_width > 1000:
        raise RuntimeError(f"subtitle exceeds safe width: {text}")
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=STROKE)
    x = (OVERLAY_W - total_width) / 2
    y = (OVERLAY_H - (bbox[3] - bbox[1])) / 2 - bbox[1]
    draw.text(
        (x, y), text, font=font, fill=COLORS["white"],
        stroke_width=STROKE, stroke_fill=(0, 0, 0, 255),
    )
    run_x = x
    for item in cue.get("runs") or [{"text": text, "color": "white"}]:
        item_text = str(item["text"])
        color = str(item.get("color", "white"))
        if color not in COLORS:
            raise RuntimeError(f"unsupported subtitle color: {color}")
        if color != "white":
            draw.text((run_x, y), item_text, font=font, fill=COLORS[color])
        run_x += float(draw.textlength(item_text, font=font))
    image.save(output)


def concat_quote(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "'\\''")


def build_overlay(cues: list[dict], video_duration: float, work_dir: Path, log_dir: Path) -> Path:
    frames = work_dir / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    blank = frames / "blank.png"
    Image.new("RGBA", (OVERLAY_W, OVERLAY_H), (0, 0, 0, 0)).save(blank)
    font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE, index=FONT_INDEX)
    cue_files: list[Path] = []
    for index, cue in enumerate(cues, start=1):
        output = frames / f"cue_{index:04d}.png"
        draw_cue(cue, output, font)
        cue_files.append(output)

    rows = ["ffconcat version 1.0"]
    cursor = 0.0
    last_file = blank
    for cue, cue_file in zip(cues, cue_files):
        start = float(cue["start"])
        end = float(cue["end"])
        if start > cursor + 0.001:
            rows.extend((f"file '{concat_quote(blank)}'", f"duration {start - cursor:.6f}"))
        rows.extend((f"file '{concat_quote(cue_file)}'", f"duration {end - start:.6f}"))
        cursor = end
        last_file = cue_file
    if video_duration > cursor + 0.001:
        rows.extend((f"file '{concat_quote(blank)}'", f"duration {video_duration - cursor:.6f}"))
        last_file = blank
    rows.append(f"file '{concat_quote(last_file)}'")
    concat = work_dir / "overlay.ffconcat"
    concat.write_text("\n".join(rows) + "\n", encoding="utf-8")
    overlay = work_dir / "subtitle_overlay_vfr.mov"
    run([
        "ffmpeg", "-hide_banner", "-y", "-v", "warning", "-f", "concat", "-safe", "0",
        "-i", str(concat), "-fps_mode", "vfr", "-c:v", "qtrle", "-pix_fmt", "argb", str(overlay),
    ], log_dir / "overlay_asset.log")
    return overlay


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean", type=Path, required=True)
    parser.add_argument("--cues", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--deliver", type=Path)
    parser.add_argument("--encoder", choices=("auto", "h264_videotoolbox", "libx264"), default="auto")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()

    clean = options.clean.resolve()
    cue_path = options.cues.resolve()
    output = options.output.resolve()
    report_path = options.report.resolve()
    work_dir = options.work_dir.resolve()
    if not clean.is_file():
        if options.plan:
            print(json.dumps({
                "event": "plan",
                "stage": "final_subtitle_render",
                "action": "blocked_missing_clean",
                "clean_master": str(clean),
                "full_video_encode_count": 0,
            }, ensure_ascii=False), flush=True)
            return
        raise RuntimeError(f"clean master does not exist: {clean}")
    if not cue_path.is_file():
        if options.plan:
            print(json.dumps({
                "event": "plan",
                "stage": "final_subtitle_render",
                "action": "blocked_missing_cues",
                "subtitle_cues": str(cue_path),
                "full_video_encode_count": 0,
            }, ensure_ascii=False), flush=True)
            return
        raise RuntimeError(f"subtitle cues do not exist: {cue_path}")
    cue_payload = json.loads(cue_path.read_text(encoding="utf-8"))
    cues = cue_payload.get("cues", []) if isinstance(cue_payload, dict) else cue_payload
    video_duration = duration(clean)
    validate_cues(cues, video_duration)
    if not FONT_PATH.is_file():
        raise FileNotFoundError("请先运行 scripts/setup.py 或设置 XT_SUBTITLE_FONT")
    subtitle_text = srt([dict(s=c["start"], e=c["end"], t=c["text"]) for c in cues])
    sidecar = output.with_suffix(".srt")
    if sidecar.exists() and sidecar.read_text(encoding="utf-8-sig") != subtitle_text:
        raise RuntimeError("同名 SRT 内容不同，请保留旧文件，换新输出名")
    clean_hash = sha256(clean)
    cue_hash = sha256(cue_path)
    selected_encoder, video_args = encoder_args(options.encoder)
    input_fingerprint = fingerprint(
        "final_subtitle_render",
        {"clean_sha256": clean_hash, "subtitle_cues_sha256": cue_hash, "font": sha256(FONT_PATH), "face": FONT_INDEX},
        f"{RENDER_PROFILE}|encoder={selected_encoder}",
    )
    cached = read_json(report_path)
    cache_current = bool(
        cached
        and output.is_file() and sidecar.is_file()
        and cached.get("input_fingerprint") == input_fingerprint
        and cached.get("output_sha256") == sha256(output)
    )
    action = "cache_hit" if cache_current and not options.force else "render"
    if options.plan or action == "cache_hit":
        print(json.dumps({
            "event": "plan" if options.plan else "cache_hit",
            "stage": "final_subtitle_render",
            "action": action,
            "cue_count": len(cues),
            "full_video_encode_count": 0 if action == "cache_hit" else 1,
            "raw_rgba_frame_pipe": False,
            "encoder": selected_encoder,
        }, ensure_ascii=False), flush=True)
        return

    if output.exists():
        raise RuntimeError("已存在不同版本的成片，请保留旧文件，另选输出路径")
    output.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    log_dir = report_path.parent / "logs"
    started = time.monotonic()
    overlay = build_overlay(cues, video_duration, work_dir, log_dir)
    run([
        "ffmpeg", "-hide_banner", "-y", "-v", "warning", "-i", str(clean), "-i", str(overlay),
        "-filter_complex", f"[0:v][1:v]overlay=x=0:y={OVERLAY_Y}:eof_action=pass:shortest=0[v]",
        "-map", "[v]", "-map", "0:a:0", *video_args, "-c:a", "copy",
        "-movflags", "+faststart", "-t", f"{video_duration:.6f}", str(output),
    ], log_dir / "final_render.log")
    run(["ffmpeg", "-v", "error", "-i", str(output), "-f", "null", "-"], log_dir / "final_decode.log")
    clean_audio = audio_hash(clean, log_dir / "audio_hash_clean.log")
    final_audio = audio_hash(output, log_dir / "audio_hash_final.log")
    if clean_audio != final_audio:
        raise RuntimeError("subtitle render changed the approved clean audio stream")
    if not sidecar.exists():
        sidecar.write_text(subtitle_text, encoding="utf-8")
    if options.deliver:
        deliver = options.deliver.resolve()
        deliver.parent.mkdir(parents=True, exist_ok=True)
        target_srt=deliver.with_suffix(".srt")
        if deliver.exists() or target_srt.exists():
            raise RuntimeError("已存在交付文件，请使用新的交付名")
        shutil.copy2(sidecar, target_srt)
        shutil.copy2(output, deliver)
        if sha256(deliver) != sha256(output):
            raise RuntimeError("delivered copy hash mismatch")
    else:
        deliver = None
    report = {
        "schema": "xingtu-final-render-v3",
        "clean_master": str(clean),
        "clean_master_sha256": clean_hash,
        "subtitle_cues": str(cue_path),
        "subtitle_cues_sha256": cue_hash,
        "font": str(FONT_PATH), "font_index": FONT_INDEX, "srt": str(sidecar),
        "overlay_asset": str(overlay),
        "render_profile": RENDER_PROFILE,
        "encoder": selected_encoder,
        "input_fingerprint": input_fingerprint,
        "output": str(output),
        "output_sha256": sha256(output),
        "delivered": str(deliver) if deliver else None,
        "cue_count": len(cues),
        "full_video_encode_count": 1,
        "raw_rgba_frame_pipe": False,
        "audio_hash_clean": clean_audio,
        "audio_hash_final": final_audio,
        "audio_identical": True,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "decode_pass": True,
        "machine_pass": True,
        "human_subtitle_pass": False,
        "content_pass": False,
        "cache_status": "rebuilt",
    }
    write_json_if_changed(report_path, report)
    print(json.dumps({"event": "complete", **report}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
