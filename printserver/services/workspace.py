"""This computer's workspace (1.15.0, owner 2026-12-17): its name (Retail-1, Processing-3, Misc-7) and one card per printer:
number, brand, and for a label printer the label loaded in it (size and color). Kept in settings.json, so every browser on
the computer shares it. Dash picks the printer by the label a tag needs; this only keeps the cards and checks Windows."""

from __future__ import annotations

from typing import Any

from services import settings_store

AREAS = ("Retail", "Processing", "Mobile", "Office", "Misc")
LABEL_BRANDS = ("Nelko", "Rollo")
RECEIPT_BRANDS = ("Munbyn", "Star")
SIZES = {"1.5x1": (1.5, 1.0), "2.25x1.25": (2.25, 1.25), "3x2": (3.0, 2.0)}
COLORS = ("green", "blue", "orange", "pink", "white")
GENERAL = ("1.5x1", "green")
CLOSE_IN = 0.12  # drivers round to whole millimeters


def clean(raw: dict[str, Any]) -> dict[str, Any]:
    """A workspace with only what we know how to keep; raises ``ValueError`` in plain words."""
    area = str(raw.get("area") or "")
    if area and area not in AREAS:
        raise ValueError(f"Unknown workspace: {area}")
    number = max(1, min(99, int(raw.get("number") or 1)))
    printers, names, numbers = [], set(), set()
    for row in raw.get("printers") or []:
        name, brand, n = str(row.get("name") or "").strip(), str(row.get("brand") or ""), int(row.get("number") or 0)
        if not name:
            raise ValueError("Pick the printer.")
        if name in names:
            raise ValueError(f"{name} is already set up.")
        if not 1 <= n <= 99 or n in numbers:
            raise ValueError(f"Printer #{n} is already used." if n in numbers else "Pick a printer number.")
        card: dict[str, Any] = {"name": name, "brand": brand, "number": n}
        if brand in LABEL_BRANDS:
            if row.get("size") not in SIZES or row.get("color") not in COLORS:
                raise ValueError("Pick the label loaded in it.")
            card.update(size=row["size"], color=row["color"], send_size=bool(row.get("send_size")))
        elif brand not in RECEIPT_BRANDS:
            raise ValueError("Pick the brand.")
        names.add(name)
        numbers.add(n)
        printers.append(card)
    printers.sort(key=lambda c: c["number"])
    return {"area": area, "number": number, "printers": printers}


def read() -> dict[str, Any]:
    try:
        return clean(settings_store.get("workspace") or {})
    except (ValueError, TypeError, AttributeError):
        return clean({})


def save(raw: dict[str, Any]) -> dict[str, Any]:
    """Keep the cards. The green 1.5 x 1 printer becomes the label printer and the first receipt printer the receipt
    printer, so everything that knows only those two settings prints in the right place."""
    ws = clean(raw)
    patch: dict[str, Any] = {"workspace": ws}
    labels = [c for c in ws["printers"] if c["brand"] in LABEL_BRANDS]
    general = [c for c in labels if (c["size"], c["color"]) == GENERAL] or [c for c in labels if c["color"] == "green"]
    receipts = [c for c in ws["printers"] if c["brand"] in RECEIPT_BRANDS]
    if general:
        patch["label_printer"] = general[0]["name"]
    if receipts:
        patch["receipt_printer"] = receipts[0]["name"]
    settings_store.update(patch)
    return ws


def paper_state(size: str, paper: tuple[float, float] | None) -> str:
    """What Windows is set to, against the label loaded: ok, turned (the same label on its side), wrong, or unknown."""
    if paper is None:
        return "unknown"
    want, got = SIZES[size], paper
    if abs(got[0] - want[0]) <= CLOSE_IN and abs(got[1] - want[1]) <= CLOSE_IN:
        return "ok"
    if abs(got[1] - want[0]) <= CLOSE_IN and abs(got[0] - want[1]) <= CLOSE_IN:
        return "turned"
    return "wrong"
