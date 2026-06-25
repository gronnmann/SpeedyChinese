from pathlib import Path

import pytest

from speedychinese.anki_export import build_anki_package
from speedychinese.models import CardType, Sentence, Word, WordCard


def _make_card(simplified: str, traditional: str, hsk: int) -> WordCard:
    word = Word(simplified=simplified, traditional=traditional, pinyin="nǐ hǎo", english="hello", hsk_level=hsk)
    sentences = [
        Sentence(hanzi="你好，朋友。", pinyin="nǐ hǎo , péng yǒu 。", english="Hello, friend."),
        Sentence(hanzi="我很好。", pinyin="wǒ hěn hǎo 。", english="I am fine."),
    ]
    return WordCard(word=word, sentences=sentences)


def test_build_all_card_types(tmp_path: Path) -> None:
    cards = [_make_card("你好", "你好", 1)]
    out = tmp_path / "test.apkg"
    note_count = build_anki_package(
        cards=cards,
        deck_name="Test Deck",
        output_path=out,
        card_types=list(CardType),
        front_pinyin=False,
        traditional=False,
    )
    assert out.exists()
    assert note_count == 2  # 2 sentences = 2 notes


def test_build_single_card_type(tmp_path: Path) -> None:
    cards = [_make_card("爱", "愛", 1)]
    out = tmp_path / "reading.apkg"
    note_count = build_anki_package(
        cards=cards,
        deck_name="Reading Only",
        output_path=out,
        card_types=[CardType.reading],
        front_pinyin=True,
        traditional=False,
    )
    assert out.exists()
    assert note_count == 2


def test_stable_ids_across_calls(tmp_path: Path) -> None:
    cards = [_make_card("好", "好", 1)]
    a = tmp_path / "a.apkg"
    b = tmp_path / "b.apkg"
    build_anki_package(cards=cards, deck_name="Stable Test", output_path=a,
                       card_types=[CardType.reading], front_pinyin=False, traditional=False)
    build_anki_package(cards=cards, deck_name="Stable Test", output_path=b,
                       card_types=[CardType.reading], front_pinyin=False, traditional=False)
    assert a.stat().st_size == b.stat().st_size
