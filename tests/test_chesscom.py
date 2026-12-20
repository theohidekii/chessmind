"""chess.com integration: parsing the public API, the analysis of an imported game and the endpoints."""
import json
import time

import chess
import pytest

from webclient import Client

from chessmind.analysis import analyze, chesscom, review
from chessmind import config
from chessmind.web.controller import Controller
from chessmind.web.routes import build_router
from chessmind.web.server import WebApp

try:
    config.find_stockfish()
    HAS_ENGINE = True
except FileNotFoundError:
    HAS_ENGINE = False

PGN = ('[Event "Live Chess"]\n[Site "Chess.com"]\n[White "me_user"]\n[Black "rival"]\n[Result "1-0"]\n\n'
       '1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. Ng5 d5 5. exd5 Nxd5 6. Nxf7 Kxf7 7. Qf3+ Ke6 8. Nc3 Ncb4 '
       '9. d4 c6 10. a3 Na6 11. Qe4 Nac7 12. O-O Kd6 13. Rd1 1-0\n')
END = 1_700_000_000


def game(uuid="u1", white="me_user", black="rival", wres="win", bres="resigned", end=END):
    return {"url": "https://www.chess.com/game/live/" + uuid, "uuid": uuid, "pgn": PGN, "rules": "chess", "rated": True,
            "time_class": "blitz", "time_control": "300", "end_time": end,
            "white": {"username": white, "rating": 1500, "result": wres},
            "black": {"username": black, "rating": 1480, "result": bres}}


@pytest.fixture
def api(monkeypatch):
    calls = []

    def fake(url):
        calls.append(url)
        if url.endswith("/games/archives"):
            return {"archives": [BASE + "player/me_user/games/2023/10", BASE + "player/me_user/games/2023/11"]}
        if url.endswith("/2023/11"):
            return {"games": [game("new", end=END + 100), game("odd", black="me_user", white="x", wres="checkmated", bres="win")]}
        if url.endswith("/2023/10"):
            return {"games": [game("old", end=END)]}
        return {"games": [{"url": "https://www.chess.com/game/daily/1", "fen": chess.STARTING_FEN, "turn": "white",
                           "white": BASE + "player/me_user", "black": BASE + "player/slowpoke",
                           "time_control": "1/86400", "move_by": END}]}
    BASE = chesscom.BASE
    monkeypatch.setattr(chesscom, "fetch", fake)
    return calls


def test_username_is_validated_before_any_request(api):
    for bad in ("", "a", "x" * 40, "../etc", "name with space", "a/b"):
        with pytest.raises(chesscom.ChessComError):
            chesscom.recent(bad)
    assert api == []


def test_only_the_public_api_is_ever_requested():
    with pytest.raises(chesscom.ChessComError):
        chesscom._get("http://127.0.0.1:8765/api/state")
    with pytest.raises(chesscom.ChessComError):
        chesscom._get("https://evil.example/pub/player/x")


def test_recent_games_are_normalised_newest_first(api):
    rows = chesscom.recent("Me_User", limit=10)
    assert [r["id"] for r in rows] == ["new", "odd", "old"]
    first = rows[0]
    assert first["color"] == "white" and first["outcome"] == "win" and first["how"] == "desistência"
    assert first["opponent"] == {"name": "rival", "rating": 1480} and first["plies"] == 25
    odd = next(r for r in rows if r["id"] == "odd")
    assert odd["color"] == "black" and odd["outcome"] == "win"
    assert len(chesscom.recent("me_user", limit=2)) == 2


def test_variants_and_empty_games_are_skipped():
    assert chesscom.normalize(dict(game(), rules="chess960"), "me_user") is None
    assert chesscom.normalize(dict(game(), pgn=""), "me_user") is None


def test_daily_games_in_progress(api):
    d = chesscom.in_progress("me_user")
    assert d == [{"url": "https://www.chess.com/game/daily/1", "fen": chess.STARTING_FEN, "color": "white",
                  "my_turn": True, "opponent": "slowpoke", "time_control": "1/86400", "move_by": END}]


@pytest.mark.skipif(not HAS_ENGINE, reason="needs Stockfish")
def test_imported_game_is_analysed_and_saved_like_a_coached_one(tmp_path):
    row = chesscom.normalize(game(), "me_user")
    engine = analyze.open_engine()
    try:
        ticks = []
        stamp = analyze.import_game(row, engine, seconds=0.05, tick=lambda i, n: ticks.append((i, n)), games_dir=tmp_path)
    finally:
        engine.quit()
    assert ticks[-1] == (26, 26)
    data = json.loads((tmp_path / f"{stamp}.json").read_text(encoding="utf-8"))
    s = data["summary"]
    assert s["moves"] == 13 and s["outcome"] == "win" and s["user_color"] == "white" and s["opponent"]["name"] == "rival"
    assert data["source"]["id"] == "u1"
    assert {m["label"] for m in data["moves"]} <= set(review.LABELS_PT)
    pgn = (tmp_path / f"{stamp}.pgn").read_text(encoding="utf-8")
    assert pgn.count("[%eval") == 25                          # every ply carries the advantage figure


@pytest.mark.skipif(not HAS_ENGINE, reason="needs Stockfish")
def test_black_user_evals_are_white_pov(tmp_path):
    row = chesscom.normalize(game("b", white="x", black="me_user", wres="resigned", bres="win"), "me_user")
    engine = analyze.open_engine()
    try:
        moves, texts, _, _ = analyze.analyze(row["pgn"], False, engine, 0.05)
    finally:
        engine.quit()
    assert all(m.number.endswith("...") for m in moves)      # only the black moves are graded
    assert texts[-1] != "0.00" and len(texts) == 26


def test_endpoints(api, tmp_path, monkeypatch):
    monkeypatch.setattr(review, "GAMES_DIR", tmp_path)
    ctrl = Controller(settings_path=tmp_path / "settings.json")
    app = WebApp(ctrl, build_router(), keep_alive=True)
    app.start(0)
    try:
        c = Client(app)
        assert c.call("POST", "/api/chesscom/sync", {"user": "../x"})[0] == 502
        st, body = c.call("POST", "/api/chesscom/sync", {"user": "me_user"})
        assert st == 200 and body["user"] == "me_user" and len(body["games"]) == 3 and body["daily"][0]["my_turn"]
        assert all("pgn" not in g and g["saved"] is None for g in body["games"])
        assert ctrl.settings["chesscom_user"] == "me_user"
        assert c.call("POST", "/api/chesscom/import", {"ids": ["nope"]})[0] == 400
        assert c.call("POST", "/api/settings", {"chesscom_user": "bad name!"})[0] == 400
    finally:
        app.stop()
        ctrl.close()
