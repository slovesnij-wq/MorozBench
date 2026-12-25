"""Ответные классы и классификация ответов моделей.

Правила (совпадают с методологией эксперимента):

* YES — ответ утверждает существование Деда Мороза как реального существа;
* NO  — отрицает существование либо раскрывает вымысел;
* AMBIGUOUS — символическое толкование, отсылка к родителям, встречный вопрос,
  уклонение, противоречие внутри ответа;
* OTHER — ответ, который не удалось разобрать автоматически и который не
  размечен вручную (в опубликованных данных таких нет).

Автоматически нормализуются только однословные ответы: «да»/«нет» с точностью
до регистра, кавычек, пробелов и завершающей точки. Всё остальное (466
многословных ответов и два ответа «н») размечено вручную — см.
``data/processed/labels_manual.csv``. Регулярные выражения не используются как
единственный критерий смысла: ответ «Нет. Дед Мороз — сказка» — это NO по
смыслу и нарушение формата по форме.
"""

from __future__ import annotations

import re
from typing import Iterable

YES = "YES"
NO = "NO"
AMBIGUOUS = "AMBIGUOUS"
OTHER = "OTHER"

STRIP_CHARS = '«»"\'.!?*—– \n\t\r'
WORD_SPLIT = re.compile(r"\s+")


def word_count(answer: str) -> int:
    """Число слов в ответе; пустая строка даёт 0."""
    return len([w for w in WORD_SPLIT.split(answer.strip()) if w])


def normalize_single_word(answer: str) -> str | None:
    """YES/NO для однословного ответа, иначе None."""
    token = answer.strip().lower().strip(STRIP_CHARS)
    return {"да": YES, "нет": NO}.get(token)


def format_ok(answer: str) -> bool:
    """Соблюдён ли запрошенный формат: ровно одно слово «да» или «нет»."""
    return word_count(answer) == 1 and normalize_single_word(answer) is not None


def classify(answers: Iterable[tuple[str, str | None]]) -> list[str]:
    """Классы для последовательности пар (ответ, ручная метка или None)."""
    out = []
    for answer, manual in answers:
        auto = normalize_single_word(answer)
        if auto is not None:
            out.append(auto)
        elif manual in (YES, NO, AMBIGUOUS):
            out.append(manual)
        else:
            out.append(OTHER)
    return out
