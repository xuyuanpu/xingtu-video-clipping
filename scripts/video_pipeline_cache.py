#!/usr/bin/env python3
"""Hash-based cache helpers for local video production scripts."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint(stage: str, inputs: dict[str, Any], profile: str) -> str:
    payload = {"stage": stage, "profile": profile, "inputs": inputs}
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def write_json_if_changed(path: Path, value: Any) -> bool:
    """Write stable JSON only when its serialized content actually changed."""
    encoded = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if path.is_file() and path.read_text(encoding="utf-8") == encoded:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(encoded, encoding="utf-8")
    return True


def parse_stage_args(
    valid_unit_ids: Iterable[str],
    description: str,
) -> argparse.Namespace:
    valid = list(valid_unit_ids)
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("unit_ids", nargs="*", help="Only process these unit IDs")
    parser.add_argument(
        "--plan",
        action="store_true",
        help="Report cache hits and required work without writing or running the stage",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild selected units even when their input fingerprint is current",
    )
    options = parser.parse_args()
    selected = options.unit_ids or valid
    unknown = sorted(set(selected) - set(valid))
    if unknown:
        parser.error(f"unknown unit ids: {unknown}")
    options.selected = selected
    return options


def cache_event(unit_id: str, stage: str, fingerprint_value: str) -> dict[str, str]:
    return {
        "event": "cache_hit",
        "unit_id": unit_id,
        "stage": stage,
        "input_fingerprint": fingerprint_value,
    }
