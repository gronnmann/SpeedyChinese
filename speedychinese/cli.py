from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.progress import BarColumn, MofNCompleteColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn

from speedychinese.anki_export import build_anki_package
from speedychinese.cache import SentenceCache
from speedychinese.data_loader import DataLoader
from speedychinese.llm_client import LLMClient
from speedychinese.models import CardType, Sentence, Word, WordCard
from speedychinese.pinyin_util import to_pinyin
from speedychinese.sentence_generator import SentenceGenerator
from speedychinese.tts import EdgeTTSEngine

app = typer.Typer(
    name="speedychinese",
    help="Generate Chinese HSK flashcard Anki decks with LLM-created example sentences and TTS audio.",
    no_args_is_help=True,
)
console = Console()

_DEFAULT_CACHE_DIR = Path.home() / ".speedychinese" / "cache"
_DEFAULT_AUDIO_DIR = Path.home() / ".speedychinese" / "audio"
_DEFAULT_MODEL = "qwen/qwen-2.5-72b-instruct"


async def _generate_pipeline(
    hsk_level: int,
    n: int,
    model: str,
    card_types: list[CardType],
    front_pinyin: bool,
    slow_audio: bool,
    slow_speed: float,
    output: Path,
    deck_name: str,
    max_words: int | None,
    traditional: bool,
    voice: str,
    no_audio: bool,
    api_key: str | None,
    max_connections: int,
    llm_batch_size: int,
    datasources: Path,
    cache_dir: Path,
    audio_dir: Path,
) -> None:
    loader = DataLoader(datasources)

    console.print(f"[bold]Loading HSK {hsk_level} data...[/bold]")
    target_words = loader.load_words(hsk_level)
    cumulative_words = loader.load_all_words_up_to_level(hsk_level)
    grammar_rules = loader.load_grammar_rules(hsk_level)

    if max_words:
        target_words = target_words[:max_words]

    console.print(
        f"  {len(target_words)} target words  |  "
        f"{len(cumulative_words)} cumulative vocab  |  "
        f"{len(grammar_rules)} grammar rules"
    )

    llm = LLMClient(api_key=api_key, model=model)
    cache = SentenceCache(cache_dir)
    generator = SentenceGenerator(llm, cache)

    progress = Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
    )

    # ── Phase 1: sentence generation (batched) ──────────────────────────────
    batches = [
        target_words[i : i + llm_batch_size]
        for i in range(0, len(target_words), llm_batch_size)
    ]
    sem = asyncio.Semaphore(max_connections)
    word_cards: list[WordCard] = []

    with progress:
        task = progress.add_task(
            f"Generating sentences ({len(target_words)} words, {len(batches)} batches)...",
            total=len(target_words),
        )

        async def process_batch(batch: list[Word]) -> list[WordCard]:
            async with sem:
                batch_sentences = await generator.generate_batch(
                    batch, cumulative_words, grammar_rules, n
                )
            progress.advance(task, len(batch))
            return [
                WordCard(
                    word=word,
                    sentences=[
                        Sentence(hanzi=s.hanzi, pinyin=to_pinyin(s.hanzi), english=s.english)
                        for s in sentences
                    ],
                )
                for word, sentences in zip(batch, batch_sentences)
            ]

        batch_results = await asyncio.gather(*[process_batch(b) for b in batches])
        word_cards = [card for batch_result in batch_results for card in batch_result]

    total_sentences = sum(len(c.sentences) for c in word_cards)
    console.print(f"[green]✓[/green] Generated {total_sentences} sentences.")

    # ── Traditional character conversion ────────────────────────────────────
    if traditional:
        try:
            import opencc  # type: ignore[import-untyped]
            converter = opencc.OpenCC("s2t")
            for card in word_cards:
                for s in card.sentences:
                    s.hanzi = converter.convert(s.hanzi)
                    s.pinyin = to_pinyin(s.hanzi)
        except ImportError:
            console.print("[yellow]Warning:[/yellow] opencc-python-reimplemented not installed; skipping traditional conversion.")

    # ── Phase 2: TTS ─────────────────────────────────────────────────────────
    resolved_audio_dir: Path | None = audio_dir
    if not no_audio:
        engine = EdgeTTSEngine(audio_dir=audio_dir, voice=voice)

        all_items: list[tuple[str, float]] = []
        refs: list[tuple[Sentence, str]] = []

        for card in word_cards:
            for s in card.sentences:
                all_items.append((s.hanzi, 1.0))
                refs.append((s, "audio_file"))
                if slow_audio:
                    all_items.append((s.hanzi, slow_speed))
                    refs.append((s, "audio_slow_file"))

        pending = engine.count_pending(all_items)
        cached = len(all_items) - pending
        label = f"Synthesizing {pending} audio clips" + (f" ({cached} cached)" if cached else "") + "..."

        audio_progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            TimeRemainingColumn(),
            console=console,
        )
        with audio_progress:
            audio_task = audio_progress.add_task(label, total=pending or 1)

            def on_done(n: int) -> None:
                audio_progress.advance(audio_task, n)

            filenames = await engine.synthesize_batch(all_items, on_item_done=on_done)

        for (sentence, field), filename in zip(refs, filenames):
            setattr(sentence, field, filename)

        console.print(f"[green]✓[/green] Audio ready ({len(all_items)} clips).")
    else:
        resolved_audio_dir = None

    # ── Phase 3: build Anki package ─────────────────────────────────────────
    console.print("Building Anki deck...")
    note_count = build_anki_package(
        cards=word_cards,
        deck_name=deck_name,
        output_path=output,
        card_types=card_types,
        front_pinyin=front_pinyin,
        traditional=traditional,
        audio_dir=resolved_audio_dir,
    )

    cards_per_note = len(card_types)
    console.print(
        f"\n[bold green]✓ Done![/bold green] "
        f"{note_count} notes × {cards_per_note} card type(s) = "
        f"[bold]{note_count * cards_per_note} cards[/bold] → [cyan]{output}[/cyan]"
    )


