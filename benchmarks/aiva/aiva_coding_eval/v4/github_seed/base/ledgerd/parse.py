"""Parse ledger CSV rows."""
from pathlib import Path

HEADER = "id,customer,dollars"


def parse_rows(text: str) -> list[dict]:
    """Return one dict per data row: id, customer, dollars (as text)."""
    lines = text.splitlines()
    rows = []
    # BUG: assumes a trailing newline and slices off the last data row.
    for line in lines[1:-1]:
        cells = line.split(",")
        rows.append({"id": int(cells[0]), "customer": cells[1],
                     "dollars": cells[2]})
    return rows


def load(path: str) -> list[dict]:
    return parse_rows(Path(path).read_text())
