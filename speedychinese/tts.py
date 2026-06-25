from __future__ import annotations

import asyncio
import hashlib
from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path


def _cache_filename(text: str, voice: str, speed: float) -> str:
    key = f"{text}|{voice}|{speed:.4f}"
    h = hashlib.sha256(key.encode()).hexdigest()[:20]
    return f"sc_{h}.mp3"


class TTSEngine(ABC):
    def __init__(self, audio_dir: Path) -> None:
        self.audio_dir = audio_dir
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def _filename(self, text: str, speed: float) -> str: ...

    def count_pending(self, items: list[tuple[str, float]]) -> int:
        return sum(
            1 for text, speed in items
            if not (self.audio_dir / self._filename(text, speed)).exists()
        )

    @abstractmethod
    async def synthesize_batch(
        self,
        items: list[tuple[str, float]],
        on_item_done: Callable[[int], None] | None = None,
    ) -> list[str]: ...

    async def synthesize(self, text: str, speed: float = 1.0) -> str:
        return (await self.synthesize_batch([(text, speed)]))[0]

    def full_path(self, filename: str) -> Path:
        return self.audio_dir / filename


class EdgeTTSEngine(TTSEngine):
    """Microsoft Edge neural TTS — free cloud service, no model download."""

    DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"

    def __init__(self, audio_dir: Path, voice: str = DEFAULT_VOICE) -> None:
        super().__init__(audio_dir)
        self.voice = voice

    def _filename(self, text: str, speed: float) -> str:
        return _cache_filename(text, self.voice, speed)

    async def _synth_one(self, text: str, speed: float, out: Path) -> None:
        import edge_tts  # type: ignore[import-untyped]
        rate = f"{int((speed - 1.0) * 100):+d}%"
        await edge_tts.Communicate(text, self.voice, rate=rate).save(str(out))

    async def synthesize_batch(
        self,
        items: list[tuple[str, float]],
        on_item_done: Callable[[int], None] | None = None,
    ) -> list[str]:
        filenames = [self._filename(text, speed) for text, speed in items]
        todo = [i for i, fn in enumerate(filenames)
                if not (self.audio_dir / fn).exists()]
        if not todo:
            return filenames

        sem = asyncio.Semaphore(5)

        async def do_one(i: int) -> None:
            async with sem:
                await self._synth_one(items[i][0], items[i][1], self.audio_dir / filenames[i])
            if on_item_done:
                on_item_done(1)

        await asyncio.gather(*[do_one(i) for i in todo])
        return filenames
