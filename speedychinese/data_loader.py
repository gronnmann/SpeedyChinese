from __future__ import annotations

import csv
from pathlib import Path

from speedychinese.models import GrammarRule, Word


class DataLoader:
    def __init__(self, datasources_path: str | Path = "datasources") -> None:
        self.datasources_path = Path(datasources_path)
        self._words_cache: dict[int, list[Word]] = {}
        self._grammar_cache: dict[int, list[GrammarRule]] = {}

    def _level_filename(self, hsk_level: int) -> str:
        return f"HSK {hsk_level}" if hsk_level <= 6 else "HSK 7-9"

    def load_words(self, hsk_level: int) -> list[Word]:
        if hsk_level in self._words_cache:
            return self._words_cache[hsk_level]

        path = self.datasources_path / "words" / (self._level_filename(hsk_level) + ".tsv")
        words: list[Word] = []

        with open(path, encoding="utf-8") as f:
            reader = csv.reader(f, delimiter="\t")
            for row in reader:
                if len(row) >= 4:
                    words.append(Word(
                        traditional=row[0],
                        simplified=row[1],
                        pinyin=row[2],
                        english=row[3],
                        hsk_level=hsk_level,
                    ))

        self._words_cache[hsk_level] = words
        return words

    def load_all_words_up_to_level(self, hsk_level: int) -> list[Word]:
        """Cumulative vocabulary HSK 1 through hsk_level (used for allowed-vocab context)."""
        all_words: list[Word] = []
        for level in range(1, hsk_level + 1):
            all_words.extend(self.load_words(level))
        return all_words

    def load_grammar_rules(self, hsk_level: int) -> list[GrammarRule]:
        if hsk_level in self._grammar_cache:
            return self._grammar_cache[hsk_level]

        path = self.datasources_path / "grammar-rules" / (self._level_filename(hsk_level) + ".txt")
        rules: list[GrammarRule] = []

        current_category = ""
        current_description = ""
        current_examples: list[str] = []

        def flush() -> None:
            if current_description and current_examples:
                rules.append(GrammarRule(
                    hsk_level=hsk_level,
                    category=current_category,
                    description=current_description,
                    examples=list(current_examples),
                ))

        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    flush()
                    current_description = ""
                    current_examples = []
                    continue
                if line.startswith("A."):
                    current_category = line
                elif line.startswith("【"):
                    flush()
                    current_description = line
                    current_examples = []
                elif current_description:
                    current_examples.append(line)

        flush()
        self._grammar_cache[hsk_level] = rules
        return rules
