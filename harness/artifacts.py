from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_cases(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        lines = [line.strip() for line in raw.splitlines() if line.strip()]
        if not lines:
            raise ValueError("dataset file is empty")
        try:
            records = [json.loads(line) for line in lines]
        except json.JSONDecodeError as exc:
            raise ValueError("dataset must be a JSON array, JSONL of objects, or an object containing cases/samples/items") from exc
        if all(isinstance(item, dict) for item in records):
            return records
        raise ValueError("dataset JSONL lines must each be a JSON object")

    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("cases", "samples", "items"):
            if isinstance(payload.get(key), list):
                return payload[key]
        if path.suffix.lower() == ".jsonl" or "question" in payload:
            return [payload]
    raise ValueError("dataset must be a JSON array, JSONL of objects, or an object containing cases/samples/items")