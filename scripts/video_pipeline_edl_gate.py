#!/usr/bin/env python3
"""Validate an EDL and optionally freeze it before expensive video stages."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from video_pipeline_cache import read_json, sha256, write_json_if_changed


REQUIRED_EDITORIAL_CHECKS = [
    "opening_complete",
    "argument_chain_complete",
    "closing_complete",
    "repetition_and_filler_reviewed",
    "privacy_and_fact_boundary_reviewed",
    "breath_density_reviewed",
    "word_boundaries_reviewed",
]


def load(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"expected JSON object: {path}")
    return value


def structural_checks(edl: dict, source_asr: dict, unit: dict) -> dict[str, bool]:
    ranges = edl.get("ranges") or []
    durations = [float(row["source_end"]) - float(row["source_start"]) for row in ranges]
    output_continuous = all(
        abs(float(right["output_start"]) - float(left["output_end"])) <= 0.002
        for left, right in zip(ranges, ranges[1:])
    )
    source_ordered = all(
        float(right["source_start"]) >= float(left["source_end"])
        for left, right in zip(ranges, ranges[1:])
    )
    expected = float(edl.get("expected_output_duration", -1))
    padding = int(edl.get("edge_padding_ms", 0))
    return {
        "source_hash_matches_asr": edl.get("source_sha256") == source_asr.get("source_sha256"),
        "unit_id_matches": edl.get("unit_id") == unit.get("unit_id"),
        "ranges_present": bool(ranges),
        "positive_ranges": bool(ranges) and all(duration > 0 for duration in durations),
        "source_ranges_ordered": source_ordered,
        "output_timeline_continuous": output_continuous,
        "duration_matches": abs(sum(durations) - expected) <= 0.01,
        "quotes_present": bool(ranges) and all(bool(str(row.get("quote", "")).strip()) for row in ranges),
        "edge_padding_in_safe_window": 30 <= padding <= 200,
        "topic_present": bool(str(unit.get("topic", "")).strip()),
        "hook_present": bool(str(unit.get("hook", "")).strip()),
        "closing_present": bool(str(unit.get("closing", "")).strip()),
        "publication_boundary_present": bool(str(unit.get("boundary", "")).strip()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-asr", type=Path, required=True)
    parser.add_argument("--content-units", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("unit_ids", nargs="*")
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--reviewer")
    parser.add_argument("--reviewer-kind", choices=("agent", "human"))
    options = parser.parse_args()
    if options.freeze and (not options.reviewer or not options.reviewer_kind):
        parser.error("--freeze requires --reviewer and --reviewer-kind")

    source_asr = load(options.source_asr)
    inventory = load(options.content_units)
    units = {row["unit_id"]: row for row in inventory.get("units", [])}
    selected = options.unit_ids or sorted(units)
    unknown = sorted(set(selected) - set(units))
    if unknown:
        parser.error(f"unknown unit ids: {unknown}")

    results = []
    for unit_id in selected:
        root = options.workspace / unit_id
        edl_path = root / "edl.json"
        edl = load(edl_path)
        unit = units[unit_id]
        checks = structural_checks(edl, source_asr, unit)
        machine_pass = all(checks.values())
        stitched = "\n\n".join(str(row["quote"]).strip() for row in edl["ranges"])
        payload = {
            "schema": "xingtu-edl-freeze-v1",
            "unit_id": unit_id,
            "source_sha256": source_asr["source_sha256"],
            "edl_path": str(edl_path),
            "edl_sha256": sha256(edl_path),
            "machine_checks": checks,
            "machine_gate_pass": machine_pass,
            "editorial_checks": {
                name: bool(options.freeze) for name in REQUIRED_EDITORIAL_CHECKS
            },
            "freeze_status": "machine_frozen" if options.freeze and machine_pass else "review_required",
            "reviewer": options.reviewer,
            "reviewer_kind": options.reviewer_kind,
            "frozen_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat() if options.freeze and machine_pass else None,
            "content_pass": bool(unit.get("content_pass", False)),
        }
        freeze_path = root / "verify" / "edl-freeze.json"
        existing_freeze = read_json(freeze_path)
        existing_current = bool(
            existing_freeze
            and existing_freeze.get("source_sha256") == payload["source_sha256"]
            and existing_freeze.get("edl_sha256") == payload["edl_sha256"]
            and existing_freeze.get("machine_gate_pass") is True
            and existing_freeze.get("freeze_status") == "machine_frozen"
        )
        same_reviewer = bool(
            existing_current
            and existing_freeze.get("reviewer") == options.reviewer
            and existing_freeze.get("reviewer_kind") == options.reviewer_kind
        )
        if existing_current and (not options.freeze or same_reviewer):
            payload = existing_freeze
        freeze_needed = options.freeze and not same_reviewer
        if freeze_needed:
            if not machine_pass:
                raise RuntimeError(f"{unit_id}: structural EDL gate failed")
            verify = root / "verify"
            verify.mkdir(parents=True, exist_ok=True)
            transcript_path = verify / "postcut_transcript.md"
            transcript_text = "\n".join([
                f"# {unit_id} EDL 拼接后文稿", "",
                f"- 主题：{unit['topic']}",
                f"- EDL SHA256：`{payload['edl_sha256']}`", "",
                stitched, "",
            ])
            if not transcript_path.is_file() or transcript_path.read_text(encoding="utf-8") != transcript_text:
                transcript_path.write_text(transcript_text, encoding="utf-8")
            write_json_if_changed(
                verify / "edl-freeze.json", payload
            )
        results.append(payload)
        print(json.dumps({
            "event": "edl_gate",
            "unit_id": unit_id,
            "machine_gate_pass": machine_pass,
            "freeze_status": payload["freeze_status"],
            "action": (
                "frozen" if freeze_needed and machine_pass
                else "cache_hit" if existing_current
                else "review"
            ),
        }, ensure_ascii=False), flush=True)

    if not all(row["machine_gate_pass"] for row in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
