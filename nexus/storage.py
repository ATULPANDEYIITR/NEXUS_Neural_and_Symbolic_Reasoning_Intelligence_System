"""Safe JSON loading and serialization helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import KnowledgeBase, ValidationError


DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "default_knowledge_base.json"
MAX_INPUT_BYTES = 5 * 1024 * 1024


def load_knowledge_base(path: str | Path | None = None) -> KnowledgeBase:
    source = Path(path).expanduser() if path is not None else DEFAULT_DATA_PATH
    try:
        size = source.stat().st_size
        if size > MAX_INPUT_BYTES:
            raise ValidationError(f"Knowledge base exceeds the {MAX_INPUT_BYTES // (1024 * 1024)} MiB input limit")
        with source.open("r", encoding="utf-8") as handle:
            payload: Any = json.load(handle)
    except FileNotFoundError as exc:
        raise ValidationError(f"Knowledge base file not found: {source}") from exc
    except PermissionError as exc:
        raise ValidationError(f"Permission denied reading knowledge base: {source}") from exc
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    except OSError as exc:
        raise ValidationError(f"Unable to read knowledge base {source}: {exc}") from exc
    return KnowledgeBase.from_dict(payload)


def dumps_json(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True)
