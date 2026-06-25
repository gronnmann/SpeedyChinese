from pathlib import Path

import pytest

from speedychinese.data_loader import DataLoader

DATASOURCES = Path(__file__).parent.parent / "datasources"


@pytest.fixture
def loader() -> DataLoader:
    return DataLoader(DATASOURCES)


def test_loads_hsk1_words(loader: DataLoader) -> None:
    words = loader.load_words(1)
    assert len(words) > 400
    # Verify column parsing: simplified should be Chinese chars, not a digit
    for w in words[:10]:
        assert not w.traditional.isdigit(), f"traditional looks like ID: {w.traditional!r}"
        assert not w.simplified.isdigit(), f"simplified looks like ID: {w.simplified!r}"
        assert w.hsk_level == 1
        assert w.pinyin
        assert w.english


def test_cumulative_words_are_superset(loader: DataLoader) -> None:
    level1 = loader.load_words(1)
    cumulative = loader.load_all_words_up_to_level(2)
    assert len(cumulative) > len(level1)


def test_loads_grammar_rules(loader: DataLoader) -> None:
    rules = loader.load_grammar_rules(1)
    assert len(rules) > 5
    for r in rules[:5]:
        assert r.description.startswith("【")
        assert r.hsk_level == 1
        assert len(r.examples) > 0


def test_word_fields(loader: DataLoader) -> None:
    words = loader.load_words(1)
    w = words[0]
    # 爱 (simplified) should be first word
    assert w.simplified == "爱"
    assert w.traditional == "愛"
    assert "ài" in w.pinyin
