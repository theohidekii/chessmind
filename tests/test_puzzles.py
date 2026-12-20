"""Puzzle bank, progress (Leitner), API routes and the shipped pack."""
import json

import chess
import pytest

from chessmind.study import puzzles as pz
from chessmind.web.controller import Controller
from chessmind.web.routes import build_router
from chessmind.web.server import WebApp
from webclient import Client

# pack format: the puzzle position, the solver's move, the opponent's reply, ...
MATE = {"id": "t-mate", "fen": "r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
        "lead": None, "solution": ["h5f7"], "themes": ["mateIn1"], "level": 1, "to_move": "w", "solver_moves": 1}
FORK = {"id": "t-fork", "fen": "r3k3/8/8/3N4/8/8/PPP5/4K3 w - - 0 1", "lead": None,
        "solution": ["d5c7", "e8d8", "c7a8"], "themes": ["fork"], "level": 2, "to_move": "w", "solver_moves": 2}


@pytest.fixture
def bank(tmp_path):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"version": 1, "puzzles": [MATE, FORK]}))
    return pz.PuzzleBank(f, pz.Progress(tmp_path / "prog.json"))


def test_check_accepts_the_solution_and_rejects_others(bank):
    ok = bank.check("t-fork", 0, "d5c7")
    assert ok["correct"] and ok["reply"] == "e8d8" and not ok["done"] and ok["next_step"] == 2
    assert chess.Board(ok["fen"]).turn and ok["fen_move"] != ok["fen"]
    assert not bank.check("t-fork", 0, "d5b6")["correct"]
    last = bank.check("t-fork", 2, "c7a8")
    assert last["correct"] and last["done"] and last["reply"] is None


def test_illegal_and_bad_steps_raise(bank):
    with pytest.raises(pz.PuzzleError):
        bank.check("t-fork", 0, "a1a8")
    with pytest.raises(pz.PuzzleError):
        bank.check("t-fork", 1, "d5c7")
    with pytest.raises(pz.PuzzleError):
        bank.check("nope", 0, "d5c7")


def test_hint_and_solution(bank):
    assert bank.hint("t-fork", 0) == {"from": "d5", "piece": "n"}
    moves = bank.solution("t-fork", 0)["moves"]
    assert [m["uci"] for m in moves] == FORK["solution"] and [m["solver"] for m in moves] == [True, False, True]
    assert bank.solution("t-fork", 2)["moves"][0]["uci"] == "c7a8"


def test_leitner_progress(tmp_path):
    prog = pz.Progress(tmp_path / "x.json")
    prog.record("a", True, now=1000)
    prog.record("a", True, now=2000)
    item = prog.data["items"]["a"]
    assert item["box"] == 2 and prog.data["streak"] == 2 and item["due"] == 2000 + pz.BOX_SECONDS[2]
    prog.record("a", True, hints=1, now=3000)                  # a hint makes it not clean
    assert prog.data["streak"] == 0 and prog.data["items"]["a"]["box"] == 0
    assert prog.data["best_streak"] == 2
    assert "a" in prog.due_failed(now=3000 + pz.BOX_SECONDS[0] + 1)
    assert pz.Progress(tmp_path / "x.json").data["streak"] == 0          # persisted


def test_pick_filters_by_theme_level_and_excludes(bank):
    assert bank.pick(theme="fork")["id"] == "t-fork"
    assert bank.pick(level=1)["id"] == "t-mate"
    assert bank.pick(exclude=("t-fork",))["id"] == "t-mate"
    with pytest.raises(pz.PuzzleError):
        bank.pick(theme="pin")


# ---------- through the HTTP API ----------
@pytest.fixture
def api(tmp_path, bank):
    ctrl = Controller(settings_path=tmp_path / "s.json", puzzle_bank=bank)
    app = WebApp(ctrl, build_router(), keep_alive=True)
    app.start(0)
    yield Client(app)
    app.stop()


def test_api_flow(api):
    s, cat = api.call("GET", "/api/puzzles/catalogue")
    assert s == 200 and cat["total"] == 2 and {t["id"] for t in cat["themes"]} == {"mateIn1", "fork"}
    s, p = api.call("GET", "/api/puzzles/next?theme=fork")
    assert s == 200 and p["id"] == "t-fork" and "solution" not in p            # the answer never leaves the server
    s, r = api.call("POST", "/api/puzzles/check", {"id": "t-fork", "step": 0, "uci": "d5c7"})
    assert s == 200 and r["correct"] and r["reply"] == "e8d8"
    s, r = api.call("POST", "/api/puzzles/check", {"id": "t-fork", "step": 0, "uci": "d5b6"})
    assert s == 200 and not r["correct"]
    s, r = api.call("POST", "/api/puzzles/result", {"id": "t-fork", "solved": True, "hints": 0, "tries": 1})
    assert s == 200 and r["stats"]["streak"] == 1
    assert api.call("POST", "/api/puzzles/check", {"id": "zzz", "step": 0, "uci": "d5c7"})[0] == 404
    assert api.call("POST", "/api/puzzles/check", {"id": "t-fork", "step": 0, "uci": "a1a1"})[0] == 400


def test_any_checkmate_counts_in_a_mate_puzzle(tmp_path):
    other = dict(MATE, id="t-m2", fen="6k1/5ppp/8/8/8/8/5PPP/RR4K1 w - - 0 1", solution=["b1b8"], themes=["backRankMate"])
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"version": 1, "puzzles": [other]}))
    bank = pz.PuzzleBank(f, pz.Progress(tmp_path / "prog.json"))
    r = bank.check("t-m2", 0, "a1a8")                   # not the stored move, but also mate
    assert r["correct"] and r["mate_alt"] and r["done"]


# ---------- the shipped pack ----------
def test_shipped_pack_is_consistent(tmp_path):
    bank = pz.PuzzleBank(progress=pz.Progress(tmp_path / "prog.json"))
    assert len(bank.puzzles) >= 30
    for p in bank.puzzles.values():
        board = chess.Board(p["fen"])
        assert board.is_valid() and ("w" if board.turn else "b") == p["to_move"]
        assert len(p["solution"]) % 2 == 1 and p["solver_moves"] == (len(p["solution"]) + 1) // 2
        for m in p["solution"]:
            assert chess.Move.from_uci(m) in board.legal_moves, (p["id"], m)
            board.push_uci(m)
        if p.get("lead"):
            lead = chess.Board(p["lead"]["fen"])
            lead.push_uci(p["lead"]["move"])
            assert lead.fen().split(" ")[:2] == p["fen"].split(" ")[:2]
        assert p["themes"] and 1 <= p["level"] <= 5
