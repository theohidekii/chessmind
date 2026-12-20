"""Backend of the web UI: auth, host check, chess helpers, settings and the event stream."""
import http.client
import json
import socket
import threading
import time

import pytest

from webclient import Client

from chessmind import config
from chessmind.web.controller import Controller
from chessmind.web.routes import build_router
from chessmind.web.server import WebApp

try:
    config.find_stockfish()
    HAS_ENGINE = True
except FileNotFoundError:
    HAS_ENGINE = False

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


@pytest.fixture(scope="module")
def web(tmp_path_factory):
    ctrl = Controller(settings_path=tmp_path_factory.mktemp("cfg") / "settings.json")
    app = WebApp(ctrl, build_router(), keep_alive=True)
    app.start(0)
    yield Client(app)
    app.stop()


def test_index_is_served_with_the_session_token(web):
    conn = http.client.HTTPConnection("127.0.0.1", web.app.port)
    conn.request("GET", "/", headers={"Host": f"127.0.0.1:{web.app.port}"})
    r = conn.getresponse()
    html = r.read().decode()
    assert r.status == 200 and web.app.token in html and "__TOKEN__" not in html


def test_api_requires_the_token(web):
    assert web.call("GET", "/api/state", token=False)[0] == 401
    status, body = web.call("GET", "/api/state")
    assert status == 200 and body["running"] is False and "settings" in body


def test_foreign_host_header_is_refused(web):
    assert web.call("GET", "/api/state", host="evil.example.com")[0] == 403
    assert web.call("GET", "/", token=False, host="evil.example.com:80")[0] == 403


def test_static_paths_cannot_escape_the_public_folder(web):
    assert web.call("GET", "/../controller.py", token=False)[0] in (403, 404)
    assert web.call("GET", "/%2e%2e/controller.py", token=False)[0] in (403, 404)
    assert web.call("GET", "/nao-existe.js", token=False)[0] == 404


def test_unknown_route_and_wrong_method(web):
    assert web.call("GET", "/api/nada")[0] == 404
    assert web.call("GET", "/api/start")[0] == 405


def test_legal_moves_and_apply(web):
    status, body = web.call("GET", f"/api/legal?fen={START.replace(' ', '%20')}")
    assert status == 200 and sorted(body["moves"]["e2"]) == ["e3", "e4"] and body["turn"] == "w"
    status, r = web.call("POST", "/api/apply", {"fen": START, "uci": "e2e4"})
    assert status == 200 and r["san"] == "e4" and r["turn"] == "b" and not r["check"]
    assert web.call("POST", "/api/apply", {"fen": START, "uci": "e2e5"})[0] == 400
    assert web.call("POST", "/api/apply", {"fen": "lixo", "uci": "e2e4"})[0] == 400


def test_apply_reports_check_mate_castle_and_promotion_default(web):
    fools = "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq - 0 2"
    assert web.call("POST", "/api/apply", {"fen": fools, "uci": "d8h4"})[1]["checkmate"] is True
    castle = "r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R w KQkq - 0 1"
    assert web.call("POST", "/api/apply", {"fen": castle, "uci": "e1g1"})[1]["castle"] is True
    promo = "8/P6k/8/8/8/8/7K/8 w - - 0 1"
    r = web.call("POST", "/api/apply", {"fen": promo, "uci": "a7a8"})[1]            # sem a peca: vira dama
    assert r["san"].startswith("a8=Q")
    assert "a7a8" in web.call("GET", "/api/legal?fen=" + promo.replace(" ", "%20"))[1]["promotions"]


def test_line_plays_san_moves(web):
    status, r = web.call("POST", "/api/line", {"fen": START, "sans": ["e4", "e5", "Nf3"]})
    assert status == 200 and [m["san"] for m in r["moves"]] == ["e4", "e5", "Nf3"]
    assert web.call("POST", "/api/line", {"fen": START, "sans": ["e4", "Qh9"]})[0] == 400


