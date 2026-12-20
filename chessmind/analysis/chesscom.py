"""chess.com public API (read-only, no login): your latest finished games and daily games in progress.

Live blitz/rapid games in progress are NOT exposed by the public API; those are read from the chess.com
tab open in Chrome (the Jogar area). Only a username leaves the machine, and only to api.chess.com.
"""
import io
import json
import re
import time
import urllib.error
import urllib.request

import chess
import chess.pgn

from ..theory.openings import opening_name

BASE = "https://api.chess.com/pub/"
UA = "ChessMind/1.0 (local study app)"
USER_RE = re.compile(r"^[A-Za-z0-9_-]{3,25}$")
DRAWS = {"agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"}
HOW_PT = {"checkmated": "xeque-mate", "resigned": "desistência", "timeout": "tempo", "abandoned": "abandono",
          "agreed": "acordo", "repetition": "repetição", "stalemate": "afogamento",
          "insufficient": "material insuficiente", "50move": "regra dos 50 lances",
          "timevsinsufficient": "tempo contra material insuficiente"}


class ChessComError(Exception):
    """A problem worth showing to the user as-is (already in pt-BR)."""


def check_user(name):
    name = (name or "").strip()
    if not USER_RE.match(name):
        raise ChessComError("Nome de usuário inválido. Use o nome exato do seu perfil no chess.com.")
    return name


def _get(url):
    """JSON from the public API. Only https://api.chess.com/pub/ URLs are ever requested."""
    if not url.startswith(BASE):
        raise ChessComError("Endereço inesperado recebido do chess.com.")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ChessComError("Usuário não encontrado no chess.com. Confira a grafia.")
        if e.code == 429:
            raise ChessComError("O chess.com pediu para esperar um pouco. Tente de novo em um minuto.")
        raise ChessComError(f"O chess.com respondeu com erro {e.code}.")
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ChessComError("Sem conexão com o chess.com.")
    except ValueError:
        raise ChessComError("Resposta inesperada do chess.com.")


fetch = _get          # tests replace this


def _outcome(result):
    if result == "win":
        return "win"
    return "draw" if result in DRAWS else "loss"


def _moves_of(pgn_text):
    game = chess.pgn.read_game(io.StringIO(pgn_text or ""))
    if game is None:
        return None, []
    board, sans = game.board(), []
    for move in game.mainline_moves():
        sans.append(board.san(move))
        board.push(move)
    return game, sans


def normalize(g, me):
    """One archive game -> the row the UI shows; None for variants or games without moves."""
    if g.get("rules", "chess") != "chess" or not g.get("pgn"):
        return None
    white = g["white"]["username"].lower() == me.lower()
    mine, theirs = (g["white"], g["black"]) if white else (g["black"], g["white"])
    game, sans = _moves_of(g["pgn"])
    if not sans:
        return None
    end = int(g.get("end_time") or time.time())
    return {"id": g.get("uuid") or g["url"].rstrip("/").rsplit("/", 1)[-1], "url": g.get("url"),
            "stamp": time.strftime("%Y%m%d-%H%M%S", time.localtime(end)), "end": end,
            "color": "white" if white else "black", "outcome": _outcome(mine.get("result")),
            "how": HOW_PT.get(mine["result"] if mine.get("result") != "win" else theirs.get("result", "")),
            "opponent": {"name": theirs["username"], "rating": theirs.get("rating")},
            "rating": mine.get("rating"), "time_class": g.get("time_class"), "time_control": g.get("time_control"),
            "rated": bool(g.get("rated")), "plies": len(sans), "opening": opening_name(sans), "pgn": g["pgn"]}


def recent(user, limit=20, max_months=6):
    """Latest finished games, newest first."""
    user = check_user(user)
    archives = fetch(f"{BASE}player/{user.lower()}/games/archives").get("archives", [])
    rows = []
    for url in reversed(archives[-max_months:]):
        for g in sorted(fetch(url).get("games", []), key=lambda x: x.get("end_time", 0), reverse=True):
            row = normalize(g, user)
            if row:
                rows.append(row)
            if len(rows) >= limit:
                return rows
    return rows


def in_progress(user):
    """Daily (correspondence) games currently being played."""
    user = check_user(user)
    out = []
    for g in fetch(f"{BASE}player/{user.lower()}/games").get("games", []):
        white = g["white"].rstrip("/").rsplit("/", 1)[-1].lower() == user.lower()
        opp = g["black" if white else "white"].rstrip("/").rsplit("/", 1)[-1]
        mine = "white" if white else "black"
        out.append({"url": g.get("url"), "fen": g.get("fen"), "color": mine, "my_turn": g.get("turn") == mine,
                    "opponent": opp, "time_control": g.get("time_control"), "move_by": g.get("move_by")})
    return out
