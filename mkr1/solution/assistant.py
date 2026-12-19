"""Suggest a read-only PowerShell command from a small local catalog."""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import unicodedata


CATALOG = Path(__file__).with_name("catalog.json")
MIN_SCORE = 0.23
MIN_MARGIN = 0.045
STOP_WORDS = set("а будь в у на по я мені би б підкажи будь ласка чи як та і й що щоб подивитися перевірити побачити знайди покажи показати хочу треба зробити цей".split())


ALIASES = {
    alias: canonical
    for canonical, aliases in {
        "python": ("пайтон пайтона пайтону пітон пітона пітону python3"),
        "node": ("нода ноди ноду нодою нод ноді nodejs"),
        "windows": ("вінда вінди вінду віндовс віндовса"),
        "powershell": ("павершел павершелу павершела павершелі pwsh"),
        "git": ("гіт гіта гіті git"),
        "zip": ("зіп зіпи зіпів зіпки zip"),
        "pdf": ("пдф pdf"),
        "ram": ("оперативка оперативку оперативки оперативкою ram"),
        "pip": ("піп піпа піпу pip"),
    }.items()
    for alias in aliases.split()
}
UNSUPPORTED_ACTIONS = {
    "видалити", "видали", "знищити", "встановити", "встанови",
    "інсталювати", "інсталюй", "перемісти", "перемістити",
    "перейменуй", "перейменувати", "розпакувати", "розпакуй",
}


def words(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    return [word for word in re.findall(r"[^\W_]+", text) if word not in STOP_WORDS]


def features(text, mode):
    tokens = words(text)
    if mode == "words":
        return tokens
    tokens = [ALIASES.get(token, token) for token in tokens]
    grams = []
    for token in tokens:
        grams.append(f"word:{token}")
        padded = f"^{token}$"
        for size in (3, 4):
            grams.extend(padded[i:i + size] for i in range(len(padded) - size + 1))
    return grams


@dataclass(frozen=True)
class Suggestion:
    entry: dict | None
    similarity: float
    margin: float


class CommandFinder:
    def __init__(self, entries, mode="chars"):
        self.mode = mode
        examples = [
            (entry, Counter(features(example, mode)))
            for entry in entries
            for example in [entry["title"], *entry["examples"]]
        ]
        document_frequency = Counter(term for _, counts in examples for term in counts.keys())
        self.idf = {
            term: 1 + math.log((len(examples) + 1) / (count + 1))
            for term, count in document_frequency.items()
        }
        self.unknown_weight = 1 + math.log(len(examples) + 1)
        self.vectors = [(entry, self.vector(counts)) for entry, counts in examples]

    def vector(self, counts):
        weights = {
            term: (1 + math.log(count)) * self.idf.get(term, self.unknown_weight)
            for term, count in counts.items()
        }
        norm = math.sqrt(sum(value * value for value in weights.values()))
        return {term: value / norm for term, value in weights.items()}

    def find(self, query):
        if self.mode != "words" and UNSUPPORTED_ACTIONS.intersection(words(query)):
            return Suggestion(None, 0.0, 0.0)
        query_vector = self.vector(Counter(features(query, self.mode)))
        best_by_intent = {}
        entries = {}
        for entry, vector in self.vectors:
            key = entry["id"]
            score = sum(weight * vector.get(term, 0.0) for term, weight in query_vector.items())
            best_by_intent[key] = max(score, best_by_intent.get(key, 0.0))
            entries[key] = entry
        ranks = sorted(best_by_intent, key=best_by_intent.get, reverse=True)
        best, runner_up = ranks[:2]
        score = best_by_intent[best]
        margin = score - best_by_intent[runner_up]
        entry = entries[best] if score >= MIN_SCORE and margin >= MIN_MARGIN else None
        return Suggestion(entry, score, margin)


def load_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Підказки для PowerShell українською")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ask", metavar="ТЕКСТ", nargs="+", help="опис задачі українською")
    group.add_argument("--list", action="store_true", help="показати всі команди довідника")
    args = parser.parse_args()
    entries = load_catalog()
    if args.list:
        for entry in entries:
            print(f'{entry["title"]}  |  {entry["command"]}')
        return
    answer = CommandFinder(entries).find(" ".join(args.ask))
    print(f"Схожість: {answer.similarity:.3f}  |  Відрив: {answer.margin:.3f}")
    if answer.entry is None:
        print("Не впізнав задачу. Уточни запит або відкрий довідник через --list.")
        return
    print(answer.entry["title"])
    print(answer.entry["command"])
    print(answer.entry["note"])


if __name__ == "__main__":
    main()