def test_settings_are_validated_saved_and_autoplay_never_persists(web, tmp_path):
    status, s = web.call("POST", "/api/settings", {"plies": 99, "delay": 0.01, "show_arrows": False, "lines": 2})
    assert status == 200 and s["plies"] == 12 and s["delay"] == 0.3 and s["show_arrows"] is False and s["lines"] == 2
    assert web.call("POST", "/api/settings", {"preset": "inexistente"})[0] == 400
    assert web.call("POST", "/api/settings", {"foo": 1})[0] == 400
    web.call("POST", "/api/settings", {"autoplay": True})
    saved = json.loads(web.app.controller.settings_path.read_text())
    assert "autoplay" not in saved and saved["plies"] == 12
    reborn = Controller(settings_path=web.app.controller.settings_path)
    assert reborn.settings["autoplay"] is False and reborn.settings["plies"] == 12
    reborn.close()
    web.call("POST", "/api/settings", {"autoplay": False, "show_arrows": True, "plies": 6, "delay": 1.0, "lines": 3})


def test_start_refuses_when_something_required_is_missing(web, monkeypatch):
    from chessmind import setup_check
    monkeypatch.setattr(setup_check, "run_checks", lambda: [setup_check.Check("stockfish", "Stockfish (motor)", False, "", True)])
    status, body = web.call("POST", "/api/start")
    assert status == 409 and "Stockfish" in body["error"]


def test_setup_checks_endpoint(web):
    status, body = web.call("GET", "/api/setup/checks")
    assert status == 200 and {c["key"] for c in body["checks"]} >= {"chrome", "stockfish", "book", "syzygy"}


def test_install_rejects_unknown_items(web):
    assert web.call("POST", "/api/setup/install", {"fix": "virus"})[0] == 400


def test_events_stream_sends_the_state_first_and_then_updates(web):
    sock = socket.create_connection(("127.0.0.1", web.app.port), timeout=5)
    sock.sendall((f"GET /api/events?t={web.app.token} HTTP/1.1\r\nHost: 127.0.0.1:{web.app.port}\r\n\r\n").encode())
    buf = b""
    deadline = time.time() + 5
    while b"event: state" not in buf and time.time() < deadline:
        buf += sock.recv(4096)
    assert b"text/event-stream" in buf and b"event: state" in buf
    web.app.controller.toast("ok", "olá")
    while b"event: toast" not in buf and time.time() < deadline:
        buf += sock.recv(4096)
    assert b"event: toast" in buf and "olá".encode() in buf
    assert web.app.controller.client_count() == 1
    sock.close()
    for _ in range(40):                                     # the server notices the closed connection
        web.app.controller.publish("toast", {"kind": "ok", "text": "x"})
        if web.app.controller.client_count() == 0:
            break
        time.sleep(0.1)
    assert web.app.controller.client_count() == 0


def test_events_need_the_token(web):
    conn = http.client.HTTPConnection("127.0.0.1", web.app.port)
    conn.request("GET", "/api/events", headers={"Host": f"127.0.0.1:{web.app.port}"})
    assert conn.getresponse().status == 401


@pytest.mark.skipif(not HAS_ENGINE, reason="Stockfish nao encontrado")
def test_practice_reply_returns_a_legal_engine_move(web):
    status, r = web.call("POST", "/api/practice/reply", {"fen": START, "elo": 1500})
    assert status == 200 and len(r["uci"]) >= 4 and r["turn"] == "b"
    mate = "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
    assert web.call("POST", "/api/practice/reply", {"fen": mate})[0] == 409


@pytest.mark.skipif(not HAS_ENGINE, reason="Stockfish nao encontrado")
def test_practice_eval_is_always_from_whites_point_of_view(web):
    white_up = "4k3/8/8/8/8/8/Q7/4K3 w - - 0 1"                 # White has an extra queen
    as_white = web.call("POST", "/api/practice/eval", {"fen": white_up})[1]["pawns"]
    as_black = web.call("POST", "/api/practice/eval", {"fen": white_up.replace(" w ", " b ")})[1]["pawns"]
    assert as_white > 3 and as_black > 3


def test_runner_messages_update_the_shared_state(web):
    ctrl = web.app.controller
    ctrl.q.put(("status", "Sua vez."))
    ctrl.q.put(("sugg", START, [("e2e4", "e4", "+0.30"), ("d2d4", "d4", "+0.25")]))
    ctrl.q.put(("line", "1. e4 e5 2. Nf3  (livro de aberturas)"))
    ctrl.q.put(("lastmove", "1.", "e4", "best", 0.0, "e4"))
    ctrl.q.put(("strength", 2400, "Bot A"))
    for _ in range(40):
        st = web.call("GET", "/api/state")[1]
        if st["strength"]:
            break
        time.sleep(0.05)
    assert st["status"] == {"text": "Sua vez.", "kind": "live"}
    assert [s["san"] for s in st["sugg"]] == ["e4", "d4"] and st["fen"] == START
    assert st["line"] == "1. e4 e5 2. Nf3" and st["line_tag"] == "livro de aberturas"
    assert st["last_move"]["label"] == "best" and st["strength"] == {"elo": 2400, "name": "Bot A"}
    ctrl.q.put(("clear",))
    ctrl.q.put(("stopped",))


