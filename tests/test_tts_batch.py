"""Tests for TTS batch logic — no real model or network needed."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from speedychinese.tts import TTSEngine, _cache_filename


# ── fake engine for testing ───────────────────────────────────────────────────

class FakeTTSEngine(TTSEngine):
    """Records calls; 'synthesizes' by writing an empty file."""

    def __init__(self, audio_dir: Path) -> None:
        super().__init__(audio_dir)
        self.calls: list[tuple[str, float]] = []

    def _filename(self, text: str, speed: float) -> str:
        return _cache_filename(text, "fake-speaker", speed)

    async def synthesize_batch(
        self,
        items: list[tuple[str, float]],
        on_item_done=None,
    ) -> list[str]:
        filenames = [self._filename(text, speed) for text, speed in items]
        for i, (text, speed) in enumerate(items):
            out = self.audio_dir / filenames[i]
            if not out.exists():
                self.calls.append((text, speed))
                out.write_bytes(b"")  # fake MP3
            if on_item_done:
                on_item_done(1)
        return filenames


# ── tests ─────────────────────────────────────────────────────────────────────

def test_synthesize_batch_returns_same_length(tmp_path: Path) -> None:
    engine = FakeTTSEngine(tmp_path)
    items = [("你好", 1.0), ("谢谢", 1.0), ("再见", 0.7)]
    result = asyncio.run(engine.synthesize_batch(items))
    assert len(result) == len(items)


def test_synthesize_batch_all_files_created(tmp_path: Path) -> None:
    engine = FakeTTSEngine(tmp_path)
    items = [("我爱中文", 1.0), ("学习很重要", 1.0)]
    filenames = asyncio.run(engine.synthesize_batch(items))
    for fn in filenames:
        assert (tmp_path / fn).exists(), f"{fn} was not created"


def test_cached_items_not_regenerated(tmp_path: Path) -> None:
    engine = FakeTTSEngine(tmp_path)
    items = [("你好", 1.0)]

    # First call
    asyncio.run(engine.synthesize_batch(items))
    assert len(engine.calls) == 1

    # Second call — should be a cache hit
    asyncio.run(engine.synthesize_batch(items))
    assert len(engine.calls) == 1  # no new calls


def test_different_speeds_produce_different_files(tmp_path: Path) -> None:
    engine = FakeTTSEngine(tmp_path)
    items = [("你好", 1.0), ("你好", 0.7)]
    filenames = asyncio.run(engine.synthesize_batch(items))
    assert filenames[0] != filenames[1], "different speeds should produce different filenames"
    assert len(set(filenames)) == 2


def test_count_pending_before_and_after(tmp_path: Path) -> None:
    engine = FakeTTSEngine(tmp_path)
    items = [("一", 1.0), ("二", 1.0)]

    assert engine.count_pending(items) == 2
    asyncio.run(engine.synthesize_batch(items))
    assert engine.count_pending(items) == 0


def test_on_item_done_callback_fires(tmp_path: Path) -> None:
    engine = FakeTTSEngine(tmp_path)
    items = [("甲", 1.0), ("乙", 1.0), ("丙", 0.7)]
    done_counts: list[int] = []
    asyncio.run(engine.synthesize_batch(items, on_item_done=lambda n: done_counts.append(n)))
    assert sum(done_counts) == len(items)
