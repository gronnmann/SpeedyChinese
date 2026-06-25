from __future__ import annotations

import hashlib
from pathlib import Path

import genanki

from speedychinese.models import CardType, Word, WordCard

_CSS = """
.card {
    font-family: "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 20px;
    text-align: center;
    color: #2c3e50;
    background: #fafafa;
    padding: 30px 20px;
    line-height: 1.6;
}
.hanzi {
    font-size: 52px;
    color: #c0392b;
    margin: 16px 0;
    letter-spacing: 4px;
}
.pinyin {
    font-size: 22px;
    color: #2980b9;
    margin: 8px 0;
}
.english {
    font-size: 20px;
    color: #555;
    margin: 12px 0;
}
.target-info {
    margin-top: 16px;
    font-size: 16px;
    color: #888;
    border-top: 1px solid #eee;
    padding-top: 8px;
}
.target-word {
    background: #ffeaa7;
    padding: 2px 6px;
    border-radius: 4px;
    font-weight: bold;
    color: #2c3e50;
}
.instruction {
    font-size: 16px;
    color: #888;
    margin-bottom: 20px;
}
.slow-label {
    font-size: 13px;
    color: #aaa;
    margin-top: 4px;
}
hr { border: none; border-top: 1px solid #ddd; margin: 16px 0; }
"""

_BACK_COMMON = """
<div class="hanzi">{{Hanzi}}</div>
<div class="pinyin">{{Pinyin}}</div>
<div class="english">{{English}}</div>
<div class="target-info">
  <span class="target-word">{{TargetWord}}</span>&nbsp;
  {{TargetWordPinyin}} — {{TargetWordEnglish}}
</div>
{{#Audio}}<div style="margin-top:12px">{{Audio}}</div>{{/Audio}}
"""

_TEMPLATES: dict[CardType, dict[str, str]] = {
    CardType.reading: {
        "name": "Reading → Translation",
        "qfmt": (
            '<div class="hanzi">{{Hanzi}}</div>\n'
            "{{#FrontPinyin}}"
            '<div class="pinyin">{{FrontPinyin}}</div>'
            "{{/FrontPinyin}}"
        ),
        "afmt": "{{FrontSide}}\n<hr>\n" + _BACK_COMMON,
    },
    CardType.listening: {
        "name": "Listening",
        "qfmt": (
            '<div class="instruction">🎧 Listen and translate:</div>\n'
            "{{#Audio}}<div>{{Audio}}</div>{{/Audio}}\n"
            "{{#AudioSlow}}"
            '<div>{{AudioSlow}}</div>'
            '<div class="slow-label">⬆ slow version</div>'
            "{{/AudioSlow}}"
        ),
        "afmt": "{{FrontSide}}\n<hr>\n" + _BACK_COMMON,
    },
    CardType.production: {
        "name": "Production (EN → ZH)",
        "qfmt": (
            '<div class="english">{{English}}</div>\n'
            '<div class="target-info" style="margin-top:20px">'
            'Focus word: <span class="target-word">{{TargetWord}}</span>'
            " ({{TargetWordPinyin}})</div>"
        ),
        "afmt": "{{FrontSide}}\n<hr>\n" + _BACK_COMMON,
    },
}

_FIELDS = [
    {"name": "Hanzi"},
    {"name": "Pinyin"},
    {"name": "English"},
    {"name": "TargetWord"},
    {"name": "TargetWordPinyin"},
    {"name": "TargetWordEnglish"},
    {"name": "Audio"},       # [sound:file.mp3] or empty
    {"name": "AudioSlow"},   # [sound:file_slow.mp3] or empty
    {"name": "FrontPinyin"}, # = Pinyin if --front-pinyin, else empty
]


def _stable_id(seed: str, bits: int = 31) -> int:
    return int(hashlib.md5(seed.encode()).hexdigest()[:16], 16) % (2**bits - 1)


def _display_word(word: Word, traditional: bool) -> str:
    return word.traditional if traditional else word.simplified


def build_anki_package(
    cards: list[WordCard],
    deck_name: str,
    output_path: Path,
    card_types: list[CardType],
    front_pinyin: bool,
    traditional: bool,
    audio_dir: Path | None = None,
) -> int:
    """Build and write an .apkg file. Returns the number of notes created."""
    templates = [
        {
            "name": _TEMPLATES[ct]["name"],
            "qfmt": _TEMPLATES[ct]["qfmt"],
            "afmt": _TEMPLATES[ct]["afmt"],
        }
        for ct in card_types
    ]

    type_sig = "|".join(sorted(t.value for t in card_types))
    model_id = _stable_id(f"speedychinese-v1|{type_sig}|fp={front_pinyin}")
    model = genanki.Model(
        model_id=model_id,
        name="SpeedyChinese Sentence",
        fields=_FIELDS,
        templates=templates,
        css=_CSS,
    )

    deck = genanki.Deck(deck_id=_stable_id(deck_name), name=deck_name)
    media_paths: list[str] = []
    note_count = 0

    for card in cards:
        word = card.word
        word_display = _display_word(word, traditional)
        word_pinyin = word.pinyin
        word_english = word.english

        for idx, sentence in enumerate(card.sentences):
            audio_tag = f"[sound:{sentence.audio_file}]" if sentence.audio_file else ""
            audio_slow_tag = f"[sound:{sentence.audio_slow_file}]" if sentence.audio_slow_file else ""

            note = genanki.Note(
                model=model,
                guid=genanki.guid_for(word.simplified, idx, "speedychinese-v1"),
                fields=[
                    sentence.hanzi,
                    sentence.pinyin,
                    sentence.english,
                    word_display,
                    word_pinyin,
                    word_english,
                    audio_tag,
                    audio_slow_tag,
                    sentence.pinyin if front_pinyin else "",
                ],
            )
            deck.add_note(note)
            note_count += 1

            if audio_dir and sentence.audio_file:
                p = str(audio_dir / sentence.audio_file)
                if p not in media_paths:
                    media_paths.append(p)
            if audio_dir and sentence.audio_slow_file:
                p = str(audio_dir / sentence.audio_slow_file)
                if p not in media_paths:
                    media_paths.append(p)

    package = genanki.Package(deck)
    package.media_files = media_paths
    package.write_to_file(str(output_path))
    return note_count