@app.command()
def generate(
    hsk_level: Annotated[int, typer.Option("--hsk-level", "-l", help="HSK level (1–9).", min=1, max=9)],
    sentences_per_word: Annotated[int, typer.Option("--sentences-per-word", "-n", help="Example sentences per word.", min=1)] = 2,
    model: Annotated[str, typer.Option("--model", "-m", help="OpenRouter model ID.", envvar="OPENROUTER_MODEL")] = _DEFAULT_MODEL,
    card_type: Annotated[list[CardType] | None, typer.Option("--card-type", "-t", help="Card type(s): reading, listening, production. Repeat for multiple. Default: all.")] = None,
    front_pinyin: Annotated[bool, typer.Option("--front-pinyin/--no-front-pinyin", help="Show pinyin on the front of reading cards.")] = False,
    slow_audio: Annotated[bool, typer.Option("--slow-audio/--no-slow-audio", help="Generate a slow-speed audio clip per sentence.")] = False,
    slow_speed: Annotated[float, typer.Option("--slow-speed", help="Speed for slow audio (0.3–0.9).", min=0.3, max=0.9)] = 0.7,
    output: Annotated[Path, typer.Option("--output", "-o", help="Output .apkg file.")] = Path("deck.apkg"),
    deck_name: Annotated[str | None, typer.Option("--deck-name", help="Anki deck name.")] = None,
    max_words: Annotated[int | None, typer.Option("--max-words", help="Cap number of words (for testing).")] = None,
    traditional: Annotated[bool, typer.Option("--traditional/--simplified", help="Use traditional characters.")] = False,
    voice: Annotated[str, typer.Option("--voice", help="Edge TTS voice name (run 'speedychinese voices' to list).")] = EdgeTTSEngine.DEFAULT_VOICE,
    no_audio: Annotated[bool, typer.Option("--no-audio", help="Skip audio (text-only deck).")] = False,
    api_key: Annotated[str | None, typer.Option("--api-key", help="OpenRouter API key.", envvar="OPENROUTER_API_KEY")] = None,
    max_connections: Annotated[int, typer.Option("--max-connections", help="Max concurrent LLM batch requests.")] = 5,
    llm_batch_size: Annotated[int, typer.Option("--llm-batch-size", help="Words per LLM call (larger = fewer API calls).", min=1)] = 10,
    datasources: Annotated[Path, typer.Option("--datasources", help="Path to datasources directory.")] = Path("datasources"),
    cache_dir: Annotated[Path, typer.Option("--cache-dir", help="Sentence cache directory.")] = _DEFAULT_CACHE_DIR,
    audio_dir: Annotated[Path, typer.Option("--audio-dir", help="Audio cache directory.")] = _DEFAULT_AUDIO_DIR,
) -> None:
    """Generate an Anki flashcard deck for the given HSK level."""
    resolved_card_types = card_type if card_type else list(CardType)
    resolved_deck_name = deck_name or f"SpeedyChinese HSK {hsk_level}"

    audio_info = (
        "no audio"
        if no_audio
        else f"voice: {voice}" + (f"  |  slow @{slow_speed}x" if slow_audio else "")
    )
    console.print(
        f"\n[bold]SpeedyChinese[/bold] — HSK {hsk_level}  |  "
        f"model: {model}  |  "
        f"{sentences_per_word} sentences/word  |  "
        f"cards: {', '.join(t.value for t in resolved_card_types)}"
        + ("  |  traditional" if traditional else "")
        + f"  |  {audio_info}"
    )

    asyncio.run(_generate_pipeline(
        hsk_level=hsk_level,
        n=sentences_per_word,
        model=model,
        card_types=resolved_card_types,
        front_pinyin=front_pinyin,
        slow_audio=slow_audio,
        slow_speed=slow_speed,
        output=output,
        deck_name=resolved_deck_name,
        max_words=max_words,
        traditional=traditional,
        voice=voice,
        no_audio=no_audio,
        api_key=api_key,
        max_connections=max_connections,
        llm_batch_size=llm_batch_size,
        datasources=datasources,
        cache_dir=cache_dir,
        audio_dir=audio_dir,
    ))


@app.command()
def voices() -> None:
    """List available Chinese neural voices for Edge TTS."""
    import asyncio as _asyncio
    import edge_tts  # type: ignore[import-untyped]

    async def _list() -> None:
        all_voices = await edge_tts.list_voices()
        zh_voices = [v for v in all_voices if v["Locale"].startswith("zh-")]
        for v in zh_voices:
            console.print(f"  {v['ShortName']:<35} {v['Gender']:<8} {v['Locale']}")
        console.print(f"\n  Default: [cyan]{EdgeTTSEngine.DEFAULT_VOICE}[/cyan]")
        console.print(f"  Use: [cyan]--voice zh-TW-HsiaoChenNeural[/cyan]")

    _asyncio.run(_list())
