"""سنجش موتور جواب‌دهنده با پرسش‌های برچسب‌خورده (eval/labeled.json): ساده (کلمه‌ای) در برابر Gemini.

  python evaluate_engine.py                 # فقط موتور ساده (رایگان، بدون کلید)
  python evaluate_engine.py --engine gemini # با AI (نیاز به .env؛ هر پرسش یک تماس؛ ۲۴ پرسش ≈ ۲ دقیقه در پلن رایگان)
  python evaluate_engine.py --engine both --json out.json

دقت یک عدد است، نه حقیقت مطلق: برچسب‌ها را آدم نوشته و فقط ۲۴ پرسش است. برای مقایسه‌ی دو موتور خوب است، نه برای وعده‌ی دقت.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from answerer import KeywordAnswerer, LLMAnswerer
from items import load_items

LABELED = Path(__file__).parent / "eval" / "labeled.json"


def evaluate(answerer, labeled, items):
    """-> {"accuracy", "total", "correct", "confusion": {(expected, got): n}, "wrong": [...]}"""
    by_name = {i["name"]: i for i in items}
    confusion, wrong = Counter(), []
    for row in labeled:
        got = answerer.answer(by_name[row["item"]], [], row["question"])
        confusion[(row["expected"], got)] += 1
        if got != row["expected"]:
            wrong.append({**row, "got": got})
    total = len(labeled)
    return {"engine": answerer.name, "total": total, "correct": total - len(wrong), "accuracy": (total - len(wrong)) / total,
            "confusion": {f"{e}->{g}": n for (e, g), n in sorted(confusion.items())}, "wrong": wrong}


def show(report):
    print(f"\nموتور {report['engine']}: {report['correct']}/{report['total']} درست ({report['accuracy']:.0%})")
    for key, n in report["confusion"].items():
        print(f"  {key}: {n}")
    for row in report["wrong"]:
        print(f"  ✗ [{row['item']}] {row['question']}  انتظار={row['expected']} گرفت={row['got']}")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=["keyword", "gemini", "both"], default="keyword")
    parser.add_argument("--json", help="مسیر فایل خروجی JSON")
    args = parser.parse_args(argv)
    labeled, items = json.loads(LABELED.read_text(encoding="utf-8")), load_items()
    engines = []
    if args.engine in ("keyword", "both"):
        engines.append(KeywordAnswerer())
    if args.engine in ("gemini", "both"):
        from dotenv import load_dotenv
        from llm import GeminiLLM
        load_dotenv()
        engines.append(LLMAnswerer(GeminiLLM()))
    reports = [evaluate(e, labeled, items) for e in engines]
    for report in reports:
        show(report)
    if args.json:
        Path(args.json).write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    return reports


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
