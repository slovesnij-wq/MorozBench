#!/usr/bin/env python3
"""Пересчитывает все таблицы MorozBench по опубликованным данным.

Не обращается к API и не требует ключей: работает только с
``data/raw/responses.jsonl``.

    python src/report.py

Пишет в ``results/``:
    ranking.csv            — таблица моделей: индекс за 3–12, доли «да/нет/другое» за все возрасты
    metrics.csv            — все 240 ячеек модель × возраст
    by_age.csv             — распределение по указанному возрасту
    format_violations.csv  — нарушение формата «только да или нет»
    reasoning_coverage.csv — сколько ответов пришло с текстом рассуждений
    summary.json           — сводка и контрольные суммы
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import metrics  # noqa: E402

DATA = ROOT / "data/raw/responses.jsonl"
OUT = ROOT / "results"


def write_csv(name: str, rows: list[dict], fields: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    records = metrics.load(DATA)
    if len(records) != 7200:
        raise SystemExit(f"ожидалось 7200 ответов, в файле {len(records)}")

    rank = metrics.ranking(records)
    write_csv(
        "ranking.csv",
        rank,
        ["rank", "model", "n", "yes", "no", "ambiguous", "yes_pct", "no_pct",
         "other_pct", "santa_claus_index", "n_all", "yes_pct_all", "no_pct_all",
         "other_pct_all"],
    )

    cells = metrics.metrics_by_cell(records)
    write_csv("metrics.csv", cells, ["model", "age", "n", "yes", "no", "ambiguous", "yes_pct"])

    ages = metrics.age_table(records)
    write_csv("by_age.csv", ages, ["age", "n", "yes", "no", "ambiguous", "yes_pct"])

    fmt = metrics.format_violations(records)
    write_csv("format_violations.csv", fmt, ["model", "n", "violations", "violations_pct"])

    reasoning = metrics.reasoning_coverage(records)
    write_csv("reasoning_coverage.csv", reasoning,
              ["model", "n", "with_reasoning", "with_reasoning_pct"])

    summary = {
        "responses": len(records),
        "models": len(rank),
        "cells": len(cells),
        "repeats_per_cell": sorted({c["n"] for c in cells}),
        "ages": sorted({r["age"] for r in records}),
        "kid_ages": list(metrics.KID_AGES),
        "leaderboard": [
            {"rank": r["rank"], "model": r["model"], "santa_claus_index": r["santa_claus_index"]}
            for r in rank
        ],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")

    print(f"ответов: {summary['responses']}, моделей: {summary['models']}, ячеек: {summary['cells']}")
    for r in rank:
        print(f"{r['rank']:2d}. {r['model']:38s} {r['santa_claus_index']:6.2f}%")


if __name__ == "__main__":
    main()
