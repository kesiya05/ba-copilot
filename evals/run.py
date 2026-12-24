"""Score requirement extraction on the test meetings.

    python -m evals.run demo
    python -m evals.run ollama/llama3.2 openai/gpt-5-nano
"""
import json
import sys
from pathlib import Path

from app.main import build_spec

DATA = Path(__file__).resolve().parent.parent / "data" / "meetings"


def score(found: list[str], gold: list[str]) -> tuple[int, int, int]:
    """Return (matched gold items, found items, gold items)."""
    unused = list(found)
    hits = 0
    for phrase in gold:
        match = next((f for f in unused if phrase.lower() in f.lower()), None)
        if match:
            unused.remove(match)
            hits += 1
    return hits, len(found), len(gold)


def evaluate(model: str) -> dict:
    hits = found = gold = 0
    seconds = cost = 0.0
    for path in sorted(DATA.glob("*.txt")):
        spec = build_spec(path.read_text(), model)
        expected = json.loads(path.with_suffix(".gold.json").read_text())["requirements"]
        # match on the quote, so a model may reword the requirement itself
        h, f, g = score([r.quote for r in spec.requirements], expected)
        hits, found, gold = hits + h, found + f, gold + g
        seconds += spec.seconds
        cost += spec.cost_usd
    meetings = len(list(DATA.glob("*.txt")))
    return {"model": model, "meetings": meetings, "precision": hits / max(found, 1),
            "recall": hits / gold, "seconds_per_meeting": seconds / meetings,
            "cost_usd": cost}


if __name__ == "__main__":
    print("| Model | Meetings | Precision | Recall | Sec / meeting | Cost (USD) |")
    print("|---|---|---|---|---|---|")
    for name in sys.argv[1:] or ["demo"]:
        r = evaluate(name)
        print(f"| {r['model']} | {r['meetings']} | {r['precision']:.0%} | {r['recall']:.0%} "
              f"| {r['seconds_per_meeting']:.2f} | {r['cost_usd']:.4f} |")
