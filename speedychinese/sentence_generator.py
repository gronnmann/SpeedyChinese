from __future__ import annotations

import asyncio
import random

from speedychinese.cache import SentenceCache
from speedychinese.llm_client import LLMClient
from speedychinese.models import (
    BatchSentencesResponse,
    GeneratedSentence,
    GrammarRule,
    SentencesResponse,
    Word,
)

_SYSTEM_PROMPT = (
    "You are an expert Chinese language teacher creating HSK flashcard example sentences. "
    "Generate natural, clear sentences in Simplified Chinese that help students understand "
    "and remember vocabulary. Sentences must be grammatically correct and use only vocabulary "
    "appropriate for the specified HSK level."
)


def _build_prompt(word: Word, level_words: list[Word], grammar_rules: list[GrammarRule], n: int) -> str:
    vocab_sample = ", ".join(w.simplified for w in level_words[:400])
    grammar_sample = random.sample(grammar_rules, min(8, len(grammar_rules))) if grammar_rules else []
    grammar_lines = "\n".join(
        f"  • {r.description}" + (f" 例：{r.examples[0]}" if r.examples else "")
        for r in grammar_sample
    )
    return (
        f"Create exactly {n} example sentence(s) in Simplified Chinese for this HSK {word.hsk_level} word:\n\n"
        f"  Word: {word.simplified}  ({word.pinyin})  —  {word.english}\n\n"
        f"Requirements:\n"
        f"  1. Each sentence MUST use the target word {word.simplified} naturally.\n"
        f"  2. Use ONLY vocabulary from HSK levels 1 through {word.hsk_level}.\n"
        f"  3. Sentences should be 8–20 characters and vary in structure.\n"
        f"  4. Write in Simplified Chinese characters only.\n\n"
        f"Reference vocabulary from HSK {word.hsk_level} (subset of allowed words):\n{vocab_sample}\n\n"
        + (f"Grammar patterns for HSK {word.hsk_level}:\n{grammar_lines}\n\n" if grammar_lines else "")
        + f"Return ONLY valid JSON:\n"
        f'{{"sentences": [{{"hanzi": "...", "english": "..."}}, ...]}}'
    )


def _build_batch_prompt(
    words: list[Word], level_words: list[Word], grammar_rules: list[GrammarRule], n: int
) -> str:
    level = words[0].hsk_level
    vocab_sample = ", ".join(w.simplified for w in level_words[:400])
    grammar_sample = random.sample(grammar_rules, min(8, len(grammar_rules))) if grammar_rules else []
    grammar_lines = "\n".join(
        f"  • {r.description}" + (f" 例：{r.examples[0]}" if r.examples else "")
        for r in grammar_sample
    )
    word_list = "\n".join(
        f"  {i + 1}. {w.simplified}  ({w.pinyin})  —  {w.english}"
        for i, w in enumerate(words)
    )
    return (
        f"Create exactly {n} example sentence(s) in Simplified Chinese for EACH of these "
        f"HSK {level} words:\n\n"
        f"{word_list}\n\n"
        f"Requirements:\n"
        f"  1. Every sentence MUST use its own target word naturally.\n"
        f"  2. Use ONLY vocabulary from HSK levels 1 through {level}.\n"
        f"  3. Sentences should be 8–20 characters and vary in structure.\n"
        f"  4. Write in Simplified Chinese characters only.\n"
        f"  5. Return results for ALL {len(words)} words listed above.\n\n"
        f"Reference vocabulary from HSK {level} (subset of allowed words):\n{vocab_sample}\n\n"
        + (f"Grammar patterns for HSK {level}:\n{grammar_lines}\n\n" if grammar_lines else "")
        + f'Return ONLY valid JSON:\n'
        f'{{"results": [{{"word": "CHARACTER", "sentences": [{{"hanzi": "...", "english": "..."}}]}}, ...]}}'
    )


class SentenceGenerator:
    def __init__(self, client: LLMClient, cache: SentenceCache) -> None:
        self._client = client
        self._cache = cache

    async def generate_batch(
        self,
        words: list[Word],
        level_words: list[Word],
        grammar_rules: list[GrammarRule],
        n: int,
    ) -> list[list[GeneratedSentence]]:
        """Generate sentences for multiple words in a single LLM call.

        Cache hits are served immediately; only uncached words are sent to the API.
        Returns one sentence list per input word, in the same order.
        """
        results: list[list[GeneratedSentence] | None] = [None] * len(words)
        uncached_idx: list[int] = []

        for i, word in enumerate(words):
            cached = self._cache.get(word.simplified, word.hsk_level, self._client.model, n)
            if cached is not None:
                results[i] = cached
            else:
                uncached_idx.append(i)

        if uncached_idx:
            uncached_words = [words[i] for i in uncached_idx]
            prompt = _build_batch_prompt(uncached_words, level_words, grammar_rules, n)
            response = await asyncio.to_thread(
                self._client.generate_structured,
                system_prompt=_SYSTEM_PROMPT,
                user_prompt=prompt,
                response_model=BatchSentencesResponse,
                temperature=0.8,
                max_tokens=400 * n * len(uncached_words),
            )
            result_map = {r.word: r.sentences[:n] for r in response.results}
            for i, word in zip(uncached_idx, uncached_words):
                sentences = result_map.get(word.simplified, [])
                results[i] = sentences
                if sentences:
                    self._cache.set(word.simplified, word.hsk_level, self._client.model, n, sentences)

        return [r if r is not None else [] for r in results]

    async def generate(
        self,
        word: Word,
        level_words: list[Word],
        grammar_rules: list[GrammarRule],
        n: int,
    ) -> list[GeneratedSentence]:
        """Single-word generation using a focused single-word prompt."""
        cached = self._cache.get(word.simplified, word.hsk_level, self._client.model, n)
        if cached is not None:
            return cached

        prompt = _build_prompt(word, level_words, grammar_rules, n)
        response = await asyncio.to_thread(
            self._client.generate_structured,
            system_prompt=_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_model=SentencesResponse,
            temperature=0.8,
            max_tokens=300 * n,
        )
        sentences = response.sentences[:n]
        self._cache.set(word.simplified, word.hsk_level, self._client.model, n, sentences)
        return sentences
