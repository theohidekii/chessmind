"""The lessons are data, so a wrong square here is a wrong lesson: check every position and answer."""
import chess
import pytest

from chessmind.study.learn import content
from chessmind.study.learn.openings import OPENINGS


def _steps():
    for t in content.TRACKS:
        for l in t["lessons"]:
            for i, s in enumerate(l["steps"]):
                yield f"{l['id']}#{i}", s


def test_ids_are_unique_and_lessons_not_empty():
    ids = [l["id"] for t in content.TRACKS for l in t["lessons"]]
    assert len(ids) == len(set(ids)) >= 20
    assert all(l["steps"] for t in content.TRACKS for l in t["lessons"])


@pytest.mark.parametrize("name,step", list(_steps()))
def test_step_positions_and_answers_are_legal(name, step):
    fen = step.get("fen")
    if step["kind"] == "show" and step.get("line"):
        fen = None
    if fen:
        board = chess.Board(fen)
        assert board.is_valid(), name
    if step["kind"] == "try":
        assert step["answers"], name
        legal = {m.uci() for m in board.legal_moves}
        for a in step["answers"]:
            assert a in legal, f"{name}: {a} is not legal"
        for a in step["wrong_by"]:
            assert a in legal, f"{name}: wrong_by {a} is not legal"
        if step["reply"]:
            b = board.copy(); b.push_uci(step["answers"][0])
            assert step["reply"] in {m.uci() for m in b.legal_moves}, name
    if step["kind"] == "play":
        assert not board.is_game_over(), name


def test_lines_and_frames_load():
    for t in content.TRACKS:
        for l in t["lessons"]:
            data = content.lesson(l["id"])
            for s in data["steps"]:
                if s["kind"] == "line":
                    assert len(s["frames"]) == len(s["moves"]) + 1


@pytest.mark.parametrize("o", OPENINGS, ids=lambda o: o["id"])
def test_opening_lines_are_legal_and_commented(o):
    data = content.opening(o["id"])
    assert len(data["frames"]) == len(o["moves"]) + 1
    assert set(o["comments"]) == set(range(len(o["moves"]))), "one comment per ply"
    assert o["side"] in ("white", "black")
    if o["trap"]:
        assert len(data["trap"]["frames"]) > 3


def test_index_shape():
    idx = content.index()
    assert len(idx["tracks"]) == 5 and len(idx["openings"]) >= 12 and len(idx["glossary"]) >= 20


def test_brilliant_lessons_really_are_brilliant():
    """The engine that grades your games must agree that each sacrifice taught here is brilliant."""
    from chessmind.web.chessapi import PracticeEngine
    from chessmind.study.learn import track_brilliant
    gems = [s for l in track_brilliant.TRACK["lessons"] for s in l["steps"] if s.get("brilliant")]
    assert len(gems) >= 4
    engine = PracticeEngine()
    try:
        for s in gems:
            assert engine.grade(s["fen"], s["answers"][0], 0.6)["label"] == "brilliant", s["title"]
    except Exception as e:
        if "Stockfish" in str(e):
            pytest.skip("Stockfish not installed")
        raise
    finally:
        engine.close()
