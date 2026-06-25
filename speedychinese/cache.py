from __future__ import annotations

import json
from pathlib import Path

from speedychinese.models import GeneratedSentence


class SentenceCache:
    def __init__(self, cache_dir: Path) -> None:
        self._dir = cache_dir
        self._dir.mkdir(parents=True, exist_ok=True)
        self._levels: dict[int, dict[str, list[dict]]] = {}  # type: ignore[type-arg]

    def _path(self, hsk_level: int) -> Path:
        return self._dir / f"hsk{hsk_level}.json"

    def _load(self, hsk_level: int) -> dict[str, list[dict]]:  # type: ignore[type-arg]
        if hsk_level not in self._levels:
            p = self._path(hsk_level)
            self._levels[hsk_level] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        return self._levels[hsk_level]

    def _key(self, simplified: str, hsk_level: int, model: str, n: int) -> str:
        return f"{simplified}|{hsk_level}|{model}|{n}"

    def get(self, simplified: str, hsk_level: int, model: str, n: int) -> list[GeneratedSentence] | None:
        data = self._load(hsk_level)
        raw = data.get(self._key(simplified, hsk_level, model, n))
        if raw is None:
            return None
        return [GeneratedSentence(**s) for s in raw]

    def set(self, simplified: str, hsk_level: int, model: str, n: int, sentences: list[GeneratedSentence]) -> None:
        data = self._load(hsk_level)
        data[self._key(simplified, hsk_level, model, n)] = [s.model_dump() for s in sentences]
        with open(self._path(hsk_level), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
