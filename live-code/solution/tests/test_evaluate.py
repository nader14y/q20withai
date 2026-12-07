import json

from answerer import ANSWERS, KeywordAnswerer
from evaluate_engine import LABELED, evaluate, main
from helpers import FakeLLM
from answerer import LLMAnswerer
from items import load_items


def test_labeled_set_is_consistent_with_items():
    labeled, names = json.loads(LABELED.read_text(encoding="utf-8")), {i["name"] for i in load_items()}
    assert len(labeled) == 24 and all(r["item"] in names and r["expected"] in ANSWERS for r in labeled)
    assert {r["expected"] for r in labeled} == {"yes", "no", "invalid"}


def test_evaluate_counts_accuracy_and_lists_mistakes():
    labeled = json.loads(LABELED.read_text(encoding="utf-8"))
    perfect = evaluate(LLMAnswerer(FakeLLM({"answer": "no"})), labeled, load_items())     # همیشه «خیر»
    assert perfect["total"] == 24 and perfect["correct"] == sum(r["expected"] == "no" for r in labeled)
    assert len(perfect["wrong"]) == 24 - perfect["correct"] and "yes->no" in perfect["confusion"]


def test_cli_keyword_runs_offline_and_writes_json(tmp_path, capsys):
    out = tmp_path / "r.json"
    main(["--json", str(out)])
    assert "keyword" in capsys.readouterr().out and json.loads(out.read_text())[0]["total"] == 24
