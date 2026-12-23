#!/usr/bin/env python3
"""Render one frozen EDL to a clean master with exactly one full-video encode."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from video_pipeline_cache import fingerprint, read_json, sha256, write_json_if_changed  # noqa: E402


RENDER_PROFILE = "clean-v3|single-filtergraph|1080x1920@30|1.00x|audio-loudnorm-14|aac-native"


def run(command: list[str], log_path: Path) -> str:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text((result.stdout or "") + (result.stderr or ""), encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}); see {log_path}")
    return result.stdout


def duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    return float(result.stdout.strip())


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


def filter_graph(ranges: list[dict]) -> str:
    video_sources = "".join(f"[vsrc{index}]" for index in range(len(ranges)))
    audio_sources = "".join(f"[asrc{index}]" for index in range(len(ranges)))
    rows: list[str] = [
        f"[0:v]split={len(ranges)}{video_sources}",
        f"[0:a]asplit={len(ranges)}{audio_sources}",
    ]
    concat_inputs: list[str] = []
    for index, item in enumerate(ranges):
        start = float(item["source_start"])
        end = float(item["source_end"])
        segment_duration = end - start
        fade_out = max(0.0, segment_duration - 0.03)
        rows.append(f"[vsrc{index}]trim=start={start:.3f}:end={end:.3f},setpts=PTS-STARTPTS[v{index}]")
        rows.append(
            f"[asrc{index}]atrim=start={start:.3f}:end={end:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.03,afade=t=out:st={fade_out:.3f}:d=0.03[a{index}]"
        )
        concat_inputs.extend((f"[v{index}]", f"[a{index}]"))
    rows.append(
        "".join(concat_inputs)
        + f"concat=n={len(ranges)}:v=1:a=1[vcat][acat]"
    )
    rows.append(
        "[vcat]fps=30,scale=1080:1920:flags=lanczos,"
        "eq=contrast=1.025:saturation=1.02:gamma=1.0,format=yuv420p[vout]"
    )
    rows.append(
        "[acat]highpass=f=75,lowpass=f=12500,afftdn=nf=-34:tn=1,"
        "equalizer=f=3000:t=q:w=1:g=2.0,"
        "acompressor=threshold=-18dB:ratio=2.3:attack=8:release=100,"
        "loudnorm=I=-14:TP=-1:LRA=8[aout]"
    )
    return ";".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--edl", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--encoder", choices=("auto", "h264_videotoolbox", "libx264"), default="auto")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()

    source = options.source.resolve()
    edl_path = options.edl.resolve()
    freeze_path = options.freeze.resolve()
    output = options.output.resolve()
    report_path = options.report.resolve()
    edl = read_json(edl_path)
    freeze = read_json(freeze_path)
    if not edl or not edl.get("ranges"):
        raise RuntimeError("EDL has no ranges")
    source_hash = sha256(source)
    edl_hash = sha256(edl_path)
    if edl.get("source_sha256") != source_hash:
        raise RuntimeError("EDL source hash does not match source video")
    if not freeze or freeze.get("source_sha256") != source_hash or freeze.get("edl_sha256") != edl_hash:
        raise RuntimeError("EDL freeze record does not match source and EDL")
    if freeze.get("machine_gate_pass") is not True or freeze.get("freeze_status") != "machine_frozen":
        raise RuntimeError("EDL has not passed the machine freeze gate")

    selected_encoder, video_args = encoder_args(options.encoder)
    input_fingerprint = fingerprint(
        "clean_master",
        {"source_sha256": source_hash, "edl_sha256": edl_hash},
        f"{RENDER_PROFILE}|encoder={selected_encoder}",
    )
    cached = read_json(report_path)
    cache_current = bool(
        cached
        and output.is_file()
        and cached.get("input_fingerprint") == input_fingerprint
        and cached.get("output_sha256") == sha256(output)
    )
    expected_duration = round(sum(
        float(item["source_end"]) - float(item["source_start"])
        for item in edl["ranges"]
    ), 3)
    action = "cache_hit" if cache_current and not options.force else "render"
    if options.plan or action == "cache_hit":
        print(json.dumps({
            "event": "plan" if options.plan else "cache_hit",
            "stage": "clean_master",
            "unit_id": edl.get("unit_id"),
            "action": action,
            "range_count": len(edl["ranges"]),
            "expected_duration": expected_duration,
            "full_video_encode_count": 0 if action == "cache_hit" else 1,
            "intermediate_segment_encode_count": 0,
            "encoder": selected_encoder,
        }, ensure_ascii=False), flush=True)
        return

    output.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    command = [
        "ffmpeg", "-hide_banner", "-y", "-v", "warning", "-i", str(source),
        "-filter_complex", filter_graph(edl["ranges"]),
        "-map", "[vout]", "-map", "[aout]", *video_args,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(output),
    ]
    run(command, report_path.parent / "logs/clean_render.log")
    run(["ffmpeg", "-v", "error", "-i", str(output), "-f", "null", "-"], report_path.parent / "logs/clean_decode.log")
    actual_duration = duration(output)
    report = {
        "schema": "xingtu-clean-render-v3",
        "unit_id": edl.get("unit_id"),
        "source_path": str(source),
        "source_sha256": source_hash,
        "edl_path": str(edl_path),
        "edl_sha256": edl_hash,
        "freeze_path": str(freeze_path),
        "render_profile": RENDER_PROFILE,
        "encoder": selected_encoder,
        "input_fingerprint": input_fingerprint,
        "output": str(output),
        "output_sha256": sha256(output),
        "range_count": len(edl["ranges"]),
        "expected_duration": expected_duration,
        "actual_duration": round(actual_duration, 3),
        "duration_delta": round(actual_duration - expected_duration, 3),
        "speed": "1.00x",
        "full_video_encode_count": 1,
        "intermediate_segment_encode_count": 0,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "decode_pass": True,
        "cache_status": "rebuilt",
    }
    write_json_if_changed(report_path, report)
    print(json.dumps({"event": "complete", **report}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