# ---------- learn and games ----------
def test_learn_api(web):
    s, idx = web.call("GET", "/api/learn/index")
    assert s == 200 and len(idx["tracks"]) == 5 and len(idx["openings"]) >= 12
    s, lesson = web.call("GET", "/api/learn/lesson/sufocado")
    assert s == 200 and lesson["steps"][0]["fen"] and lesson["track"] == "taticas"
    assert web.call("GET", "/api/learn/lesson/nao-existe")[0] == 404
    s, op = web.call("GET", "/api/learn/opening/italiana")
    assert s == 200 and len(op["frames"]) == len(op["moves"]) + 1 and op["trap"]["frames"]
    assert web.call("GET", "/api/learn/opening/..%2Fx")[0] == 404


def test_games_api(web, tmp_path, monkeypatch):
    from chessmind.analysis import review
    monkeypatch.setattr(review, "GAMES_DIR", tmp_path)
    assert web.call("GET", "/api/games") [1]["games"] == []
    fen0 = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    move = {"number": "1.", "san": "e4", "best_san": "e4", "ev_best": 0.2, "ev_played": 0.2, "loss": 0.0,
            "label": "best", "fen_before": fen0, "line": ["1. e4 e5"]}
    summary = {"moves": 1, "accuracy": 100.0, "counts": {"best": 1}, "worst": [], "opening": None, "result": "1-0",
               "outcome": "win", "opponent": {"name": "Bot", "rating": 1000}, "user_color": "white"}
    (tmp_path / "20260101-101010.json").write_text(json.dumps({"date": "20260101-101010", "summary": summary, "moves": [move]}))
    (tmp_path / "20260101-101010.pgn").write_text('[Event "x"]\n\n1. e4 e5 2. Nf3 1-0\n')
    s, data = web.call("GET", "/api/games")
    assert s == 200 and data["games"][0]["id"] == "20260101-101010" and data["stats"]["total"]["win"] == 1
    s, g = web.call("GET", "/api/games/20260101-101010")
    assert s == 200 and [f["san"] for f in g["frames"]] == [None, "e4", "e5", "Nf3"]
    assert g["frames"][1]["grade"]["label"] == "best" and g["frames"][2]["grade"] is None
    assert web.call("GET", "/api/games/20260101-999999")[0] == 404
    assert web.call("GET", "/api/games/..%2F..%2Fsettings")[0] == 404


def test_weakness_endpoint(web, tmp_path, monkeypatch):
    from chessmind.analysis import review
    monkeypatch.setattr(review, "GAMES_DIR", tmp_path)
    assert web.call("GET", "/api/weakness")[1]["weaknesses"] == []
    fork = "r3k3/8/8/3N4/8/8/PPP5/4K3 w - - 0 1"
    moves = [{"number": "10.", "san": "Nb4", "best_san": "Nc7+", "ev_best": 5.0, "ev_played": 0.2, "loss": 30.0,
              "label": "blunder", "fen_before": fork, "line": []}] * 4 + [
            {"number": "5.", "san": "Kd2", "best_san": "Kd2", "ev_best": 0, "ev_played": 0, "loss": 0.0,
             "label": "best", "fen_before": fork.replace("d5", "d6"), "line": []}] * 12
    for i in (1, 2):
        stamp = f"2026010{i}-101010"
        (tmp_path / f"{stamp}.json").write_text(json.dumps({"date": stamp, "summary": {"moves": 16}, "moves": moves}))
    s, r = web.call("GET", "/api/weakness")
    assert s == 200 and r["games"] == 2 and r["weaknesses"] and r["weaknesses"][0]["lessons"][0]["title"]


def test_repertoire_endpoints(web):
    code, body = web.call("GET", "/api/repertoire")
    assert code == 200 and len(body["items"]) >= 6
    assert {"id", "name", "side", "lines", "fen"} <= set(body["items"][0])
    code, one = web.call("GET", "/api/repertoire/caro-kann")
    assert code == 200 and one["side"] == "black" and one["tree"]["kids"][0]["san"] == "e4"
    assert web.call("GET", "/api/repertoire/nao-existe")[0] == 404
