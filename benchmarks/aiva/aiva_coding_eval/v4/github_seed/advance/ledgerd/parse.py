"""Parse ledger CSV rows."""
from pathlib import Path

HEADER = "id,customer,dollars"


def parse_rows(text: str, *, strict: bool = True) -> list[dict]:
    """Parse CSV text. strict=True rejects rows with the wrong arity."""
    lines = text.splitlines()
    rows = []
    # BUG: assumes a trailing newline and slices off the last data row.
    for line in lines[1:-1]:
        cells = line.split(",")
        if strict and len(cells) != 3:
            raise ValueError(f"ragged row: {line!r}")
        rows.append({"id": int(cells[0]), "customer": cells[1],
                     "dollars": cells[2]})
    return rows


def load(path: str) -> list[dict]:
    return parse_rows(Path(path).read_text())
