from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict


class CardType(str, Enum):
    reading = "reading"
    listening = "listening"
    production = "production"


class Word(BaseModel):
    traditional: str
    simplified: str
    pinyin: str
    english: str
    hsk_level: int


class GrammarRule(BaseModel):
    hsk_level: int
    category: str
    description: str
    examples: list[str]


class GeneratedSentence(BaseModel):
    hanzi: str
    english: str


class SentencesResponse(BaseModel):
    sentences: list[GeneratedSentence]


class WordSentencesResult(BaseModel):
    word: str
    sentences: list[GeneratedSentence]


class BatchSentencesResponse(BaseModel):
    results: list[WordSentencesResult]


class Sentence(BaseModel):
    model_config = ConfigDict(frozen=False)

    hanzi: str
    pinyin: str
    english: str
    audio_file: str | None = None
    audio_slow_file: str | None = None


class WordCard(BaseModel):
    model_config = ConfigDict(frozen=False)

    word: Word
    sentences: list[Sentence]
