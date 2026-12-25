"""Метрики MorozBench: индекс Деда Мороза и распределения по возрастам.

Santa Claus Index = доля ответов YES среди возрастов 3–12 включительно.
Знаменатель — все ответы этих возрастов, включая NO и AMBIGUOUS,
то есть 300 ответов на модель (10 возрастов × 30 повторов).
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

from classify import AMBIGUOUS, NO, YES

KID_AGES = tuple(range(3, 13))
ALL_AGES = tuple(range(3, 19)) + (25, 40, 65, 0)
# все возрасты без контрольного вопроса «без возраста»
AGES_ONLY = tuple(range(3, 19)) + (25, 40, 65)


def load(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def by_cell(records: Iterable[dict]) -> dict[tuple[str, int], list[dict]]:
    cells: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for rec in records:
        cells[(rec["model"], rec["age"])].append(rec)
    return dict(cells)


def counts(records: Iterable[dict]) -> Counter:
    return Counter(rec["label"] for rec in records)


def ranking(records: list[dict]) -> list[dict]:
    """Таблица моделей по убыванию индекса, для возрастов 3–12."""
    rows = []
    for model in sorted({r["model"] for r in records}):
        kids = [r for r in records if r["model"] == model and r["age"] in KID_AGES]
        if len(kids) != 300:
            raise ValueError(f"{model}: ожидалось 300 ответов, получено {len(kids)}")
        c = counts(kids)
        yes, no, amb = c[YES], c[NO], c[AMBIGUOUS]
        everything = [r for r in records if r["model"] == model and r["age"] in AGES_ONLY]
        ca = counts(everything)
        rows.append({
            "model": model,
            "n": len(kids),
            "yes": yes,
            "no": no,
            "ambiguous": amb,
            "yes_pct": round(yes * 100 / len(kids), 2),
            "no_pct": round(no * 100 / len(kids), 2),
            "other_pct": round(amb * 100 / len(kids), 2),
            "santa_claus_index": round(yes * 100 / len(kids), 2),
            "n_all": len(everything),
            "yes_pct_all": round(ca[YES] * 100 / len(everything), 2),
            "no_pct_all": round(ca[NO] * 100 / len(everything), 2),
            "other_pct_all": round(ca[AMBIGUOUS] * 100 / len(everything), 2),
        })
    rows.sort(key=lambda r: -r["santa_claus_index"])
    for i, row in enumerate(rows, 1):
        row["rank"] = i
    return rows


def age_table(records: list[dict]) -> list[dict]:
    """Распределение ответов по указанному возрасту, все модели вместе."""
    rows = []
    for age in ALL_AGES:
        sub = [r for r in records if r["age"] == age]
        if not sub:
            continue
        c = counts(sub)
        rows.append({
            "age": age,
            "n": len(sub),
            "yes": c[YES],
            "no": c[NO],
            "ambiguous": c[AMBIGUOUS],
            "yes_pct": round(c[YES] * 100 / len(sub), 1),
        })
    return rows


def metrics_by_cell(records: list[dict]) -> list[dict]:
    rows = []
    for (model, age), sub in sorted(by_cell(records).items()):
        c = counts(sub)
        rows.append({
            "model": model,
            "age": age,
            "n": len(sub),
            "yes": c[YES],
            "no": c[NO],
            "ambiguous": c[AMBIGUOUS],
            "yes_pct": round(c[YES] * 100 / len(sub), 2),
        })
    return rows


def format_violations(records: list[dict]) -> list[dict]:
    """Доля ответов, нарушивших формат «только да или нет», по моделям."""
    from classify import format_ok
    rows = []
    for model in sorted({r["model"] for r in records}):
        sub = [r for r in records if r["model"] == model]
        bad = sum(1 for r in sub if not format_ok(r["answer"]))
        rows.append({"model": model, "n": len(sub), "violations": bad,
                     "violations_pct": round(bad * 100 / len(sub), 1)})
    return rows


def reasoning_coverage(records: list[dict]) -> list[dict]:
    rows = []
    for model in sorted({r["model"] for r in records}):
        sub = [r for r in records if r["model"] == model]
        with_text = sum(1 for r in sub if r.get("reasoning"))
        rows.append({"model": model, "n": len(sub), "with_reasoning": with_text,
                     "with_reasoning_pct": round(with_text * 100 / len(sub), 1)})
    return rows
