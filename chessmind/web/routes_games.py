"""Games API: your saved games, their statistics and a replay with the move grades."""
import io
import json

import chess
import chess.pgn

from ..analysis import review, stats
from ..study import coach, weakness
from .chessapi import ApiError

ID = r"(\d{8}-\d{6})"


def _key(fen):
    return " ".join(fen.split(" ")[:4])


def _eval_text(node):
    """The saved [%eval] from White's point of view, as '+0.35' / '-1.20' / '#3' (None if the move has none)."""
    score = node.eval()
    if score is None:
        return None
    white = score.white()
    if white.is_mate():
        return f"#{white.mate()}"
    return f"{white.score() / 100:+.2f}"


def _frames(pgn_path):
    """Mainline of a saved PGN as [{san, uci, fen}], fen AFTER each move; entry 0 is the start position."""
    try:
        game = chess.pgn.read_game(io.StringIO(pgn_path.read_text(encoding="utf-8")))
    except OSError:
        return None
    if game is None:
        return None
    board = game.board()
    out = [{"san": None, "uci": None, "fen": board.fen(), "eval": "0.00"}]
    for node in game.mainline():
        san = board.san(node.move)
        board.push(node.move)
        out.append({"san": san, "uci": node.move.uci(), "fen": board.fen(), "eval": _eval_text(node)})
    return out


def register(router):
    @router.get("/api/weakness")
    def weaknesses(req):
        return weakness.analyze(stats.load_games(review.GAMES_DIR))

    @router.get("/api/games")
    def games(req):
        data = stats.load_games(review.GAMES_DIR)
        rows = []
        for g in reversed(data):
            s = g["summary"]
            rows.append({"id": g["date"], "when": stats.pretty_date(g["date"]), "outcome": s.get("outcome"),
                         "opponent": s.get("opponent"), "accuracy": s.get("accuracy"), "moves": s["moves"],
                         "opening": s.get("opening"), "counts": s.get("counts", {}),
                         "color": s.get("user_color"), "site": (g.get("source") or {}).get("site")})
        return {"games": rows, "stats": stats.compute(data)}

    @router.get(r"/api/games/" + ID)
    def game(req):
        stamp = req.match.group(1)
        path = review.GAMES_DIR / f"{stamp}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ApiError(404, "Partida não encontrada.")
        for m in data.get("moves", []):
            m["coach"] = coach.review(m)
        graded = {_key(m["fen_before"]): m for m in data.get("moves", []) if m.get("fen_before")}
        frames = _frames(review.GAMES_DIR / f"{stamp}.pgn")
        if frames:
            for i in range(1, len(frames)):
                frames[i]["grade"] = graded.get(_key(frames[i - 1]["fen"]))
        return {"id": stamp, "when": stats.pretty_date(stamp), "summary": data["summary"],
                "moves": data.get("moves", []), "frames": frames}
