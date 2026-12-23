#!/usr/bin/env python3
"""Transcribe all pending clean masters while loading one ASR model exactly once."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from video_pipeline_cache import read_json, sha256, write_json_if_changed  # noqa: E402


from models_local import WHISPER as WHISPER_MODEL, MS, local, model_key
PARAFORMER_MODEL = MS["model"]
DEVICE = os.environ.get("XT_ASR_DEVICE", "cpu")
PROFILES = {
    "whisper": "clean-whisper-v2|beam5|no-vad|word-timestamps|batch-model-once|" + model_key(WHISPER_MODEL),
    "paraformer": "clean-paraformer-v2|vad|punc|character-timestamps|batch-model-once|" + DEVICE + "|" + model_key(*MS.values()),
}


def load_manifest(path: Path) -> list[dict]:
    value = json.loads(path.read_text(encoding="utf-8"))
    units = value.get("units") if isinstance(value, dict) else None
    if not isinstance(units, list) or not units:
        raise RuntimeError("manifest must contain a non-empty units list")
    return units


def paths(row: dict, backend: str) -> tuple[Path, Path, Path, Path]:
    unit_id = str(row["unit_id"])
    clean = Path(row["clean_master"]).resolve()
    unit_workspace = Path(row["workspace"]).resolve()
    output_name = "final_clean_word_level.json" if backend == "whisper" else "final_clean_paraformer.json"
    stage_name = "clean_whisper_asr_stage.json" if backend == "whisper" else "clean_paraformer_asr_stage.json"
    return (
        clean,
        unit_workspace / "transcripts" / output_name,
        unit_workspace / "verify" / stage_name,
        unit_workspace / "build" / f"{unit_id}_16k.wav",
    )


def cache_current(clean: Path, output: Path, stage_path: Path, profile: str) -> tuple[bool, str]:
    clean_hash = sha256(clean)
    stage = read_json(stage_path)
    current = bool(
        output.is_file()
        and stage
        and stage.get("clean_master_sha256") == clean_hash
        and stage.get("asr_profile") == profile
        and stage.get("output_sha256") == sha256(output)
    )
    return current, clean_hash


def whisper_payload(unit_id: str, clean: Path, clean_hash: str, model: object) -> dict:
    segments_iter, info = model.transcribe(
        str(clean), language="zh", beam_size=5, best_of=5, temperature=0.0,
        word_timestamps=True, vad_filter=False, condition_on_previous_text=True,
    )
    segments: list[dict] = []
    words: list[dict] = []
    for segment in segments_iter:
        segment_words = []
        for word in segment.words or []:
            text = word.word.strip()
            if not text:
                continue
            item = {
                "text": text,
                "start": round(float(word.start), 3),
                "end": round(float(word.end), 3),
                "probability": round(float(word.probability), 6),
            }
            segment_words.append(item)
            words.append(item)
        segments.append({
            "id": int(segment.id),
            "start": round(float(segment.start), 3),
            "end": round(float(segment.end), 3),
            "text": segment.text.strip(),
            "words": segment_words,
        })
    return {
        "schema": "xingtu-final-clean-word-level-v2",
        "unit_id": unit_id,
        "backend": "faster-whisper",
        "model": WHISPER_MODEL,
        "asr_profile": PROFILES["whisper"],
        "language": info.language,
        "language_probability": round(float(info.language_probability), 6),
        "source_path": str(clean),
        "source_sha256": clean_hash,
        "duration": round(float(info.duration), 3),
        "text": "".join(item["text"] for item in segments),
        "segments": segments,
        "words": words,
    }


def paraformer_payload(unit_id: str, clean: Path, clean_hash: str, audio: Path, model: object) -> dict:
    audio.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-hide_banner", "-y", "-v", "error", "-i", str(clean),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(audio),
    ], check=True)
    import soundfile as sf
    samples, hz = sf.read(audio, dtype="float32")
    if hz != 16000 or samples.ndim != 1:
        raise RuntimeError("expected mono 16 kHz")
    result = model.generate(input=samples, batch_size_s=300)
    return {
        "schema": "xingtu-final-clean-paraformer-v2",
        "unit_id": unit_id,
        "backend": "FunASR Paraformer",
        "model": PARAFORMER_MODEL,
        "asr_profile": PROFILES["paraformer"],
        "device": DEVICE,
        "clean_master": str(clean),
        "clean_master_sha256": clean_hash,
        "source_path": str(audio),
        "result": result,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--backend", choices=("whisper", "paraformer"), required=True)
    parser.add_argument("--unit-ids", nargs="*")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()
    units = load_manifest(options.manifest)
    wanted = set(options.unit_ids or [])
    if wanted:
        available = {str(row["unit_id"]) for row in units}
        unknown = sorted(wanted - available)
        if unknown:
            parser.error(f"unknown unit ids: {unknown}")
        units = [row for row in units if str(row["unit_id"]) in wanted]

    profile = PROFILES[options.backend]
    pending: list[tuple[dict, Path, Path, Path, Path, str]] = []
    cache_hits = 0
    plan_pending = 0
    for row in units:
        clean, output, stage_path, audio = paths(row, options.backend)
        if not clean.is_file():
            print(json.dumps({
                "event": "plan" if options.plan else "blocked",
                "stage": f"clean_{options.backend}_asr",
                "unit_id": row["unit_id"],
                "action": "blocked_missing_clean",
            }, ensure_ascii=False), flush=True)
            if not options.plan:
                raise RuntimeError(f"missing clean master: {clean}")
            continue
        current, clean_hash = cache_current(clean, output, stage_path, profile)
        action = "cache_hit" if current and not options.force else "transcribe"
        if options.plan:
            if action == "transcribe":
                plan_pending += 1
            print(json.dumps({
                "event": "plan",
                "stage": f"clean_{options.backend}_asr",
                "unit_id": row["unit_id"],
                "action": action,
            }, ensure_ascii=False), flush=True)
        elif action == "cache_hit":
            cache_hits += 1
            print(json.dumps({
                "event": "cache_hit",
                "stage": f"clean_{options.backend}_asr",
                "unit_id": row["unit_id"],
            }, ensure_ascii=False), flush=True)
        else:
            pending.append((row, clean, output, stage_path, audio, clean_hash))
    if options.plan:
        print(json.dumps({
            "event": "plan_summary",
            "backend": options.backend,
            "file_task_count": len(units),
            "pending_count": plan_pending,
            "model_initialization_count": 1 if plan_pending else 0,
        }, ensure_ascii=False), flush=True)
        return

    started = time.monotonic()
    model = None
    if pending and options.backend == "whisper":
        from faster_whisper import WhisperModel
        model = WhisperModel(local(WHISPER_MODEL), device="cpu", compute_type="int8", local_files_only=True)
    elif pending:
        from funasr import AutoModel
        if DEVICE not in ("cpu", "mps", "cuda"):
            raise ValueError("XT_ASR_DEVICE 仅支持 cpu、mps 或 cuda")
        model = AutoModel(
            **{key: local(name) for key, name in MS.items()},
            device=DEVICE, disable_update=True, trust_remote_code=False,
        )

    completed = 0
    for row, clean, output, stage_path, audio, clean_hash in pending:
        assert model is not None
        unit_id = str(row["unit_id"])
        payload = (
            whisper_payload(unit_id, clean, clean_hash, model)
            if options.backend == "whisper"
            else paraformer_payload(unit_id, clean, clean_hash, audio, model)
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_json_if_changed(stage_path, {
            "unit_id": unit_id,
            "clean_master_sha256": clean_hash,
            "asr_profile": profile,
            "output_sha256": sha256(output),
            "batch_manifest": str(options.manifest.resolve()),
        })
        completed += 1
        print(json.dumps({
            "event": "unit_complete",
            "stage": f"clean_{options.backend}_asr",
            "unit_id": unit_id,
        }, ensure_ascii=False), flush=True)

    summary = {
        "schema": "xingtu-clean-asr-batch-v1",
        "backend": options.backend,
        "profile": profile,
        "file_task_count": len(units),
        "completed_count": completed,
        "cache_hit_count": cache_hits,
        "model_initialization_count": 1 if pending else 0,
        "elapsed_seconds": round(time.monotonic() - started, 3),
    }
    summary_path = options.manifest.resolve().parent / f"clean_{options.backend}_batch_summary.json"
    write_json_if_changed(summary_path, summary)
    print(json.dumps({"event": "complete", **summary}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
