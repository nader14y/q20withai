"""چیزهای مخفی بازی: هر مورد یک «برگه‌ی واقعیت» دارد (درست‌ها و نادرست‌ها). موتور فقط با همین برگه و دانش عمومی جواب می‌دهد
تا کمتر حدس بزند (grounding، همان فکر جلسه‌ی RAG)."""

import json
from pathlib import Path

ITEMS_PATH = Path(__file__).with_name("items.json")
CATEGORIES = ("حیوان", "شیء", "غذا", "مکان")


def load_items(path=ITEMS_PATH):
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    for item in items:
        missing = {"name", "category", "aliases", "facts", "not"} - set(item)
        if missing or not item["facts"] or not item["aliases"]:
            raise ValueError(f"مورد «{item.get('name')}» ناقص است: {sorted(missing)}")
        if item["category"] not in CATEGORIES:
            raise ValueError(f"دسته‌ی «{item['category']}» ناشناخته است")
    if len({i["name"] for i in items}) != len(items):
        raise ValueError("نام‌های تکراری")
    return items
