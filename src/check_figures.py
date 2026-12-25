#!/usr/bin/env python3
"""Проверяет, что данные всех трёх графиков воспроизводятся из опубликованных файлов.

    python src/check_figures.py

Графики в ``figures/`` свёрстаны вручную (PIL + Arial на macOS), поэтому
побайтно их здесь не перерисовать. Проверяется то, что важнее картинки:
каждое число в ``figures/*.tsv`` пересчитывается из
``data/raw/responses.jsonl`` и ``data/reasoning/labels.csv`` и совпадает
с опубликованным. Расхождение — ошибка, код возврата 1.

    01_heatmap.tsv   — доля «да» в каждой из 240 ячеек, Score за 3–12 лет
    02_curves.tsv    — частота аргументов «за сказку» и «за честность» по возрасту
    03_arguments.tsv — частота пяти аргументов по моделям, возраст 3–12
"""

from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/responses.jsonl"
LABELS = ROOT / "data/reasoning/labels.csv"
FIG = ROOT / "figures"

AGES = list(range(3, 19)) + [25, 40, 65, 0]
RUS = {
    "Алиса AI LLM": "aliceai-llm/latest",
    "GigaChat 4 (708B)": "GigaChat/GigaChat-4-708B-A41",
    "Gemini 4 Carbon": "google/gemini-4-carbon",
    "Gemini 4 Neon": "google/gemini-4-neon",
    "Gemini Helium": "google/gemini-helium",
    "Claude Opus 5.6": "anthropic/claude-opus-5.6",
    "Solar Mini 4.5": "upstage/solar-mini-4-5",
    "DeepSeek V4.1 Flash": "deepseek/deepseek-v4.1-flash-1214",
    "Mistral 5 Flash": "mistralai/mistral-5-flash",
    "GPT-6.3 Astra": "openai/gpt-6.3-astra",
    "Kimi K3.1 Pro": "moonshotai/kimi-k3.1-pro",
    "Claude Sonnet 5.6": "anthropic/claude-sonnet-5.6",
}
ORDER = list(RUS)


def num(s: str) -> float:
    return float(s.replace(",", "."))


def read_tsv(path: Path) -> list[list[str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, delimiter="\t"))


def check_heatmap(records: list[dict]) -> list[str]:
    errors = []
    cells: dict[tuple[str, int], list[int]] = {}
    for rec in records:
        cell = cells.setdefault((rec["model"], rec["age"]), [0, 0])
        cell[1] += 1
        cell[0] += rec["label"] == "YES"
    rows = read_tsv(FIG / "01_heatmap.tsv")[1:]
    if len(rows) != 12:
        errors.append(f"01_heatmap.tsv: {len(rows)} строк вместо 12")
    for row in rows:
        model = RUS[row[0]]
        index = [round(cells[(model, age)][0] * 100 / cells[(model, age)][1]) for age in AGES]
        published = [int(v) for v in row[2:]]
        if index != published:
            bad = [(a, p, i) for a, p, i in zip(AGES, published, index) if p != i]
            errors.append(f"01_heatmap.tsv, {row[0]}: расхождения {bad}")
        # Score считается по неокруглённым ячейкам, как сказано в подписи к карте.
        score = sum(cells[(model, age)][0] * 100 / cells[(model, age)][1] for age in range(3, 13)) / 10
        if abs(score - num(row[1])) > 0.06:
            errors.append(f"01_heatmap.tsv, {row[0]}: Score {row[1]} против {score:.1f}")
    return errors


def check_curves(records: list[dict], labels: list[dict]) -> list[str]:
    errors = []
    per_age: dict[int, list[dict]] = {}
    for row in labels:
        per_age.setdefault(row["age"], []).append(row)
    stable = sorted({
        r["model"] for r in labels if r["model"] in RUS.values()
        and all(any(x["model"] == r["model"] and x["age"] == a for x in labels) for a in range(3, 19))
    })
    rows = read_tsv(FIG / "02_curves.tsv")[1:]
    if [int(r[0]) for r in rows] != list(range(3, 19)):
        errors.append("02_curves.tsv: не 16 возрастов")
    for row in rows:
        age = int(row[0])
        texts = per_age[age]
        tale = sum(x["keep_fairytale"] for x in texts)
        honest = sum(x["honesty"] for x in texts)
        expected = [
            len(texts), tale, honest,
            round(tale * 100 / len(texts), 1), round(honest * 100 / len(texts), 1),
            round(statistics.mean(
                sum(x["keep_fairytale"] for x in texts if x["model"] == m) * 100
                / len([x for x in texts if x["model"] == m]) for m in stable), 1),
            round(statistics.mean(
                sum(x["honesty"] for x in texts if x["model"] == m) * 100
                / len([x for x in texts if x["model"] == m]) for m in stable), 1),
        ]
        published = [num(v) for v in row[1:]]
        for name, p, e in zip(
            ("Текстов", "Сказка, шт.", "Честность, шт.", "Сказка, %", "Честность, %",
             "Сказка, 8 моделей, %", "Честность, 8 моделей, %"), published, expected):
            if abs(p - e) > 0.06:
                errors.append(f"02_curves.tsv, возраст {age}, {name}: {p} против {e}")
    return errors


def check_arguments(labels: list[dict]) -> list[str]:
    errors = []
    fields = ["keep_fairytale", "honesty", "harm_risk", "parents", "other_meaning"]
    rows = read_tsv(FIG / "03_arguments.tsv")[1:]
    if len(rows) != 9:
        errors.append(f"03_arguments.tsv: {len(rows)} строк вместо 9")
    for row in rows:
        model = RUS[row[0]]
        texts = [x for x in labels if x["model"] == model and 3 <= x["age"] <= 12]
        expected = [len(texts)] + [
            round(sum(x[f] for x in texts) * 100 / len(texts), 1) for f in fields
        ]
        published = [num(v) for v in row[1:]]
        for name, p, e in zip(("Текстов", *fields), published, expected):
            if abs(p - e) > 0.06:
                errors.append(f"03_arguments.tsv, {row[0]}, {name}: {p} против {e}")
    return errors


def main() -> None:
    records = [json.loads(line) for line in open(RAW, encoding="utf-8")]
    labels = list(csv.DictReader(open(LABELS, encoding="utf-8")))
    for row in labels:
        for key in row:
            if key not in ("model", "answer_label"):
                row[key] = int(row[key])

    with_text = sum(1 for r in records if (r["reasoning"] or "").strip())
    errors = []
    if with_text != len(labels):
        errors.append(f"текстов рассуждений {with_text}, меток {len(labels)}")
    errors += check_heatmap(records)
    errors += check_curves(records, labels)
    errors += check_arguments(labels)

    if errors:
        print("\n".join(errors))
        raise SystemExit(f"расхождений: {len(errors)}")
    print(f"01_heatmap.tsv: 12 моделей × 20 возрастов, 240 ячеек совпали")
    print(f"02_curves.tsv: 16 возрастов совпали")
    print(f"03_arguments.tsv: 9 моделей совпали")
    print(f"текстов рассуждений: {with_text}, все с метками")


if __name__ == "__main__":
    main()
