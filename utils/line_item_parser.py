import re

# Item codes look like API-001, GPS-A101 or EC-M-440
ITEM_CODE = re.compile(r"\b([A-Z]{2,5}(?:-[A-Z])?-[A-Z]?\d{3})\b")

# One table row: <code and description in any order> <qty> <unit> £<unit price> £<line total>
LINE = re.compile(
    r"^(?P<left>.+?)\s+(?P<qty>\d+(?:\.\d+)?)\s*(?P<unit>kg|g|ml|l|pcs)\s+"
    r"£\s*(?P<unit_price>[\d,]+\.\d{2})\s+£\s*(?P<total>[\d,]+\.\d{2})\s*$",
    re.IGNORECASE,
)


def _number(raw: str) -> float:
    return float(raw.replace(",", ""))


def extract_line_items(text: str):
    """Read the item rows. Handles both 'code first' and 'description first' layouts."""
    items = []

    for line in text.splitlines():
        match = LINE.match(line.strip())
        if not match:
            continue

        left = match.group("left")
        code = ITEM_CODE.search(left)
        if not code:
            continue

        quantity = _number(match.group("qty"))
        items.append({
            "item_code": code.group(1),
            "description": left.replace(code.group(1), "").strip(),
            "quantity": int(quantity) if quantity.is_integer() else quantity,
            "unit": match.group("unit").lower(),
            "unit_price": _number(match.group("unit_price")),
            "total": _number(match.group("total")),
        })

    return items
