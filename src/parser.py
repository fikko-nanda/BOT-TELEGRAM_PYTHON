"""Parser untuk pesan order dari Telegram.

Format pesan yang didukung:
    selamat pagi, 28 seturan order
    * sabun cuci piring 4
    * pembersih lantai 4
    * detergen cair 2

Atau:
    selamat siang, seturan pesan
    - sabun cuci piring 4
    - detergen cair 2
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date


@dataclass
class OrderItem:
    produk: str
    qty: int


@dataclass
class Order:
    tanggal: date
    customer: str
    items: list[OrderItem] = field(default_factory=list)


_GREETING_PATTERN = re.compile(
    r"^selamat\s+(pagi|siang|sore|malam)|^halo|^hai|^hi|^assalamualaikum",
    re.IGNORECASE,
)

_ITEM_PATTERN = re.compile(
    r"^[\*\-\•\⁠]\s*(.+?)\s+(\d+)\s*$",
)

_DATE_PATTERN = re.compile(r"\b(\d{1,2})\b")

_MONTH_NAMES = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
    "september": 9, "oktober": 10, "november": 11, "desember": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "jun": 6, "jul": 7, "ags": 8, "agu": 8,
    "sep": 9, "okt": 10, "nov": 11, "des": 12,
}

_ORDER_KEYWORDS = {"order", "pesan", "beli", "mau"}


def _clean_line(line: str) -> str:
    """Remove invisible characters and normalize whitespace."""
    cleaned = re.sub(r"[\u2060\u200b\u200c\u200d\ufeff]", "", line)
    return cleaned.strip()


def _parse_header(header: str, today: date) -> tuple[date, str]:
    """Extract date and customer name from the header line."""
    parts = re.split(r"[,\n]", header, maxsplit=1)

    working = header
    if _GREETING_PATTERN.search(parts[0]):
        working = parts[1].strip() if len(parts) > 1 else parts[0]
        greeting_match = _GREETING_PATTERN.search(working)
        if greeting_match:
            working = working[greeting_match.end():].strip()
            working = working.lstrip(",").strip()

    for kw in _ORDER_KEYWORDS:
        working = re.sub(rf"\b{kw}\b", "", working, flags=re.IGNORECASE).strip()

    working = working.strip(",").strip()

    order_date = today
    date_match = _DATE_PATTERN.search(working)
    if date_match:
        day = int(date_match.group(1))
        if 1 <= day <= 31:
            try:
                order_date = today.replace(day=day)
            except ValueError:
                pass
            working = working[:date_match.start()] + working[date_match.end():]
            working = working.strip()

    for name, month_num in _MONTH_NAMES.items():
        pattern = re.compile(rf"\b{name}\b", re.IGNORECASE)
        if pattern.search(working):
            try:
                order_date = order_date.replace(month=month_num)
            except ValueError:
                pass
            working = pattern.sub("", working).strip()

    customer = working.strip(",").strip()
    if not customer:
        customer = "Unknown"

    return order_date, customer


def parse_order_message(text: str) -> Order | None:
    """Parse a Telegram order message into an Order object.

    Returns None if the message cannot be parsed as an order.
    """
    lines = [_clean_line(line) for line in text.strip().split("\n") if _clean_line(line)]
    if not lines:
        return None

    item_start = -1
    for i, line in enumerate(lines):
        cleaned = re.sub(r"[\u2060\u200b\u200c\u200d\ufeff\*\-\•]", "", line).strip()
        if _ITEM_PATTERN.match(line) or (i > 0 and re.match(r".+\s+\d+$", cleaned)):
            item_start = i
            break

    if item_start < 0:
        return None

    header_text = " ".join(lines[:item_start]) if item_start > 0 else ""
    today = date.today()

    if header_text:
        order_date, customer = _parse_header(header_text, today)
    else:
        order_date = today
        customer = "Unknown"

    items: list[OrderItem] = []
    for line in lines[item_start:]:
        match = _ITEM_PATTERN.match(line)
        if match:
            produk = match.group(1).strip()
            qty = int(match.group(2))
            items.append(OrderItem(produk=produk, qty=qty))
        else:
            cleaned = re.sub(r"[\u2060\u200b\u200c\u200d\ufeff]", "", line).strip()
            fallback = re.match(r"^[\*\-\•]?\s*(.+?)\s+(\d+)\s*$", cleaned)
            if fallback:
                produk = fallback.group(1).strip()
                qty = int(fallback.group(2))
                items.append(OrderItem(produk=produk, qty=qty))

    if not items:
        return None

    return Order(tanggal=order_date, customer=customer, items=items)
