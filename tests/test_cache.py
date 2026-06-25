from pathlib import Path

import pytest

from speedychinese.cache import SentenceCache
from speedychinese.models import GeneratedSentence


def test_cache_miss_then_hit(tmp_path: Path) -> None:
    cache = SentenceCache(tmp_path)
    assert cache.get("爱", 1, "qwen/qwen-turbo", 2) is None

    sentences = [
        GeneratedSentence(hanzi="我爱你。", english="I love you."),
        GeneratedSentence(hanzi="他爱学中文。", english="He loves learning Chinese."),
    ]
    cache.set("爱", 1, "qwen/qwen-turbo", 2, sentences)

    result = cache.get("爱", 1, "qwen/qwen-turbo", 2)
    assert result is not None
    assert len(result) == 2
    assert result[0].hanzi == "我爱你。"


def test_cache_persists_to_disk(tmp_path: Path) -> None:
    cache1 = SentenceCache(tmp_path)
    sentences = [GeneratedSentence(hanzi="你好。", english="Hello.")]
    cache1.set("你好", 1, "model-x", 1, sentences)

    cache2 = SentenceCache(tmp_path)
    result = cache2.get("你好", 1, "model-x", 1)
    assert result is not None
    assert result[0].hanzi == "你好。"


def test_cache_key_includes_model_and_n(tmp_path: Path) -> None:
    cache = SentenceCache(tmp_path)
    sentences = [GeneratedSentence(hanzi="爱。", english="Love.")]
    cache.set("爱", 1, "model-a", 1, sentences)

    assert cache.get("爱", 1, "model-b", 1) is None
    assert cache.get("爱", 1, "model-a", 2) is None
    assert cache.get("爱", 1, "model-a", 1) is not None
