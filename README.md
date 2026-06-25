# SpeedyChinese — Chinese HSK Flashcard Generator

Generate ready-to-import Anki decks for any HSK level. SpeedyChinese uses an AI language model to write real example sentences for every word, then synthesises audio so you can practise listening too — all with a single command.

---

## What it does

For every word in an HSK level, SpeedyChinese:

1. **Asks an AI to write example sentences** — natural, contextually correct sentences that use only vocabulary you already know (HSK 1 through your target level)
2. **Adds pinyin** — computed locally, instant, no extra AI call needed
3. **Records audio** — synthesises MP3 pronunciation of each sentence using [Microsoft Edge TTS](https://github.com/rany2/edge-tts) (free cloud neural voices, no API key needed)
4. **Exports an Anki deck** — a `.apkg` file you double-click to import, with up to three card types per word:

| Card type | Front | Back |
|-----------|-------|------|
| **Reading → Translation** | Chinese sentence (pinyin optional) | Pinyin + English + audio |
| **Listening** | Audio recording | Chinese sentence + pinyin + English |
| **Production** | English sentence | Chinese + pinyin + audio |

You can enable any combination of card types. The default is all three — a complete practice deck.

---

## Quick start

```bash
# 1. Install dependencies (requires Python 3.11+ and uv — see Installation below)
uv sync

# 2. Set your OpenRouter API key
export OPENROUTER_API_KEY="sk-or-..."      # Mac / Linux

# 3. Generate an HSK 1 deck (all card types, audio included)
uv run speedychinese generate --hsk-level 1
```

This creates `deck.apkg` in your current folder. Double-click it to import into Anki.

---

## Installation

### Step 1 — Install Python and uv

SpeedyChinese requires **Python 3.11 or newer** and **uv** (a fast Python package manager).

**Check if you already have them:**
```bash
python3 --version   # should say 3.11 or higher
uv --version
```

**Install uv if you don't have it:**

Mac / Linux:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows (PowerShell):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

> Python itself will be downloaded automatically by uv if needed — you don't need to install it separately.

### Step 2 — Get SpeedyChinese

```bash
git clone https://github.com/yourusername/SpeedyChinese.git
cd SpeedyChinese
uv sync
```

This installs all dependencies into an isolated environment. Nothing is installed globally.

### Step 3 — Get an OpenRouter API key

SpeedyChinese uses [OpenRouter](https://openrouter.ai) to call AI language models for sentence generation. OpenRouter is free to sign up for and the models used here are very cheap (typically a fraction of a cent per word).

1. Go to [openrouter.ai](https://openrouter.ai) and create a free account
2. Go to **Keys** and create a new API key
3. Copy the key — it starts with `sk-or-`

### Step 4 — Set your API key

**Option A — `.env` file (recommended, survives terminal restarts)**

Create a file called `.env` in the SpeedyChinese folder:

```
OPENROUTER_API_KEY=sk-or-your-key-here
```

Then add `--env-file .env` when you run commands:

```bash
uv run --env-file .env speedychinese generate --hsk-level 1
```

**Option B — environment variable in your terminal**

Mac / Linux:
```bash
export OPENROUTER_API_KEY="sk-or-your-key-here"
uv run speedychinese generate --hsk-level 1
```

Windows (Command Prompt):
```bat
set OPENROUTER_API_KEY=sk-or-your-key-here
uv run speedychinese generate --hsk-level 1
```

Windows (PowerShell):
```powershell
$env:OPENROUTER_API_KEY="sk-or-your-key-here"
uv run speedychinese generate --hsk-level 1
```

> The `export` / `set` approach only lasts for your current terminal window. The `.env` file persists across sessions and is easier for everyday use.

### Running commands

After `uv sync`, always prefix commands with `uv run` from inside the SpeedyChinese folder:

```bash
# Correct — run from the SpeedyChinese folder
uv run speedychinese generate --hsk-level 1

# This will NOT work unless you've installed it globally
speedychinese generate --hsk-level 1
```

> Want to skip `uv run` every time? Install globally once with `uv tool install .` from inside the folder.

---

## Usage

> All examples below use `uv run speedychinese`. If you set up a `.env` file, add `--env-file .env` after `uv run` (e.g. `uv run --env-file .env speedychinese generate ...`).

### Generate a deck

```bash
# HSK 1 — all card types, audio on (default)
uv run speedychinese generate --hsk-level 1

# HSK 2 — custom output file
uv run speedychinese generate --hsk-level 2 -o hsk2_deck.apkg

# HSK 3 — 3 sentences per word instead of 2
uv run speedychinese generate --hsk-level 3 --sentences-per-word 3

# Reading cards only, pinyin shown on the front
uv run speedychinese generate --hsk-level 1 -t reading --front-pinyin

# Listening cards only, with a slow-speed version of each recording
uv run speedychinese generate --hsk-level 1 -t listening --slow-audio

# All card types but no audio (faster, text-only deck)
uv run speedychinese generate --hsk-level 1 --no-audio

# Traditional characters (e.g. for Taiwan / Hong Kong learners)
uv run speedychinese generate --hsk-level 1 --traditional

# Quick test — just 5 words, no audio
uv run speedychinese generate --hsk-level 1 --max-words 5 --no-audio
```

### Card types

You can mix and match card types using `--card-type` (or `-t`). Repeat the flag to add more:

```bash
# Reading and listening only (no production)
uv run speedychinese generate --hsk-level 1 -t reading -t listening

# Listening only
uv run speedychinese generate --hsk-level 1 -t listening

# All three (default — same as not specifying --card-type at all)
uv run speedychinese generate --hsk-level 1 -t reading -t listening -t production
```

### Importing into Anki

1. Open [Anki](https://apps.ankiweb.net) (free, available on Mac, Windows, Linux, iOS, Android)
2. Go to **File → Import**
3. Select the `.apkg` file SpeedyChinese created
4. Click **Import**

The deck appears in your collection. Each word produces one Anki note; the note generates a card for each card type you enabled.

Re-running SpeedyChinese for the same HSK level and importing again will **update** existing cards rather than creating duplicates, because note IDs are stable.

### Choose a voice

```bash
uv run speedychinese voices
```

This lists all available Chinese neural voices from Edge TTS. The default is `zh-CN-XiaoxiaoNeural`. To use a different one:

```bash
uv run speedychinese generate --hsk-level 1 --voice zh-TW-HsiaoChenNeural
```

---

## CLI reference

### `speedychinese generate`

| Flag | Default | Description |
|------|---------|-------------|
| `--hsk-level`, `-l` | *(required)* | HSK level to generate cards for (1–9) |
| `--sentences-per-word`, `-n` | `2` | Number of example sentences per word |
| `--model`, `-m` | `qwen/qwen-2.5-72b-instruct` | OpenRouter model ID (env: `OPENROUTER_MODEL`) |
| `--card-type`, `-t` | all three | Card type(s) to include — `reading`, `listening`, `production`. Repeat for multiple. |
| `--front-pinyin` / `--no-front-pinyin` | off | Show pinyin on the front of reading cards |
| `--slow-audio` / `--no-slow-audio` | off | Generate a slow-speed version of each audio clip |
| `--slow-speed` | `0.7` | Speed for slow audio (0.3–0.9, where 1.0 is normal) |
| `--output`, `-o` | `deck.apkg` | Output `.apkg` file path |
| `--deck-name` | `HanCards HSK {level}` | Anki deck name |
| `--max-words` | — | Limit the number of words processed (useful for testing) |
| `--traditional` / `--simplified` | simplified | Use traditional Chinese characters |
| `--voice` | `zh-CN-XiaoxiaoNeural` | Edge TTS voice name (run `speedychinese voices` to list) |
| `--no-audio` | off | Skip audio generation (text-only deck) |
| `--api-key` | `$OPENROUTER_API_KEY` | OpenRouter API key |
| `--max-connections` | `5` | Max concurrent LLM batch requests |
| `--llm-batch-size` | `10` | Words per LLM call (larger = fewer API calls) |
| `--datasources` | `datasources` | Path to the datasources directory |
| `--cache-dir` | `~/.speedychinese/cache` | Cache directory for generated sentences |
| `--audio-dir` | `~/.speedychinese/audio` | Cache directory for audio files |

### `speedychinese voices`

Lists all Chinese neural voices available for TTS. No flags needed.

---

## How it works

### Sentence generation

SpeedyChinese sends words to the AI in batches (default: 10 words per API call). Each batch shares the same vocabulary reference and grammar context, so the AI generates sentences for all words in the batch simultaneously — far fewer API roundtrips than one-call-per-word.

Each call provides:

- The target words (batch), with pinyin and English meanings
- A reference list of all vocabulary from HSK 1 through your target level
- A sample of grammar patterns from your target level

The AI returns `n` sentences per word (default: 2), each using that word naturally and only vocabulary you're supposed to know. Concurrent batches are processed in parallel (up to `--max-connections`, default 5).

### Pinyin

Pinyin is computed locally using [pypinyin](https://github.com/mozillazg/python-pinyin) — fast, free, and offline. No AI token is spent on it.

### Audio

Audio is synthesised using [Microsoft Edge TTS](https://github.com/rany2/edge-tts) — free neural voices from Microsoft, no API key or model download required. Requires an internet connection.

Up to 5 clips are synthesised concurrently, so large decks finish quickly.

**Slow audio** (`--slow-audio`): Edge TTS supports a `rate` parameter, so slow clips are requested directly from the service at the target speed — no extra processing needed.

**Audio files** are cached as MP3 in `~/.speedychinese/audio/`. Re-running for the same sentences skips synthesis entirely.

### Caching

Generated sentences are cached in `~/.speedychinese/cache/` as JSON files (one per HSK level). Audio is cached in `~/.speedychinese/audio/` as MP3 files. Running the same command twice skips all cached work — only new words or changed parameters trigger new API calls.

### Anki deck structure

Each word becomes one Anki **note** with these fields:

| Field | Contents |
|-------|----------|
| `Hanzi` | The example sentence in Chinese characters |
| `Pinyin` | Space-separated tone-marked pinyin |
| `English` | English translation of the sentence |
| `TargetWord` | The HSK word being studied |
| `TargetWordPinyin` | Pinyin of the target word |
| `TargetWordEnglish` | English definition of the target word |
| `Audio` | `[sound:file.mp3]` — normal-speed recording |
| `AudioSlow` | `[sound:file_slow.mp3]` — slow-speed recording (if enabled) |
| `FrontPinyin` | Pinyin shown on reading card fronts (if `--front-pinyin`) |

Each note generates one card per enabled card type (up to 3 cards per note).

---

## Project structure

```
speedychinese/
├── cli.py                  # Entry point — generate and voices commands
├── models.py               # Pydantic data models
├── data_loader.py          # Loads HSK word lists and grammar rules
├── llm_client.py           # OpenRouter / OpenAI SDK wrapper with retry logic
├── sentence_generator.py   # Async batch sentence generation
├── pinyin_util.py          # pypinyin wrapper
├── tts.py                  # Qwen3-TTS local engine (batched) + Edge TTS fallback
├── cache.py                # JSON cache for generated sentences
└── anki_export.py          # genanki Anki deck builder

datasources/
├── words/                  # HSK 1–9 vocabulary TSV files
└── grammar-rules/          # HSK 1–9 grammar rule descriptions

tests/                      # pytest test suite
```

---

## Running tests

```bash
uv run pytest
```

---

## Troubleshooting

**`OPENROUTER_API_KEY` not set error**
Make sure your API key is set (see [Installation](#step-4--set-your-api-key)). If using a `.env` file, don't forget `--env-file .env` in your command.

**Deck imports but no audio plays in Anki**
This can happen if Anki's media sync hasn't finished yet. Wait a moment and click the sync button. Also make sure you're not using `--no-audio` by accident.

**Audio synthesis fails or is very slow**
Edge TTS requires an internet connection. If you're offline or behind a restrictive firewall, use `--no-audio` to generate a text-only deck.

**Sentences feel unnatural or use wrong vocabulary**
Delete the sentence cache (`~/.speedychinese/cache/`) and re-run. You can also try a different `--model` or increase `--max-connections` for faster generation.

**Command not found: `speedychinese`**
Run with `uv run speedychinese` from inside the SpeedyChinese folder. Alternatively install globally with `uv tool install .`.

**`uv: command not found`**
Install uv — see [Installation Step 1](#step-1--install-python-and-uv).

---

## Acknowledgements

- [HSK Standards](https://www.chinesetest.cn) — official vocabulary and grammar frameworks (HSK 3.0)
- [pypinyin](https://github.com/mozillazg/python-pinyin) — local pinyin romanisation
- [edge-tts](https://github.com/rany2/edge-tts) — free Microsoft Edge neural TTS
- [genanki](https://github.com/kerrickstaley/genanki) — programmatic Anki deck generation
- [OpenRouter](https://openrouter.ai) — unified API for multiple LLM providers
- [HanTales](https://github.com/yourusername/HanTales) — HSK word lists and grammar data

---

License: GPLv3
