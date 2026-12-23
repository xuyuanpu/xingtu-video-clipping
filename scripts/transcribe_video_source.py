#!/usr/bin/env python3
"""Create a hash-bound local word-level transcript for an untouched source video."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from video_pipeline_cache import read_json, write_json_if_changed  # noqa: E402


from models_local import WHISPER as MODEL, local, model_key
ASR_PROFILE = "source-word-level-v2|beam5|no-vad|condition-on-previous|local-only|" + model_key(MODEL)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ffprobe(path: Path) -> dict:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration,format_name,size:stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
            "-of", "json", str(path),
        ],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    return json.loads(result.stdout)


def phrase_rows(words: list[dict]) -> list[dict]:
    if not words:
        return []
    phrases: list[dict] = []
    current = [words[0]]
    for word in words[1:]:
        gap = float(word["start"]) - float(current[-1]["end"])
        if gap >= 0.5:
            phrases.append({
                "start": current[0]["start"],
                "end": current[-1]["end"],
                "text": "".join(item["text"] for item in current),
            })
            current = [word]
        else:
            current.append(word)
    phrases.append({
        "start": current[0]["start"],
        "end": current[-1]["end"],
        "text": "".join(item["text"] for item in current),
    })
    return phrases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()

    source = options.source.resolve()
    workspace = options.workspace.resolve()
    output = workspace / "transcripts/source_word_level.json"
    packed = workspace / "transcripts/source_packed.md"
    manifest = workspace / "source_manifest.json"

    probe = ffprobe(source)
    source_hash = sha256(source)
    manifest_payload = {
        "source_id": options.source_id,
        "source_path": str(source),
        "source_sha256": source_hash,
        "probe": probe,
    }

    cached = read_json(output) if output.is_file() and packed.is_file() else None
    existing_manifest = read_json(manifest)
    output_hash = sha256(output) if output.is_file() else None
    cache_current = bool(
        cached
        and existing_manifest
        and existing_manifest.get("source_sha256") == source_hash
        and existing_manifest.get("source_asr_profile") == ASR_PROFILE
        and existing_manifest.get("source_asr_output_sha256") == output_hash
        and cached.get("source_sha256") == source_hash
        and cached.get("source_id") == options.source_id
    )
    if options.plan or (cache_current and not options.force):
        action = "cache_hit" if cache_current and not options.force else "transcribe"
        print(json.dumps({
            "event": "plan" if options.plan else "cache_hit",
            "stage": "source_asr",
            "action": action,
            "source_id": options.source_id,
            "source_sha256": source_hash,
            "profile": ASR_PROFILE,
        }, ensure_ascii=False), flush=True)
        if not options.plan:
            manifest_payload["source_asr_profile"] = ASR_PROFILE
            manifest_payload["source_asr_output_sha256"] = output_hash
            write_json_if_changed(manifest, manifest_payload)
        return

    output.parent.mkdir(parents=True, exist_ok=True)
    from faster_whisper import WhisperModel

    model = WhisperModel(local(MODEL), device="cpu", compute_type="int8", local_files_only=True)
    segments_iter, info = model.transcribe(
        str(source),
        language="zh",
        beam_size=5,
        best_of=5,
        temperature=0.0,
        word_timestamps=True,
        vad_filter=False,
        condition_on_previous_text=True,
    )
    segments: list[dict] = []
    words: list[dict] = []
    for segment in segments_iter:
        segment_words = []
        for word in segment.words or []:
            text = word.word.strip()
            if not text:
                continue
            row = {
                "text": text,
                "start": round(float(word.start), 3),
                "end": round(float(word.end), 3),
                "probability": round(float(word.probability), 6),
            }
            segment_words.append(row)
            words.append(row)
        segments.append({
            "id": int(segment.id),
            "start": round(float(segment.start), 3),
            "end": round(float(segment.end), 3),
            "text": segment.text.strip(),
            "words": segment_words,
        })

    phrases = phrase_rows(words)
    payload = {
        "schema": "xingtu-source-word-level-asr-v2",
        "source_id": options.source_id,
        "source_path": str(source),
        "source_sha256": source_hash,
        "backend": "faster-whisper",
        "model": MODEL,
        "asr_profile": ASR_PROFILE,
        "language": info.language,
        "language_probability": round(float(info.language_probability), 6),
        "duration": round(float(info.duration), 3),
        "text": "".join(segment["text"] for segment in segments),
        "segments": segments,
        "words": words,
        "phrases": phrases,
    }
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest_payload["source_asr_profile"] = ASR_PROFILE
    manifest_payload["source_asr_output_sha256"] = sha256(output)
    write_json_if_changed(manifest, manifest_payload)

    rows = [
        f"# {options.source_id} 原片词级转写", "",
        f"- 原片：`{source}`",
        f"- SHA256：`{source_hash}`",
        f"- 时长：{payload['duration']:.3f} 秒",
        f"- 模型：`{MODEL}`",
        f"- 词级时间单元：{len(words)}",
        f"- 0.5 秒停顿分组：{len(phrases)}", "",
    ]
    rows.extend(
        f"- [{phrase['start']:08.3f}-{phrase['end']:08.3f}] {phrase['text']}"
        for phrase in phrases
    )
    packed.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(json.dumps({
        "event": "complete",
        "source_id": options.source_id,
        "output": str(output),
        "packed": str(packed),
        "segments": len(segments),
        "words": len(words),
        "phrases": len(phrases),
        "duration": payload["duration"],
        "source_sha256": source_hash,
    }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
