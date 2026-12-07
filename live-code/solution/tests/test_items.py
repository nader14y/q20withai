from items import CATEGORIES, load_items
from textnorm import mentions


def test_dataset_is_valid_and_facts_do_not_contradict():
    items = load_items()
    assert len(items) >= 20 and {i["category"] for i in items} == set(CATEGORIES)
    for item in items:
        assert item["facts"] and item["not"] and item["name"] in item["aliases"]
        assert not set(item["facts"]) & set(item["not"]), item["name"]


def test_no_fact_leaks_the_name():
    for item in load_items():
        for line in item["facts"] + item["not"]:
            assert not mentions(line, item["aliases"]), (item["name"], line)
