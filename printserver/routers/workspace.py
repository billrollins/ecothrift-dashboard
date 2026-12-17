"""This computer's workspace and printer cards (1.15.0)."""

from typing import Any

from fastapi import APIRouter, HTTPException

from services import workspace
from services.printer_manager import label_paper

router = APIRouter(tags=["workspace"])


def _answer(ws: dict[str, Any]) -> dict[str, Any]:
    """The workspace, each label printer with the paper Windows has for it and whether that is the label loaded."""
    cards = []
    for card in ws["printers"]:
        card = dict(card)
        if "size" in card:
            size = workspace.SIZES[card["size"]]
            paper, takes_size = label_paper(card["name"], size)
            card["windows"] = {
                "w_in": paper[0] if paper else None,
                "h_in": paper[1] if paper else None,
                "state": workspace.paper_state(card["size"], paper),
                "takes_size": takes_size,
            }
        cards.append(card)
    return {**ws, "printers": cards}


# Plain ``def``: a slow printer driver must not hold up the print server's other answers.
@router.get("/workspace")
def get_workspace() -> dict[str, Any]:
    return _answer(workspace.read())


@router.put("/workspace")
def put_workspace(body: dict[str, Any]) -> dict[str, Any]:
    try:
        return _answer(workspace.save(body))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/workspace/cards")
def get_cards() -> dict[str, Any]:
    """The cards alone, with no look at Windows: what Dash asks before each print."""
    return workspace.read()
