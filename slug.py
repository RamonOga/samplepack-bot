"""Генерация slug из названия.

Slug нужен «на вырост» (стабильный идентификатор для ссылок/калбэков).
Генерируется из названия (button_label) — транслитерация кириллицы, нижний
регистр, только [a-z0-9-]. Уникальность обеспечивается на уровне БД.
"""

from __future__ import annotations

import re
import unicodedata

_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def transliterate(text: str) -> str:
    out: list[str] = []
    for ch in text.lower():
        out.append(_CYRILLIC.get(ch, ch))
    return "".join(out)


def slugify(text: str, max_len: int = 100) -> str:
    """Превратить произвольную строку в безопасный slug.

    Пустой результат заменяется на ``"file"``, чтобы slug никогда не был пустым.
    """
    value = transliterate(text)
    # Снять диакритику (é -> e и т.п.)
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    value = value.strip("-")
    value = value[:max_len].rstrip("-")
    return value or "file"


def slug_from_filename(filename: str) -> str:
    """Slug из имени файла (без расширений, в т.ч. двойных типа .tar.gz)."""
    name = filename.rsplit("/", 1)[-1]
    while "." in name:
        name = name.rsplit(".", 1)[0]
    return slugify(name)
