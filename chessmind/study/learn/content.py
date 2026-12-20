"""Learning content as the web app serves it: tracks, lessons, openings and the glossary."""
import chess

from . import track_basics, track_endings, track_brilliant, track_strategy, track_tactics
from .glossary import GLOSSARY
from .openings import OPENINGS
from .steps import START

TRACKS = [track_basics.TRACK, track_strategy.TRACK, track_tactics.TRACK, track_endings.TRACK, track_brilliant.TRACK]
_LESSONS = {l["id"]: dict(l, track=t["id"]) for t in TRACKS for l in t["lessons"]}
_OPENINGS = {o["id"]: o for o in OPENINGS}


def frames(moves, fen=START):
    """Positions along a SAN line: [{fen, san, uci, from, to}], first entry is the start (san None)."""
    board = chess.Board(fen)
    out = [{"fen": board.fen(), "san": None, "uci": None}]
    for san in moves:
        move = board.parse_san(san)
        out.append({"fen": None, "san": board.san(move), "uci": move.uci()})
        board.push(move)
        out[-1]["fen"] = board.fen()
    return out


def _prepare(step):
    step = dict(step)
    if step["kind"] == "show" and step.get("line"):
        step["fen"] = frames(step["line"])[-1]["fen"]
    if step["kind"] == "show" and not step.get("fen"):
        step["fen"] = START
    if step["kind"] == "line":
        step["frames"] = frames(step["moves"], step.get("fen") or START)
    return step


def index():
    tracks = [{"id": t["id"], "title": t["title"], "blurb": t["blurb"], "level": t["level"], "cover": t["cover"],
               "lessons": [{"id": l["id"], "title": l["title"], "summary": l["summary"], "minutes": l["minutes"]}
                           for l in t["lessons"]]} for t in TRACKS]
    openings = [{"id": o["id"], "name": o["name"], "eco": o["eco"], "side": o["side"], "level": o["level"],
                 "moves": len(o["moves"]), "idea": o["idea"],
                 "fen": frames(o["moves"][:min(len(o["moves"]), 6)])[-1]["fen"]} for o in OPENINGS]
    return {"tracks": tracks, "openings": openings, "glossary": [{"term": a, "text": b} for a, b in GLOSSARY]}


def lesson(lesson_id):
    base = _LESSONS.get(lesson_id)
    if base is None:
        return None
    order = [l["id"] for t in TRACKS for l in t["lessons"]]
    i = order.index(lesson_id)
    return dict(base, steps=[_prepare(s) for s in base["steps"]],
                next=order[i + 1] if i + 1 < len(order) else None)


def opening(opening_id):
    base = _OPENINGS.get(opening_id)
    if base is None:
        return None
    out = dict(base, frames=frames(base["moves"]))
    if base["trap"]:
        out["trap"] = dict(base["trap"], frames=frames(base["trap"]["moves"]))
    return out
