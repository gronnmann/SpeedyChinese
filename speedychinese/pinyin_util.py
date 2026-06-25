from pypinyin import Style, lazy_pinyin


def to_pinyin(text: str) -> str:
    """Convert Chinese text to space-separated tone-marked pinyin."""
    return " ".join(lazy_pinyin(text, style=Style.TONE))
