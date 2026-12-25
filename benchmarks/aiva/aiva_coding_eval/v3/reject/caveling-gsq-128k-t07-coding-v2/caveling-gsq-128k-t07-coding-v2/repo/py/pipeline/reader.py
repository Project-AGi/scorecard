"""Load basket records. Amounts come from JSON, hence strings."""
import json
from pathlib import Path

def load_records():
    raw = json.loads((Path(__file__).parent / "basket.json").read_text())
    return [{"item": r["item"], "amount": r["amount"]} for r in raw]
